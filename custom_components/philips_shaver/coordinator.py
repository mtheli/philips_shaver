# custom_components/philips_shaver/coordinator.py
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import logging
from typing import Any

from bleak.exc import BleakCharacteristicNotFoundError
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr, issue_registry as ir
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.config_entries import ConfigEntry

from homeassistant.components import bluetooth as ha_bluetooth
from homeassistant.components.bluetooth import (
    BluetoothCallbackMatcher,
    BluetoothScanningMode,
    async_last_service_info,
    async_register_callback,
)

try:
    from dbus_fast.aio import MessageBus
    from dbus_fast import BusType, Message, MessageType
    HAS_DBUS_FAST = True
except ImportError:
    HAS_DBUS_FAST = False

from . import const as _const
from .transport import (
    BleakTransport,
    EspBridgeTransport,
    ShaverTransport,
    register_advertisements,
)
from .exceptions import TransportError
from .const import (
    BLUETOOTH_ADAPTER_AUTO,
    CONF_BLUETOOTH_ADAPTER,
    DOMAIN,
    MIN_BRIDGE_VERSION,
    IDF_BOND_LOSS_VERSIONS,
    IDF_BOND_LOSS_ISSUE_URL,
    UNPAIRING_URL,
    CHAR_AMOUNT_OF_CHARGES,
    CHAR_AMOUNT_OF_OPERATIONAL_TURNS,
    CHAR_APP_HANDLE_SETTINGS,
    APP_SETTINGS_FULL_COACHING,
    APP_SETTINGS_MAX_PRESSURE,
    CHAR_BATTERY_LEVEL,
    CHAR_CLEANING_CYCLES,
    CHAR_CLEANING_PROGRESS,
    CHAR_CLEANING_PROGRESS_CONTROL,
    CHAR_DAYS_SINCE_LAST_USED,
    CHAR_DEVICE_STATE,
    CHAR_FIRMWARE_REVISION,
    CHAR_HARDWARE_REVISION,
    CHAR_SOFTWARE_REVISION,
    CHAR_HEAD_REMAINING,
    CHAR_HEAD_REMAINING_MINUTES,
    CHAR_HISTORY_AVG_CURRENT,
    CHAR_HISTORY_DURATION,
    CHAR_HISTORY_RPM,
    CHAR_HISTORY_SYNC_STATUS,
    CHAR_HISTORY_TIMESTAMP,
    CHAR_LIGHTRING_COLOR_BRIGHTNESS,
    CHAR_LIGHTRING_COLOR_HIGH,
    CHAR_LIGHTRING_COLOR_LOW,
    CHAR_LIGHTRING_COLOR_MOTION,
    CHAR_LIGHTRING_COLOR_OK,
    LIGHTRING_BRIGHTNESS_MODES,
    CHAR_MODEL_NUMBER,
    CHAR_MOTOR_CURRENT,
    CHAR_MOTOR_CURRENT_MAX,
    CHAR_MOTOR_RPM,
    CHAR_MOTOR_RPM_MAX,
    CHAR_MOTOR_RPM_MIN,
    CHAR_HANDLE_LOAD_TYPE,
    HANDLE_LOAD_TYPES,
    CHAR_MOTION_TYPE,
    CHAR_PRESSURE,
    CHAR_SERIAL_NUMBER,
    CHAR_SHAVING_TIME,
    CHAR_TOTAL_AGE,
    CHAR_TOTAL_RUNNING_MOTOR,
    CHAR_TRAVEL_LOCK,
    CHAR_SHAVING_MODE,
    CHAR_SHAVING_MODE_SETTINGS,
    CHAR_CUSTOM_SHAVING_MODE_SETTINGS,
    CHAR_SPEED,
    CHAR_SPEED_ZONE_THRESHOLD,
    CHAR_SYSTEM_NOTIFICATIONS,
    NOTIFICATION_CLEAN_REMINDER,
    CONF_ADDRESS,
    CHAR_CAPABILITIES,
    CONF_CAPABILITIES,
    CONF_RECHECK_CONTROL,
    CONF_SERVICES,
    SVC_CONTROL,
    CONF_ESP_DEVICE_NAME,
    CONF_TRANSPORT_TYPE,
    TRANSPORT_ESP_BRIDGE,
    CONF_NOTIFY_THROTTLE,
    DEFAULT_NOTIFY_THROTTLE,
    POLL_READ_CHARS,
    LIVE_READ_CHARS,
    CHAR_SERVICE_MAP,
    SHAVING_MODES,
)
from .utils import (
    async_get_own_device,
    device_id_for_entry,
    parse_color,
    parse_shaving_settings_to_dict,
    parse_capabilities,
)
from .last_shave import ShaveRecorder

_LOGGER = logging.getLogger(__name__)

STORAGE_VERSION = 1
# Debounced: shaving sessions update data every second, so the actual disk
# write lands once, shortly after the burst ends. Store flushes any pending
# save on HA shutdown by itself.
STORAGE_SAVE_DELAY = 10

# Live session state is not persisted — the shaver is asleep again by the
# time HA comes back up, so restoring "shaving" (or live motor/pressure
# readings) would be wrong. ``app_handle_settings_raw`` is a bytes
# write-cache with a live-read fallback, so it is re-read on connect.
UNPERSISTED_KEYS = {
    "device_state",
    "motor_rpm",
    "motor_current_ma",
    "pressure",
    "pressure_state",
    "speed",
    "speed_verdict",
    "motion_type_value",
    "handle_load_type",
    "handle_load_type_value",
    "cleaning_progress",
    "app_handle_settings_raw",
}

# RGB tuples — JSON round-trips them as lists, so restore converts back.
_COLOR_KEYS = ("color_low", "color_ok", "color_high", "color_motion")


def _has_reported_value(value: str | None) -> bool:
    """True when a Device Information string carries actual content.

    Shavers answer characteristics they don't populate in several ways:
    an empty string, a run of ASCII zeros, or a block of NUL bytes that
    arrives as "\\x00\\x00…" once decoded. All of them mean "not
    reported" rather than a value worth putting on the device page —
    written through, they leave a row with a blank value that reads as
    broken data.
    """
    if not value:
        return False
    # Drop anything unprintable (NUL padding, stray control bytes) before
    # deciding; a field made only of those carries nothing.
    cleaned = "".join(c for c in value if c.isprintable()).strip()
    return bool(cleaned) and any(c not in "0:" for c in cleaned)


def _storage_key(entry_id: str) -> str:
    return f"{DOMAIN}.{entry_id}"


async def async_remove_stored_data(hass: HomeAssistant, entry_id: str) -> None:
    """Delete the persisted device data of a removed config entry."""
    await Store(hass, STORAGE_VERSION, _storage_key(entry_id)).async_remove()

_CHAR_NAMES = {
    value: name.removeprefix("CHAR_").lower().replace("_", " ")
    for name, value in vars(_const).items()
    if name.startswith("CHAR_") and isinstance(value, str)
}


# Characteristics that carry the same value on different models. A model
# missing one of them is only reported when it lacks the other as well.
_ALTERNATIVE_CHARS = {
    CHAR_CLEANING_PROGRESS: CHAR_CLEANING_PROGRESS_CONTROL,
    CHAR_CLEANING_PROGRESS_CONTROL: CHAR_CLEANING_PROGRESS,
}


def _describe_char(char_uuid: str) -> str:
    """Readable name plus the 16-bit short id, e.g. 'head remaining (0117)'."""
    short = char_uuid[4:8].upper()
    name = _CHAR_NAMES.get(char_uuid)
    return f"{name} ({short})" if name else short


# Characteristics to subscribe for live notifications.
# Ordered by priority: real-time data first (subscribed before device sleeps).
NOTIFICATION_CHARS = [
    # Real-time (changes every second during use)
    CHAR_DEVICE_STATE,
    CHAR_MOTOR_RPM,
    CHAR_MOTOR_CURRENT,
    CHAR_PRESSURE,
    CHAR_SHAVING_TIME,
    CHAR_SPEED,
    # Per-session (changes on state transitions)
    CHAR_BATTERY_LEVEL,
    CHAR_SYSTEM_NOTIFICATIONS,
    CHAR_HANDLE_LOAD_TYPE,
    CHAR_MOTION_TYPE,
    # Slow-changing (counters, config — updated infrequently)
    CHAR_TRAVEL_LOCK,
    CHAR_AMOUNT_OF_CHARGES,
    CHAR_AMOUNT_OF_OPERATIONAL_TURNS,
    CHAR_CLEANING_PROGRESS,
    CHAR_CLEANING_PROGRESS_CONTROL,
    CHAR_CLEANING_CYCLES,
    CHAR_HEAD_REMAINING,
    CHAR_HEAD_REMAINING_MINUTES,
    CHAR_SHAVING_MODE_SETTINGS,
    CHAR_TOTAL_AGE,
    CHAR_APP_HANDLE_SETTINGS,
]


class PhilipsShaverCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Data update coordinator for Philips Shaver."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        transport: ShaverTransport,
    ) -> None:
        """Initialize the coordinator."""
        self.entry = entry
        self.address = entry.data.get("address") or entry.data.get(CONF_ESP_DEVICE_NAME, "unknown")
        self.transport = transport

        # reading capabilities
        cap_int = entry.data.get(CONF_CAPABILITIES, 0)
        self.capabilities = parse_capabilities(cap_int)

        # Filter characteristics by available services (avoids "not found" for
        # devices that lack certain services, e.g. OneBlade without SVC_CONTROL)
        self.available_services = {
            s.lower() for s in entry.data.get(CONF_SERVICES, [])
        }
        self._apply_available_services()

        self._is_esp_bridge = isinstance(transport, EspBridgeTransport)
        # ESP entries set up before the Control service was probed via
        # Capabilities may lack it although the shaver has it. The v1.4
        # migration flags them; see _async_recheck_control_service.
        self._control_recheck_done = False
        if self._is_esp_bridge:
            transport.set_build_info_callback(self._on_bridge_build_changed)
            transport.set_pairing_callback(self._on_bridge_pairing)
        # Sticky cache for adapter_type — backend object can become None on
        # disconnect, but the diagnostic sensor should keep showing the last
        # known classification rather than flickering to "unknown" every time
        # the link goes down.
        self._last_adapter_type: str | None = None
        self._connection_lock = asyncio.Lock()
        self._live_task: asyncio.Task | None = None
        self._live_setup_done = False
        self._full_read_done = False
        # transport.disconnect_count as of the last live setup — a later
        # mismatch means a disconnect/reconnect happened that the monitor
        # loop never observed (see _start_live_monitoring wait loop).
        self._setup_disconnect_count = 0
        self._dbus_bus: MessageBus | None = None
        # HA >= 2026.5 exposes async_clear_advertisement_history — preferred over
        # the BlueZ D-Bus RSSI listener for waking on static-ADV devices.
        self._use_adv_clear = hasattr(
            ha_bluetooth, "async_clear_advertisement_history"
        )
        self._wake_event = asyncio.Event()
        # Wake REASON for _wake_event: True only when a real ADV/RSSI signal
        # arrived (_handle_wake). The disconnect callback sets the event too
        # (to nudge the loop), so the reconnect loop must not treat a bare
        # set event as "device is awake".
        self._adv_wake = False
        self._unsub_advertisement = None
        self._shave_recorder = ShaveRecorder()
        # Last value per cleaning-progress source (0x011A, 0x0318).
        self._cleaning_sources: dict[str, int] = {}
        # Set when the cleaning counter rose while the clean reminder was on;
        # stays set until the reminder bit has actually been taken off.
        self._clean_reminder_clear_pending = False
        self._clean_reminder_task: asyncio.Task | None = None

        _LOGGER.debug(
            "Initializing coordinator for %s (transport: %s)",
            self.address,
            "ESP" if isinstance(transport, EspBridgeTransport) else "Direct BLE",
        )
        # Event-driven: no polling. Connect on ADV/D-Bus (Direct BLE)
        # or ESP "ready" event (ESP bridge).
        super().__init__(
            hass,
            _LOGGER,
            name=f"Philips Shaver {self.address}",
            update_interval=None,
        )

        # Initial empty dataset
        self.data = {
            "battery": None,
            "firmware": None,
            "model_number": None,
            "serial_number": None,
            "head_remaining": None,
            "days_since_last_used": None,
            "shaving_time": None,
            "device_state": "off",
            "travel_lock": None,
            # Unknown until a cleaning-progress characteristic reports; see
            # async_load_stored_data for the value after a restart.
            "cleaning_progress": None,
            "cleaning_progress_reported": False,
            "cleaning_cycles": None,
            "motor_rpm": 0,
            "motor_current_ma": 0,
            "motor_current_max_ma": None,
            "motor_rpm_max": None,
            "motor_rpm_min": None,
            "handle_load_type": None,
            "handle_load_type_value": None,
            "motion_type_value": None,
            "amount_of_charges": None,
            "amount_of_operational_turns": None,
            "shaving_mode": None,
            "shaving_mode_value": None,
            "shaving_settings": None,
            "custom_shaving_settings": None,
            "pressure": 0,
            "pressure_state": None,
            "color_low": (255, 0, 0),
            "color_ok": (255, 0, 0),
            "color_high": (255, 0, 0),
            "color_motion": (255, 0, 0),
            "lightring_enabled": None,
            "app_handle_settings_raw": None,
            "speed": None,
            "speed_threshold_high": None,
            "speed_verdict": None,
            "system_notifications": 0,
            "last_seen": None,
            "last_shave": None,
        }

        # Persists the last known device data across HA restarts — the shaver
        # sleeps between sessions, so without this every entity would stay
        # empty until the next time it is used (same pattern as the Sonicare
        # integration and core's bluetooth.passive_update_processor store).
        self._store: Store[dict[str, Any]] = Store(
            hass, STORAGE_VERSION, _storage_key(entry.entry_id)
        )

    # ------------------------------------------------------------------
    # Persisted device data
    # ------------------------------------------------------------------

    async def async_load_stored_data(self) -> None:
        """Merge the persisted device data into the initial dataset.

        Called once during setup, before live monitoring starts, so the
        entities come up with the last known values instead of empty ones.
        Live reads overwrite these as soon as the shaver is next seen.
        """
        stored = await self._store.async_load()
        if not stored:
            return
        restored = {k: v for k, v in stored.items() if k not in UNPERSISTED_KEYS}
        last_seen = restored.get("last_seen")
        if isinstance(last_seen, str):
            try:
                restored["last_seen"] = datetime.fromisoformat(last_seen)
            except ValueError:
                restored.pop("last_seen")
        for key in _COLOR_KEYS:
            if isinstance(restored.get(key), list):
                restored[key] = tuple(restored[key])
        # The progress itself is not persisted (a stored mid-cleaning value
        # would fake a running cleaning). A model that has reported one
        # before starts at its idle value instead of "unknown".
        if restored.get("cleaning_progress_reported"):
            restored["cleaning_progress"] = 100
        self.data = {**(self.data or {}), **restored}
        _LOGGER.debug(
            "Restored %d stored values for %s", len(restored), self.address
        )

    @callback
    def async_set_updated_data(self, data: dict[str, Any]) -> None:
        """Publish new data and schedule a debounced save to disk."""
        old_cycles = (self.data or {}).get("cleaning_cycles")
        if data and (
            record := self._shave_recorder.update(data, datetime.now(timezone.utc))
        ):
            data["last_shave"] = record
        super().async_set_updated_data(data)
        self._store.async_delay_save(self._data_to_save, STORAGE_SAVE_DELAY)
        self._note_cleaning_done(old_cycles, data)

    # ------------------------------------------------------------------
    # System notifications (0x0110)
    # ------------------------------------------------------------------

    @callback
    def _note_cleaning_done(
        self, old_cycles: int | None, data: dict[str, Any]
    ) -> None:
        """Take the clean reminder off once a cleaning has been counted.

        The shaver sets the clean reminder bit but never clears it itself,
        not even after a full run in the cleaning station; the vendor app
        used to write the notification back to 0. A rise of the cleaning
        counter means the cleaning really happened, so the reminder has
        done its job. The cleaning counter is persisted, so a cleaning that
        happened while Home Assistant was not connected is caught on the
        next read too.
        """
        new_cycles = data.get("cleaning_cycles")
        if (
            old_cycles is not None
            and new_cycles is not None
            and new_cycles > old_cycles
        ):
            self._clean_reminder_clear_pending = bool(
                data.get("system_notifications", 0) & NOTIFICATION_CLEAN_REMINDER
            )
            _LOGGER.debug(
                "%s: cleaning counted (%s → %s), clean reminder %s",
                self.address, old_cycles, new_cycles,
                "on" if self._clean_reminder_clear_pending else "off",
            )
        self._maybe_clear_clean_reminder()

    @callback
    def _maybe_clear_clean_reminder(self) -> None:
        """Start the clear when one is due and the shaver is connected."""
        if not self._clean_reminder_clear_pending:
            return
        # Not while the connection is still being set up: the initial read
        # runs before the subscriptions, and GATT writes must not overlap
        # them. The live setup calls this again once it is done.
        if not self.transport.is_connected or not self._live_setup_done:
            _LOGGER.debug(
                "%s: clean reminder clear deferred until connected", self.address
            )
            return
        if self._clean_reminder_task and not self._clean_reminder_task.done():
            return
        self._clean_reminder_task = self.entry.async_create_background_task(
            self.hass,
            self._async_clear_clean_reminder(),
            f"{DOMAIN}_{self.address}_clear_clean_reminder",
        )

    async def _async_clear_clean_reminder(self) -> None:
        _LOGGER.debug("%s: clearing the clean reminder", self.address)
        if await self.async_clear_notification_bits(NOTIFICATION_CLEAN_REMINDER):
            self._clean_reminder_clear_pending = False
            _LOGGER.info(
                "%s: clean reminder cleared after a counted cleaning",
                self.address,
            )

    async def async_clear_notification_bits(self, mask: int) -> bool:
        """Clear the given bits of 0x0110 by read-modify-write.

        Returns True when the bits are off afterwards. Updates
        ``system_notifications`` with the value read back from the shaver.
        """
        if not self.transport.is_connected:
            _LOGGER.warning(
                "%s: shaver not connected – cannot clear notifications",
                self.address,
            )
            return False
        try:
            raw = await self.transport.read_char(CHAR_SYSTEM_NOTIFICATIONS)
            if raw is None:
                _LOGGER.warning("%s: could not read system notifications", self.address)
                return False
            current = int.from_bytes(raw, "little")
            updated = current & ~mask
            if updated != current:
                await self.transport.write_char(
                    CHAR_SYSTEM_NOTIFICATIONS, updated.to_bytes(4, "little")
                )
                _LOGGER.info(
                    "%s: system notifications 0x%08X → 0x%08X",
                    self.address, current, updated,
                )
        except Exception as err:  # noqa: BLE001 — transport errors vary
            _LOGGER.error("%s: failed to clear notifications: %s", self.address, err)
            return False

        # Read back: the shaver is the source of truth.
        try:
            raw = await self.transport.read_char(CHAR_SYSTEM_NOTIFICATIONS)
            if raw is not None:
                updated = int.from_bytes(raw, "little")
        except Exception as err:  # noqa: BLE001
            _LOGGER.debug("%s: re-read of notifications failed: %s", self.address, err)

        if self.data is not None and self.data.get("system_notifications") != updated:
            new_data = dict(self.data)
            new_data["system_notifications"] = updated
            self.async_set_updated_data(new_data)
        return not updated & mask

    @callback
    def _data_to_save(self) -> dict[str, Any]:
        """Serialize the persistable subset of ``self.data`` for storage."""
        data = self.data or {}
        out = {
            k: v
            for k, v in data.items()
            if not k.startswith("_") and k not in UNPERSISTED_KEYS
        }
        if isinstance(out.get("last_seen"), datetime):
            out["last_seen"] = out["last_seen"].isoformat()
        return out

    async def async_start(self) -> None:
        """Start live monitoring. Call after setup is complete."""
        if not self._is_esp_bridge:
            self._start_advertisement_callback()
            if not self._use_adv_clear:
                # Fallback for HA < 2026.5 without async_clear_advertisement_history.
                await self._start_dbus_rssi_listener()
            # If device is already advertising (e.g., on charger during HA restart),
            # trigger wake immediately — the ADV callback may have fired with stale
            # cached RSSI (-127) which we filter, and habluetooth deduplicates
            # subsequent identical advertisements.
            service_info = async_last_service_info(self.hass, self.address)
            if service_info:
                _LOGGER.info("Device already known at startup — triggering wake")
                self._handle_wake()
        self._live_task = self.entry.async_create_background_task(
            self.hass, self._start_live_monitoring(), "philips_shaver_monitoring"
        )

    def _handle_wake(self) -> None:
        """Handle device wake — set activity to initializing and trigger connect."""
        if not self.transport.is_connected and self.data:
            self.data["_connecting"] = True
            self.async_set_updated_data(self.data)
        self._adv_wake = True
        self._wake_event.set()

    def _consume_wake(self) -> None:
        """Consume a pending wake: event and wake-reason flag together.

        The two form one unit of state — clearing only one of them would
        desync the reconnect gate.
        """
        self._wake_event.clear()
        self._adv_wake = False

    @callback
    def _clear_adv_history(self) -> None:
        """Re-arm advertisement-based wake detection for static-ADV devices.

        habluetooth deduplicates identical advertisements (core#141662), so the
        registered advertisement callback stops firing after the first packet.
        Clearing the dedup history makes the next (identical) ADV reach the
        callback again. Called right before each ADV wait so every reconnect
        cycle re-opens the guard; no periodic timer needed.

        Replaces the BlueZ D-Bus RSSI listener on HA >= 2026.5. No-op on older
        HA, which uses _start_dbus_rssi_listener instead.
        """
        if self._use_adv_clear:
            ha_bluetooth.async_clear_advertisement_history(self.hass, self.address)

    def _start_advertisement_callback(self) -> None:
        """Register HA bluetooth callback for advertisement detection.

        Note: habluetooth filters identical advertisements, so this only fires
        when advertisement DATA changes. For devices that send static data,
        the D-Bus RSSI listener provides the fallback.

        With a fixed adapter, the wake comes from that adapter's packets
        only — see _start_fixed_adapter_callback.
        """
        if self._start_fixed_adapter_callback():
            return

        @callback
        def _advertisement_callback(service_info, change):
            # Ignore stale/cached history data (fires on registration, and on
            # BlueZ RSSI-invalidation events for cached devices). Such an
            # event still re-populated habluetooth's dedup history, spending
            # the one-shot _clear_adv_history arm — re-open the guard, or the
            # next real (identical-payload) ADV would be deduplicated away
            # and this callback would never fire again.
            if service_info.rssi is not None and service_info.rssi <= -127:
                _LOGGER.debug(
                    "%s: ADV ignored (stale RSSI %s) — re-arming dedup guard",
                    service_info.address, service_info.rssi,
                )
                self._clear_adv_history()
                return
            if not self.transport.is_connected:
                _LOGGER.info(
                    "Wake via ADV: %s | RSSI: %s dBm",
                    service_info.address,
                    service_info.rssi,
                )
            else:
                _LOGGER.debug(
                    "ADV while connected: %s | RSSI: %s dBm",
                    service_info.address,
                    service_info.rssi,
                )
            self._handle_wake()

        self._unsub_advertisement = async_register_callback(
            self.hass,
            _advertisement_callback,
            BluetoothCallbackMatcher(address=self.address),
            BluetoothScanningMode.ACTIVE,
        )

    def _fixed_adapter(self) -> str | None:
        """Source of the fixed Bluetooth adapter, or None for automatic."""
        fixed = self.entry.options.get(CONF_BLUETOOTH_ADAPTER)
        if not fixed or fixed == BLUETOOTH_ADAPTER_AUTO:
            return None
        return fixed

    def _start_fixed_adapter_callback(self) -> bool:
        """Wake only on packets the fixed adapter itself receives.

        HA's callback delivers one advertisement per change, from whichever
        scanner the manager prefers — with hci1 fixed, a packet heard by a
        stronger hci0 would start a connect through an adapter that does
        not hear the shaver. habluetooth's per-packet callback reports every
        scanner, so the wake can be limited to the fixed one. It is not
        deduplicated either, so no history clearing is needed. Returns
        False (fall back to HA's callback) without a fixed adapter or on a
        core without the per-packet callback.
        """
        fixed = self._fixed_adapter()
        if fixed is None:
            return False

        @callback
        def _on_fixed_adapter_packet(service_info) -> None:
            if service_info.rssi is not None and service_info.rssi <= -127:
                return
            if self._wake_event.is_set() and self._adv_wake:
                return  # wake already pending; packets come several a second
            if not self.transport.is_connected:
                _LOGGER.info(
                    "Wake via ADV on %s: %s | RSSI: %s dBm",
                    fixed, service_info.address, service_info.rssi,
                )
            self._handle_wake()

        try:
            self._unsub_advertisement = register_advertisements(
                self.address, fixed, _on_fixed_adapter_packet
            )
        except LookupError as err:
            _LOGGER.debug(
                "%s: no per-packet advertisement callback (%s) — waking on "
                "any adapter", self.address, err,
            )
            return False
        return True

    async def _start_dbus_rssi_listener(self) -> None:
        """Listen for BlueZ D-Bus RSSI changes to detect device advertisements.

        habluetooth deduplicates advertisements with identical data.
        RSSI changes with every packet due to signal fluctuation,
        so BlueZ emits PropertiesChanged even when the ADV payload is identical.
        """
        if not HAS_DBUS_FAST:
            _LOGGER.debug("dbus-fast not available — D-Bus RSSI listener disabled")
            return

        try:
            self._dbus_bus = await MessageBus(bus_type=BusType.SYSTEM).connect()
        except Exception as err:
            _LOGGER.warning("D-Bus not available for RSSI wake detection: %s", err)
            return

        # One device object per adapter: listen on all of them, or only on
        # the fixed adapter's — an RSSI wake from an adapter the entry
        # never connects through would only start a doomed connect.
        from .dbus_pairing import _device_paths_on_adapters, _find_device_paths
        fixed = self._fixed_adapter()
        try:
            # Constructed paths cover adapters that have not heard the
            # shaver yet; the ones found by Address cover the rest.
            device_paths = set(await _device_paths_on_adapters(
                self._dbus_bus, self.address, fixed
            )) | set(await _find_device_paths(
                self._dbus_bus, self.address, fixed
            ))
        except Exception as err:  # noqa: BLE001 — wake signal is optional
            _LOGGER.debug("D-Bus RSSI listener: adapter lookup failed: %s", err)
            device_paths = set()
        if not device_paths and fixed is None:
            # No adapter registered yet (e.g. during adapter recovery):
            # listen where the default adapter will put the device.
            mac_path = self.address.upper().replace(":", "_")
            device_paths = {f"/org/bluez/hci0/dev_{mac_path}"}
            _LOGGER.debug(
                "No BlueZ adapter found, using default path: %s", device_paths
            )
        if not device_paths:
            _LOGGER.debug(
                "Fixed adapter %s not registered — D-Bus RSSI listener disabled",
                fixed,
            )
            return

        def _on_message(msg: Message) -> None:
            if msg.message_type != MessageType.SIGNAL:
                return
            if msg.member != "PropertiesChanged":
                return
            if msg.path not in device_paths:
                return
            body = msg.body
            if len(body) >= 2 and "RSSI" in body[1]:
                rssi = body[1]["RSSI"].value
                if not self.transport.is_connected:
                    _LOGGER.info("Wake via D-Bus RSSI: %s from %s", rssi, self.address)
                else:
                    _LOGGER.debug("D-Bus RSSI while connected: %s from %s", rssi, self.address)
                self._handle_wake()

        self._dbus_bus.add_message_handler(_on_message)

        for device_path in sorted(device_paths):
            await self._dbus_bus.call(Message(
                destination="org.freedesktop.DBus",
                path="/org/freedesktop/DBus",
                interface="org.freedesktop.DBus",
                member="AddMatch",
                signature="s",
                body=[
                    f"type='signal',"
                    f"interface='org.freedesktop.DBus.Properties',"
                    f"member='PropertiesChanged',"
                    f"path='{device_path}'"
                ],
            ))

        _LOGGER.info(
            "D-Bus RSSI listener active for %s (%s)",
            self.address, ", ".join(sorted(device_paths)),
        )

    # ------------------------------------------------------------------
    # Called automatically by the coordinator (no polling — event-driven)
    # ------------------------------------------------------------------
    async def _async_update_data(self) -> dict[str, Any]:
        """Return cached data — all updates come from live monitoring."""
        return self.data or {}

    # ------------------------------------------------------------------
    # Shared processing for poll + live
    # ------------------------------------------------------------------
    def _process_results(self, results: dict[str, bytes | None]) -> dict[str, Any]:
        """Process raw GATT values into coordinator data – using proper constants."""
        if not any(v is not None for v in results.values()):
            return self.data

        new_data = self.data.copy() if self.data else {}

        # === Standard GATT Characteristics ===
        if raw := results.get(CHAR_BATTERY_LEVEL):
            new_data["battery"] = raw[0]

        if raw := results.get(CHAR_FIRMWARE_REVISION):
            new_data["firmware"] = raw.decode("utf-8", "ignore").strip()
        elif raw := results.get(CHAR_SOFTWARE_REVISION):
            new_data["firmware"] = raw.decode("utf-8", "ignore").strip()

        if raw := results.get(CHAR_MODEL_NUMBER):
            new_data["model_number"] = raw.decode("utf-8", "ignore").strip()

        if raw := results.get(CHAR_SERIAL_NUMBER):
            new_data["serial_number"] = raw.decode("utf-8", "ignore").strip()

        if raw := results.get(CHAR_HARDWARE_REVISION):
            new_data["hardware_revision"] = raw.decode("utf-8", "ignore").strip()

        # === Philips-specific Characteristics ===
        if raw := results.get(CHAR_HEAD_REMAINING):
            new_data["head_remaining"] = raw[0]

        if raw := results.get(CHAR_HEAD_REMAINING_MINUTES):
            new_data["head_remaining_minutes"] = int.from_bytes(raw, "little")

        if raw := results.get(CHAR_DAYS_SINCE_LAST_USED):
            new_data["days_since_last_used"] = int.from_bytes(raw, "little")

        if raw := results.get(CHAR_SHAVING_TIME):
            new_data["shaving_time"] = int.from_bytes(raw, "little")

        if raw := results.get(CHAR_DEVICE_STATE):
            state_byte = raw[0]
            new_data["device_state"] = {1: "off", 2: "shaving", 3: "charging"}.get(
                state_byte, "unknown"
            )

        if raw := results.get(CHAR_TRAVEL_LOCK):
            new_data["travel_lock"] = raw[0] == 1

        for char in (CHAR_CLEANING_PROGRESS, CHAR_CLEANING_PROGRESS_CONTROL):
            if raw := results.get(char):
                self._cleaning_sources[char] = raw[0]
        if self._cleaning_sources:
            # A running cleaning (1–99) wins; otherwise the highest value.
            # 100 is the idle value, 0 means no cleaning is running.
            values = self._cleaning_sources.values()
            running = [v for v in values if 0 < v < 100]
            new_data["cleaning_progress"] = running[0] if running else max(values)
            new_data["cleaning_progress_reported"] = True

        if raw := results.get(CHAR_CLEANING_CYCLES):
            new_data["cleaning_cycles"] = int.from_bytes(raw, "little")

        if raw := results.get(CHAR_MOTOR_CURRENT):
            new_data["motor_current_ma"] = int.from_bytes(raw, "little")

        if raw := results.get(CHAR_MOTOR_CURRENT_MAX):
            new_data["motor_current_max_ma"] = int.from_bytes(raw, "little")

        if raw := results.get(CHAR_MOTOR_RPM):
            # reading raw value as int
            raw_val = int.from_bytes(raw, "little")

            # calculate normalized RPM: Raw / 3.036
            # rounding to int value
            new_data["motor_rpm"] = int(round(raw_val / 3.036))

        if raw := results.get(CHAR_MOTOR_RPM_MAX):
            new_data["motor_rpm_max"] = int(round(int.from_bytes(raw, "little") / 3.036))

        if raw := results.get(CHAR_MOTOR_RPM_MIN):
            new_data["motor_rpm_min"] = int(round(int.from_bytes(raw, "little") / 3.036))

        if raw := results.get(CHAR_AMOUNT_OF_CHARGES):
            new_data["amount_of_charges"] = int.from_bytes(raw, "little")

        if raw := results.get(CHAR_AMOUNT_OF_OPERATIONAL_TURNS):
            new_data["amount_of_operational_turns"] = int.from_bytes(raw, "little")

        # === Colors ===
        color_map = {
            CHAR_LIGHTRING_COLOR_LOW: "color_low",
            CHAR_LIGHTRING_COLOR_OK: "color_ok",
            CHAR_LIGHTRING_COLOR_HIGH: "color_high",
            CHAR_LIGHTRING_COLOR_MOTION: "color_motion",
        }

        for char_uuid, key in color_map.items():
            if raw := results.get(char_uuid):
                if color := parse_color(raw):
                    new_data[key] = color

        # Light ring brightness
        if raw := results.get(CHAR_LIGHTRING_COLOR_BRIGHTNESS):
            val = raw[0]
            new_data["lightring_brightness_value"] = val
            new_data["lightring_brightness"] = LIGHTRING_BRIGHTNESS_MODES.get(val, "high")

        # Shaving mode
        if raw := results.get(CHAR_SHAVING_MODE):
            mode_value = int.from_bytes(raw, "little")
            new_data["shaving_mode_value"] = mode_value
            new_data["shaving_mode"] = SHAVING_MODES.get(mode_value, "unknown")

        # Shaving mode settings
        if raw := results.get(CHAR_SHAVING_MODE_SETTINGS):
            new_data["shaving_settings"] = parse_shaving_settings_to_dict(raw)

        # Custom shaving mode settings
        if raw := results.get(CHAR_CUSTOM_SHAVING_MODE_SETTINGS):
            new_data["custom_shaving_settings"] = parse_shaving_settings_to_dict(raw)

        # Pressure is a signed int16; read unsigned, a value below zero
        # turned into ~65 000 and showed as far too high.
        if raw := results.get(CHAR_PRESSURE):
            pressure_value = int.from_bytes(raw[:2], "little", signed=True)
            new_data["pressure"] = pressure_value

        # Total Age
        if raw := results.get(CHAR_TOTAL_AGE):
            total_age_value = int.from_bytes(raw, "little")
            new_data["total_age"] = total_age_value

        # Total motor runtime (uint16 LE, minutes)
        if raw := results.get(CHAR_TOTAL_RUNNING_MOTOR):
            new_data["total_running_motor"] = int.from_bytes(raw, "little")

        # Handle Load Type
        if raw := results.get(CHAR_HANDLE_LOAD_TYPE):
            load_value = int.from_bytes(raw, "little")
            new_data["handle_load_type_value"] = load_value
            new_data["handle_load_type"] = HANDLE_LOAD_TYPES.get(load_value, "unknown")

        # Motion Type (uint8 – single byte, as per app FORMAT_UINT8)
        if raw := results.get(CHAR_MOTION_TYPE):
            new_data["motion_type_value"] = raw[0]

        # Speed (0x0703) — OneBlade movement speed (uint16 LE)
        if raw := results.get(CHAR_SPEED):
            new_data["speed"] = int.from_bytes(raw, "little")

        # Speed Zone Thresholds (0x0705) — 7 bytes: 3× uint16 LE + 1× uint8
        if raw := results.get(CHAR_SPEED_ZONE_THRESHOLD):
            if len(raw) >= 6:
                new_data["speed_threshold_high"] = int.from_bytes(raw[4:6], "little")

        # Speed Verdict — computed locally (app ignores device 0x0706)
        speed = new_data.get("speed")
        threshold_high = new_data.get("speed_threshold_high")
        if speed is not None and threshold_high is not None:
            if speed >= threshold_high:
                new_data["speed_verdict"] = "too_fast"
            elif speed > 0:
                new_data["speed_verdict"] = "optimal"
            else:
                new_data["speed_verdict"] = "none"

        # System Notifications (0x0110) — uint32 LE bitfield
        if raw := results.get(CHAR_SYSTEM_NOTIFICATIONS):
            new_data["system_notifications"] = int.from_bytes(raw, "little")

        # App Handle Settings (0x0319) — coaching/feedback bitfield
        if raw := results.get(CHAR_APP_HANDLE_SETTINGS):
            val = int.from_bytes(raw, "little")
            new_data["lightring_enabled"] = bool(val & APP_SETTINGS_FULL_COACHING)
            new_data["app_handle_settings_raw"] = raw

        # Change detection: only update last_seen when data actually changed
        # or every 30s as heartbeat for availability tracking
        old = self.data or {}
        changed = any(
            new_data.get(k) != old.get(k)
            for k in new_data
            if k != "last_seen"
        )

        now = datetime.now(timezone.utc)
        last = old.get("last_seen")
        if changed or last is None or (now - last).total_seconds() >= 30:
            new_data["last_seen"] = now
        else:
            new_data["last_seen"] = last

        return new_data

    def _update_device_registry(self, data: dict[str, Any]) -> None:
        """Update device registry when model, firmware, serial or hardware changed."""
        model = data.get("model_number")
        firmware = data.get("firmware")
        serial = data.get("serial_number")
        hardware = data.get("hardware_revision")
        if not model and not firmware and not serial and not hardware:
            return
        dev_reg = dr.async_get(self.hass)
        device = async_get_own_device(dev_reg, self.address, self.entry.entry_id)
        if device is None:
            return

        updates: dict[str, str] = {}
        # Only ever fill a field we actually read — a partial read must not
        # wipe what an earlier one established.
        if model and device.model != model:
            updates["model"] = model
        if firmware and device.sw_version != firmware:
            updates["sw_version"] = firmware
        if _has_reported_value(serial):
            if device.serial_number != serial:
                updates["serial_number"] = serial
        elif device.serial_number and not _has_reported_value(device.serial_number):
            # An earlier version wrote a padding-only answer through; clear
            # it so the page stops showing a row with a blank value.
            updates["serial_number"] = None
        if _has_reported_value(hardware) and device.hw_version != hardware:
            updates["hw_version"] = hardware

        if updates:
            dev_reg.async_update_device(device.id, **updates)

    async def _start_live_monitoring(self) -> None:
        """Persistent live connection with notifications.

        Direct BLE: waits for advertisement (ADV callback or D-Bus RSSI).
        ESP bridge: waits for ESP "ready" event (device auto-connected).

        Both modes are event-driven — no blind retries.
        """
        MAX_QUICK_RETRIES = 2  # quick retries after unexpected disconnect (Direct BLE only)

        while True:
            # ---- Wait for device to be available ----
            # Direct BLE: wait for ADV/D-Bus signal
            # ESP bridge: skips — connect() sets up listeners, then we wait below
            if not self._is_esp_bridge and not self.transport.is_connected:
                if self._wake_event.is_set() and self._adv_wake:
                    self._consume_wake()
                    _LOGGER.info("Advertisement already pending — connecting to %s", self.address)
                else:
                    # A set wake event without _adv_wake is the disconnect
                    # nudge, not a wake. Connecting on it blind-hammers a
                    # device that just went to sleep while the dedup guard
                    # stays closed — so consume the event and arm the ADV
                    # path instead.
                    self._consume_wake()
                    # Re-open the dedup guard so the next ADV wakes us even
                    # though the payload is identical to the last one seen.
                    self._clear_adv_history()
                    _LOGGER.debug("Waiting for advertisement from %s...", self.address)
                    await self._wake_event.wait()
                    self._consume_wake()
                    _LOGGER.info("Advertisement received — connecting to %s", self.address)

            # ---- Connect and set up live monitoring ----
            async with self._connection_lock:
                try:
                    # Check if ESP bridge needs resubscription (after ESP restart)
                    if (
                        self._is_esp_bridge
                        and self.transport.needs_resubscribe
                        and self._live_setup_done
                    ):
                        _LOGGER.info("ESP bridge requires resubscription")
                        self.transport.acknowledge_resubscribe()
                        self._live_setup_done = False

                    if self.transport.is_connected and self._live_setup_done:
                        await asyncio.sleep(5)
                        continue

                    def _on_state_change():
                        if self.transport.is_connected:
                            _LOGGER.info("%s: connected", self.address)
                            # Show "initializing" while reading data
                            if self.data:
                                self.data["_connecting"] = True
                            # Wake the loop to set up live monitoring
                            self._wake_event.set()
                        else:
                            _LOGGER.info("%s: disconnected", self.address)
                            # Clear state so Activity shows "off"
                            if self.data:
                                self.data["device_state"] = "off"
                                self.data.pop("_connecting", None)
                            # ADVs seen before the drop no longer prove the
                            # device is awake — require a fresh ADV to
                            # reconnect (see _adv_wake).
                            self._adv_wake = False
                            # Wake the loop so it observes the disconnect
                            # before the device reconnects (~0.3 s on the
                            # shaver's hourly link drop) — otherwise the
                            # 5 s poll below can miss the transition
                            # entirely and never re-run live setup.
                            self._wake_event.set()
                        self.async_set_updated_data(self.data)

                    self.transport.set_disconnect_callback(_on_state_change)

                    _LOGGER.info("Establishing live connection to %s...", self.address)
                    await self.transport.connect()

                    # The bridge reports its build environment while the
                    # transport waits for it, before the shaver is connected —
                    # check here so the warning shows even if it never is.
                    if self._is_esp_bridge:
                        self._check_bridge_idf()

                    # ESP bridge: wait for BLE device to actually connect
                    if self._is_esp_bridge and not self.transport.is_connected:
                        _LOGGER.debug(
                            "ESP bridge alive, waiting for BLE device connection for %s...",
                            self.address,
                        )
                        self._wake_event.clear()
                        await self._wake_event.wait()
                        self._wake_event.clear()
                        _LOGGER.info("BLE device connected via ESP bridge for %s", self.address)

                    # Send configured throttle to ESP bridge
                    if self._is_esp_bridge:
                        throttle_ms = self.entry.options.get(
                            CONF_NOTIFY_THROTTLE, DEFAULT_NOTIFY_THROTTLE
                        )
                        await self.transport.set_notify_throttle(throttle_ms)
                        # Stamp the disconnect counter BEFORE the reads: a
                        # disconnect landing anywhere after this point makes
                        # the wait loop below re-run the whole setup, even
                        # when the device reconnected too fast for
                        # is_connected to ever read False here.
                        self._setup_disconnect_count = (
                            self.transport.disconnect_count
                        )

                    if await self._async_recheck_control_service():
                        # The reload tears this coordinator down.
                        return

                    # Read characteristics first, then subscribe.
                    # First connect: read ALL chars (incl. static data like
                    # model, firmware). Subsequent: dynamic only.
                    chars_to_read = (
                        self._poll_chars
                        if not self._full_read_done
                        else self._live_chars
                    )

                    if self._is_esp_bridge:
                        # Batch through read_chars: pipelined via
                        # asyncio.gather on bridge v1.10.0+, serial fallback
                        # on older firmware. Not used for direct BLE — its
                        # read_chars is a connect-read-disconnect poll and
                        # would fight the live connection we just opened.
                        results = await self.transport.read_chars(chars_to_read)
                    else:
                        results = {}
                        for uuid in chars_to_read:
                            if not self.transport.is_connected:
                                break
                            try:
                                value = await self.transport.read_char(uuid)
                                results[uuid] = value
                            except Exception as e:
                                _LOGGER.debug(
                                    "Live initial read failed for %s: %s", uuid, e
                                )

                    # For ESP bridge: if ALL reads failed, bridge is not ready
                    if self._is_esp_bridge:
                        if not any(v is not None for v in results.values()):
                            raise TransportError(
                                "No characteristics could be read – bridge may not be ready"
                            )

                    if any(v is not None for v in results.values()):
                        new_data = self._process_results(results)
                        new_data.pop("_connecting", None)
                        self._update_device_registry(new_data)
                        self.async_set_updated_data(new_data)
                        if not self._full_read_done:
                            self._full_read_done = True
                            _LOGGER.info(
                                "%s: full initial data read complete (%d chars)",
                                self.address, len(results),
                            )
                        else:
                            _LOGGER.info("%s: initial data read complete", self.address)

                    # Subscribe to notifications after reads
                    sub_count = await self._start_all_notifications()
                    if sub_count == 0:
                        raise TransportError("No notifications could be subscribed")
                    self._live_setup_done = True
                    if self.data:
                        self.data.pop("_connecting", None)
                    self._maybe_clear_clean_reminder()
                    _LOGGER.info("%s: live monitoring active (%d subscriptions)", self.address, sub_count)

                    if self._is_esp_bridge:
                        self._check_bridge_version()
                        self._check_bridge_idf()
                        if self.transport.needs_resubscribe:
                            self.transport.acknowledge_resubscribe()

                except Exception as err:
                    err_msg = str(err).lower()
                    is_unreachable = (
                        "no longer reachable" in err_msg
                        or "connection slot" in err_msg
                        or "timeout" in err_msg
                        or "not in range" in err_msg
                    )
                    if is_unreachable:
                        _LOGGER.debug(
                            "%s: device not reachable: %s", self.address, err
                        )
                    else:
                        _LOGGER.warning(
                            "%s: live monitoring error: %s", self.address, err
                        )
                    try:
                        await self.transport.disconnect()
                    except Exception:
                        pass

                    # A failed connect can leave no client/callback to
                    # restore the activity state. Avoid a second update if
                    # disconnect() already cleared the connecting flag.
                    if not self._is_esp_bridge and self.data and self.data.pop(
                        "_connecting", None
                    ):
                        self.data["device_state"] = "off"
                        self.async_set_updated_data(self.data)

                    if not self._is_esp_bridge:
                        # Direct BLE: quick retries, then wait for ADV
                        for attempt in range(MAX_QUICK_RETRIES):
                            await asyncio.sleep(5)
                            if self._wake_event.is_set():
                                break
                            _LOGGER.debug(
                                "Quick retry %d/%d for %s...",
                                attempt + 1, MAX_QUICK_RETRIES, self.address,
                            )
                            try:
                                await self.transport.connect()
                                break
                            except Exception:
                                try:
                                    await self.transport.disconnect()
                                except Exception:
                                    pass
                        # If still not connected, loop back to ADV wait
                    else:
                        # ESP bridge: wait for next ready event before retrying
                        self._wake_event.clear()
                        _LOGGER.debug("Waiting for ESP bridge ready event for %s...", self.address)
                        try:
                            await asyncio.wait_for(self._wake_event.wait(), timeout=60)
                        except asyncio.TimeoutError:
                            pass
                    continue

            # ---- Connected: wait until disconnect (or ESP reboot) ----
            try:
                while self.transport.is_connected:
                    if (
                        self._is_esp_bridge
                        and self.transport.needs_resubscribe
                    ):
                        self.transport.acknowledge_resubscribe()
                        _LOGGER.info("ESP bridge rebooted — forcing re-setup")
                        break
                    # A disconnect we never saw as is_connected == False:
                    # the device dropped and reconnected between two wakes
                    # of this loop. The bridge restored its subscriptions
                    # itself, but HA still needs the fresh read batch (and
                    # the "_connecting" flag cleared) — re-run live setup.
                    if (
                        self._is_esp_bridge
                        and self.transport.disconnect_count
                        != self._setup_disconnect_count
                    ):
                        _LOGGER.info(
                            "%s: reconnect detected — forcing re-setup",
                            self.address,
                        )
                        break
                    self._wake_event.clear()
                    try:
                        await asyncio.wait_for(self._wake_event.wait(), timeout=5)
                    except asyncio.TimeoutError:
                        pass

            except asyncio.CancelledError:
                raise
            except Exception as err:
                _LOGGER.error("Unexpected error in live monitoring: %s", err)
            finally:
                self._live_setup_done = False
                await self.transport.unsubscribe_all()
                _LOGGER.info("%s: live connection ended", self.address)

    def _make_live_callback(self):
        """Create a single notification callback for all subscribed characteristics."""

        @callback
        def _callback(char_uuid: str, data: bytes):
            if not data:
                return

            new_data = self._process_results({char_uuid: data})
            new_data.pop("_connecting", None)
            self._update_device_registry(new_data)

            if new_data == self.data:
                return  # nothing changed

            self.async_set_updated_data(new_data)

        return _callback

    def _apply_available_services(self) -> None:
        """Build the read/notify characteristic lists from available_services."""
        if self.available_services:
            def _svc_available(char: str) -> bool:
                return CHAR_SERVICE_MAP.get(char, "").lower() in self.available_services

            self._poll_chars = [c for c in POLL_READ_CHARS if _svc_available(c)]
            self._live_chars = [c for c in LIVE_READ_CHARS if _svc_available(c)]
            self._notify_chars = [c for c in NOTIFICATION_CHARS if _svc_available(c)]
        else:
            # No service info stored (legacy entries) — read everything
            self._poll_chars = list(POLL_READ_CHARS)
            self._live_chars = list(LIVE_READ_CHARS)
            self._notify_chars = list(NOTIFICATION_CHARS)

    async def _async_recheck_control_service(self) -> bool:
        """Add a Control service the ESP setup probe missed.

        Up to v0.32.x the ESP setup detected the Control service through
        Handle Load Type (0x0322), which some models (S7885) do not provide,
        so their entries were stored without it: no pressure, motion or
        light ring. Capabilities (0x0302) is present on every model with
        the service. If it reads, store the service and capabilities and
        reload the entry so the Control entities get created. Runs only for
        entries the v1.4 migration flagged. The flag is dropped after a
        definite answer — a value, or "not_found" from the bridge — and kept
        on anything else (timeout, link drop, full queue), so the next
        connect tries again. Returns True when a reload was scheduled.
        """
        if (
            self._control_recheck_done
            or not self._is_esp_bridge
            or not self.entry.data.get(CONF_RECHECK_CONTROL)
        ):
            return False
        self._control_recheck_done = True
        try:
            raw = await self.transport.read_char(CHAR_CAPABILITIES)
        except Exception as err:  # noqa: BLE001
            raw, error = None, str(err)
        else:
            error = None if raw else self.transport.pop_read_error(CHAR_CAPABILITIES)
        data = {k: v for k, v in self.entry.data.items() if k != CONF_RECHECK_CONTROL}
        if not raw:
            if error == "not_found":
                # The bridge looked it up: no Control service on this model
                # (e.g. OneBlade). Done for good.
                self.hass.config_entries.async_update_entry(self.entry, data=data)
            else:
                # Timeout, dropped link, full queue, …: no answer is not
                # "absent". Keep the flag and try again on the next connect.
                self._control_recheck_done = False
                _LOGGER.debug(
                    "%s: Control service re-check got no answer (%s), retrying "
                    "on the next connect", self.address, error or "timeout",
                )
            return False
        cap_int = int.from_bytes(raw, "little")
        _LOGGER.info(
            "%s: Control service found on re-check (capabilities 0x%X) — "
            "adding it and reloading the entry",
            self.address, cap_int,
        )
        services = list(data.get(CONF_SERVICES, []))
        if SVC_CONTROL.lower() not in {s.lower() for s in services}:
            services.append(SVC_CONTROL)
        self.hass.config_entries.async_update_entry(
            self.entry,
            data={**data, CONF_SERVICES: services, CONF_CAPABILITIES: cap_int},
        )
        self.available_services.add(SVC_CONTROL.lower())
        self.capabilities = parse_capabilities(cap_int)
        self._apply_available_services()
        self.hass.config_entries.async_schedule_reload(self.entry.entry_id)
        return True

    async def _start_all_notifications(self) -> int:
        """Start GATT notifications for live updates. Returns subscription count."""
        if not self.transport.is_connected:
            return 0

        cb = self._make_live_callback()
        count = 0
        missing: list[str] = []
        for char_uuid in self._notify_chars:
            try:
                await self.transport.subscribe(char_uuid, cb)
                count += 1
                _LOGGER.debug("%s: subscribed to %s", self.address, char_uuid)
            except BleakCharacteristicNotFoundError:
                missing.append(char_uuid)
            except Exception as e:
                _LOGGER.warning("Failed to subscribe %s: %s", char_uuid, e)

        if missing:
            # The service exists but this model leaves the characteristic
            # out. Drop it so reconnects don't retry, and report it once in
            # one line: it is harmless, but it is how unknown models show up.
            self._notify_chars = [c for c in self._notify_chars if c not in missing]
            missing = [
                c for c in missing
                if c not in _ALTERNATIVE_CHARS or _ALTERNATIVE_CHARS[c] in missing
            ]
        if missing:
            data = self.data or {}
            _LOGGER.warning(
                "Philips shaver %s (firmware %s) does not provide: %s. "
                "Entities for these stay empty. If this model should "
                "support them, please report it at "
                "https://github.com/mtheli/philips_shaver/issues",
                data.get("model_number") or "unknown model",
                data.get("firmware") or "unknown",
                ", ".join(_describe_char(c) for c in missing),
            )
        return count

    async def _stop_all_notifications(self) -> None:
        """Stop all GATT notifications."""
        await self.transport.unsubscribe_all()

    # ------------------------------------------------------------------
    # History retrieval
    # ------------------------------------------------------------------
    async def async_fetch_history(self) -> list[dict[str, Any]]:
        """Fetch shaving session history from the device.

        Flow:
        1. Read sync status → number of available sessions
        2. For each session:
           a. Read timestamp (UINT32)
           b. Read duration  (UINT16)
           c. Read avg current (UINT16)
           d. Read RPM (UINT16)
           e. Write 0 to sync status → advance to next record
        """
        sessions: list[dict[str, Any]] = []

        async with self._connection_lock:
            was_connected = self.transport.is_connected

            try:
                if not was_connected:
                    await self.transport.connect()

                # Step 1: Read sync status → number of sessions available
                raw = await self.transport.read_char(CHAR_HISTORY_SYNC_STATUS)
                session_count = raw[0] if raw else 0
                _LOGGER.info("History: %d sessions available", session_count)

                if session_count == 0:
                    return sessions

                # Step 2: Read each session
                for i in range(session_count):
                    session: dict[str, Any] = {"index": i}

                    # Timestamp (UINT32, little-endian)
                    try:
                        raw = await self.transport.read_char(CHAR_HISTORY_TIMESTAMP)
                        if raw:
                            timestamp = int.from_bytes(raw[:4], "little")
                            session["timestamp"] = timestamp
                            session["date"] = datetime.fromtimestamp(timestamp).isoformat()
                    except Exception as e:
                        _LOGGER.debug("History: failed to read timestamp for session %d: %s", i, e)

                    # Duration (UINT16, little-endian) in seconds
                    try:
                        raw = await self.transport.read_char(CHAR_HISTORY_DURATION)
                        if raw:
                            session["duration_seconds"] = int.from_bytes(raw[:2], "little")
                    except Exception as e:
                        _LOGGER.debug("History: failed to read duration for session %d: %s", i, e)

                    # Average current (UINT16, little-endian) in mA
                    try:
                        raw = await self.transport.read_char(CHAR_HISTORY_AVG_CURRENT)
                        if raw:
                            session["avg_current_ma"] = int.from_bytes(raw[:2], "little")
                    except Exception as e:
                        _LOGGER.debug("History: failed to read avg current for session %d: %s", i, e)

                    # RPM (UINT16, little-endian)
                    try:
                        raw = await self.transport.read_char(CHAR_HISTORY_RPM)
                        if raw:
                            raw_rpm = int.from_bytes(raw[:2], "little")
                            session["avg_rpm"] = int(round(raw_rpm / 3.036))
                    except Exception as e:
                        _LOGGER.debug("History: failed to read RPM for session %d: %s", i, e)

                    sessions.append(session)
                    _LOGGER.info("History session %d: %s", i, session)

                    # Advance to next record by writing 0
                    try:
                        await self.transport.write_char(
                            CHAR_HISTORY_SYNC_STATUS, bytes([0])
                        )
                    except Exception as e:
                        _LOGGER.warning("History: failed to advance sync for session %d: %s", i, e)
                        break

            except Exception as err:
                _LOGGER.error("History fetch error: %s", err)
            finally:
                if not was_connected:
                    try:
                        await self.transport.disconnect()
                    except Exception:
                        pass

        # Store in coordinator data for access by sensors/frontend
        self.data["history_sessions"] = sessions
        self.async_set_updated_data(self.data)

        return sessions

    @property
    def adapter_type(self) -> str:
        """Classify the active BLE transport.

        Returned values:

        - ``esp_bridge`` — our custom ESPHome ``philips_shaver`` component
          (proactive ``esp_ble_set_encryption()`` on bonded devices, plus
          the ble_pair_mode / ble_unpair / ble_scan / ble_pair_mac service
          surface for Mode B auto-discovery).
        - ``direct_ble`` — host BlueZ adapter via bleak (BlueZ encrypts
          proactively when a bond exists; pair.sh is the manual route).
        - ``stock_proxy`` — stock ESPHome ``bluetooth_proxy`` reached
          via the habluetooth wrapper (Bluedroid lazy encryption — not
          tested with this integration, but the diagnostic surface is
          here so users with mixed setups can see what HA picked).
        - ``unknown`` — not connected, or backend type not recognised.

        The classification is sticky over disconnects: once the backend
        type is known, the cached value is returned even when the link
        is currently down. That keeps the diagnostic sensor stable
        instead of flickering to "unknown" on every reconnect cycle.
        """
        if self._is_esp_bridge:
            return "esp_bridge"
        if self._last_adapter_type is not None and not self.transport.is_connected:
            return self._last_adapter_type
        client = getattr(self.transport, "_client", None)
        backend = getattr(client, "_backend", None) if client else None
        if backend is None:
            return self._last_adapter_type or "unknown"
        mod = type(backend).__module__ or ""
        if "bluezdbus" in mod:
            self._last_adapter_type = "direct_ble"
        elif "esphome" in mod:
            self._last_adapter_type = "stock_proxy"
        else:
            return self._last_adapter_type or "unknown"
        return self._last_adapter_type

    @callback
    def _on_bridge_build_changed(self) -> None:
        """Re-run the build-dependent check and refresh the build sensors.

        The bridge reports its build fields in info events, which after a
        reflash often arrive only after the live setup already ran its
        check — without this the repair issue and the ESP Build/Chip
        sensors would keep the previous firmware's values.
        """
        self._check_bridge_idf()
        self.async_update_listeners()

    @property
    def _bridge_pairing_issue_id(self) -> str:
        return f"esp_bridge_pairing_{self.address.lower()}"

    @callback
    def _on_bridge_pairing(self, works: bool) -> None:
        """Create or clear the repair issue for a pairing that no longer works."""
        if works:
            ir.async_delete_issue(self.hass, DOMAIN, self._bridge_pairing_issue_id)
            return
        esp_name = self.entry.data.get(CONF_ESP_DEVICE_NAME) or self.address
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            self._bridge_pairing_issue_id,
            is_fixable=False,
            severity=ir.IssueSeverity.ERROR,
            learn_more_url=UNPAIRING_URL,
            translation_key="esp_bridge_pairing",
            translation_placeholders={
                "device": self.entry.title or self.address,
                "esp_device": esp_name,
            },
        )
        _LOGGER.warning(
            "%s: the pairing with ESP bridge %s does not work — restart the "
            "bridge, and if that does not help, reset Bluetooth on the shaver",
            self.address,
            esp_name,
        )

    def _check_bridge_idf(self) -> None:
        """Create or clear a repair issue if the bridge runs an ESP-IDF that loses bonds."""
        assert isinstance(self.transport, EspBridgeTransport)
        idf = self.transport.idf_version
        if not idf:
            return
        esp_name = self.entry.data.get(CONF_ESP_DEVICE_NAME) or self.address
        # One issue per ESP device: every slot on it is affected the same way.
        issue_id = f"esp_bridge_idf_bond_loss_{esp_name.lower()}"
        # esp_get_idf_version() reports e.g. "v5.5.6" or "v5.5.6-dirty".
        release = idf.lstrip("v").split("-")[0]
        # ESPHome 2026.11+ can link a workaround (esphome#22559); the bridge
        # reports whether this build has it.
        if release in IDF_BOND_LOSS_VERSIONS and not self.transport.bond_keys_fix:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                issue_id,
                is_fixable=False,
                severity=ir.IssueSeverity.ERROR,
                learn_more_url=IDF_BOND_LOSS_ISSUE_URL,
                translation_key="esp_bridge_idf_bond_loss",
                translation_placeholders={
                    "esp_device": esp_name,
                    "idf_version": idf,
                },
            )
            _LOGGER.warning(
                "%s: ESP bridge %s is built with ESP-IDF %s, which loses "
                "bonds after the first reconnect (esp-idf#19286) — update the "
                "bridge component and rebuild, or pin "
                "`esp32: framework: version: 5.5.7` (5.5.5 with PlatformIO)",
                self.address,
                esp_name,
                idf,
            )
        else:
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)

    def _check_bridge_version(self) -> None:
        """Create or clear a HA repair issue if the ESP bridge firmware is outdated."""
        assert isinstance(self.transport, EspBridgeTransport)
        version = self.transport.bridge_version
        if not version:
            return
        from packaging.version import Version
        try:
            outdated = Version(version) < Version(MIN_BRIDGE_VERSION)
        except Exception:  # noqa: BLE001
            _LOGGER.debug("Cannot parse bridge version '%s'", version)
            return
        if outdated:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                "esp_bridge_outdated",
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key="esp_bridge_outdated",
                translation_placeholders={
                    "version": version,
                    "min_version": MIN_BRIDGE_VERSION,
                },
            )
            _LOGGER.warning(
                "ESP bridge v%s is outdated (minimum: v%s) — "
                "rebuild and flash your ESPHome device",
                version,
                MIN_BRIDGE_VERSION,
            )
        else:
            ir.async_delete_issue(self.hass, DOMAIN, "esp_bridge_outdated")

        # Update sw_version on the bridge sub-device
        device_id = device_id_for_entry(self.entry)
        dev_reg = dr.async_get(self.hass)
        bridge_device = async_get_own_device(
            dev_reg, f"{device_id}_bridge", self.entry.entry_id
        )
        if bridge_device:
            dev_reg.async_update_device(bridge_device.id, sw_version=version)

    async def async_shutdown(self) -> None:
        """Called on unload – clean up everything."""
        # An entry that was removed or moved to another adapter would keep the
        # issue; the bridge reports a pairing that still fails again.
        ir.async_delete_issue(self.hass, DOMAIN, self._bridge_pairing_issue_id)

        # Stop receiving external signals first
        if self._unsub_advertisement:
            self._unsub_advertisement()
            self._unsub_advertisement = None

        if self._dbus_bus:
            self._dbus_bus.disconnect()
            self._dbus_bus = None

        # Then unsubscribe from device
        await self.transport.unsubscribe_all()

        if self._live_task:
            self._live_task.cancel()
            try:
                await self._live_task
            except asyncio.CancelledError:
                pass

        await self.transport.disconnect()
