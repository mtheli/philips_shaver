"""BLE transport abstraction for Philips Shaver.

Two implementations:
- BleakTransport: Direct BLE via bleak (existing behavior)
- EspBridgeTransport: Via ESP32 ESPHome bridge (service calls + events)
"""
from __future__ import annotations

import abc
import asyncio
import logging
import time
from collections.abc import Mapping
from datetime import datetime, timedelta, timezone
from typing import Any, Callable

from bleak import BleakClient
from bleak.exc import BleakError
from bleak_retry_connector import establish_connection as bleak_establish
from habluetooth.usage import HaBleakClientWithServiceCache

from homeassistant.components.bluetooth import (
    HaScanner,
    async_last_service_info,
    async_scanner_by_source,
    async_scanner_devices_by_address,
)

try:
    from homeassistant.components.bluetooth import async_current_scanners
except ImportError:  # pragma: no cover — older cores + the pinned CI
    async_current_scanners = None
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import async_track_time_interval

from packaging.version import Version

from .const import (
    BLUETOOTH_ADAPTER_AUTO,
    BRIDGE_PIPELINED_READS_VERSION,
    CHAR_SERVICE_MAP,
)
from .exceptions import TransportError

_LOGGER = logging.getLogger(__name__)
TRACE = 5  # below DEBUG(10), for per-event tracing

# ESPHome event names fired by the ESP32 bridge component
ESP_EVENT_NAME = "esphome.philips_shaver_ble_data"
ESP_STATUS_EVENT_NAME = "esphome.philips_shaver_ble_status"
ESP_SERVICES_EVENT_NAME = "esphome.philips_shaver_ble_services"
ESP_READ_TIMEOUT = 5.0
# Base budget for a pipelined poll batch: covers one bridge-side ATT
# watchdog stall (10 s) with margin; per-read time is added on top.
BATCH_READ_TIMEOUT_BASE = 15.0
# Heartbeat timeout: if no heartbeat received within this time, ESP is considered offline
ESP_HEARTBEAT_TIMEOUT = 45.0  # 3x heartbeat interval (15s)


def _scanner_name_by_source(hass: HomeAssistant, source: str) -> str | None:
    """Look up a scanner by source MAC — works for ESPHome proxies."""
    try:
        scanner = async_scanner_by_source(hass, source)
        if scanner is not None:
            return getattr(scanner, "name", None)
    except Exception:  # noqa: BLE001
        return None
    return None


def _host_scanner_name_by_adapter(
    hass: HomeAssistant, address: str, adapter_id: str
) -> str | None:
    """Find the HA Host scanner bound to a BlueZ adapter (e.g. "hci0").

    The HA scanner registry keys Host scanners by their BT-MAC, not by the
    adapter name, so we look the scanner up indirectly via the devices it can
    see and match on the `adapter` attribute.
    """
    try:
        for sd in async_scanner_devices_by_address(hass, address, connectable=True):
            if getattr(sd.scanner, "adapter", None) == adapter_id:
                return getattr(sd.scanner, "name", None)
    except Exception:  # noqa: BLE001
        return None
    return None


def _fixed(source: str | None) -> str | None:
    """Upper-case adapter source, or None for automatic choice."""
    if not source or source == BLUETOOTH_ADAPTER_AUTO:
        return None
    return source.upper()


def local_bluez_scanner_device_from_address(
    hass: HomeAssistant, address: str, source: str | None = None
):
    """Return the strongest usable local HA Host scanner entry for address.

    Philips shaver bonds are controller-local. A stock ESPHome Bluetooth
    proxy may advertise the same device into Home Assistant, but it cannot
    complete the LE Secure Connections pairing required by the shaver.
    With ``source`` (a fixed adapter) only that adapter's entry counts.
    """
    wanted = _fixed(source)
    candidates = []
    try:
        for scanner_device in async_scanner_devices_by_address(
            hass, address, connectable=True
        ):
            if not isinstance(scanner_device.scanner, HaScanner):
                continue
            if wanted is not None and (
                str(getattr(scanner_device.scanner, "source", "")).upper()
                != wanted
            ):
                continue
            rssi = getattr(scanner_device.advertisement, "rssi", None)
            if rssi is not None and rssi <= -127:
                continue
            rank = rssi if isinstance(rssi, (int, float)) else -999
            candidates.append((rank, scanner_device))
    except Exception:  # noqa: BLE001
        return None

    if not candidates:
        return None
    return max(candidates, key=lambda item: item[0])[1]


def local_bluez_device_from_address(
    hass: HomeAssistant, address: str, source: str | None = None
):
    """Return a BLEDevice seen by a local HA Host/BlueZ scanner."""
    scanner_device = local_bluez_scanner_device_from_address(
        hass, address, source
    )
    return scanner_device.ble_device if scanner_device is not None else None


def describe_connection_path(
    hass: HomeAssistant, client: BleakClient, device
) -> str:
    """Return the adapter label used for a BleakClient connection.

    Matches the name shown in Settings -> Devices -> Bluetooth. Uses private
    Bleak attributes to identify the backend; any upstream rename falls back
    to a best-effort label instead of breaking the connect flow.
    """
    try:
        # Primary: habluetooth's HaBleakClientWrapper sets _connected_scanner
        # on the client after a successful connect. This is the scanner that
        # actually carried the connection — more reliable than backend
        # introspection, and works for both host (BlueZ) and remote (ESPHome)
        # scanners without branching on backend type.
        connected_scanner = getattr(client, "_connected_scanner", None)
        if connected_scanner is not None:
            name = getattr(connected_scanner, "name", None)
            if name:
                return name
            source = getattr(connected_scanner, "source", None)
            if source:
                return source

        backend = getattr(client, "_backend", None)
        if backend is None:
            return "unknown"
        mod = type(backend).__module__ or ""
        address = getattr(device, "address", None) or "?"

        if "bluezdbus" in mod:
            adapter_id = "?"
            try:
                info = getattr(backend, "_device_info", None)
                if info and "Adapter" in info:
                    adapter_id = info["Adapter"].rsplit("/", 1)[-1]
            except Exception:  # noqa: BLE001
                pass
            if adapter_id == "?":
                try:
                    details = getattr(device, "details", None)
                    path = details.get("path") if isinstance(details, dict) else None
                    if isinstance(path, str) and path.startswith("/org/bluez/"):
                        adapter_id = path.split("/")[3]
                except Exception:  # noqa: BLE001
                    pass
            if adapter_id == "?":
                try:
                    adapter_attr = getattr(backend, "_adapter", None)
                    if isinstance(adapter_attr, str) and adapter_attr:
                        adapter_id = adapter_attr
                except Exception:  # noqa: BLE001
                    pass
            name = _host_scanner_name_by_adapter(hass, address, adapter_id)
            return name or adapter_id

        if "esphome" in mod:
            source = "?"
            try:
                details = getattr(device, "details", None)
                if isinstance(details, dict):
                    source = details.get("source") or "?"
            except Exception:  # noqa: BLE001
                pass
            name = _scanner_name_by_source(hass, source) if source != "?" else None
            return name or source

        return type(backend).__name__
    except Exception as err:  # noqa: BLE001
        return f"unknown ({err})"


def describe_available_paths(
    hass: HomeAssistant, address: str
) -> list[dict[str, object]]:
    """Connectable scanners currently seeing *address*, strongest first.

    Predicts habluetooth's backend choice before a connect exists:
    connects are ranked by an RSSI-based score, so the strongest entry
    here is the likely carrier. Each entry:
    ``{"name": str, "source": str | None, "rssi": int | None,
    "is_local": bool}`` where
    ``is_local`` means the local BlueZ stack (``HaScanner``) as opposed
    to a remote scanner such as an ESPHome bluetooth_proxy.
    """
    paths: list[dict[str, object]] = []
    try:
        for sd in async_scanner_devices_by_address(hass, address, connectable=True):
            rssi = getattr(sd.advertisement, "rssi", None)
            # A BlueZ RSSI-invalidation event leaves a stale -127 entry in
            # the history without a packet on the air — that scanner does
            # NOT currently see the device, so listing it would present a
            # dead path as the likely carrier (same sentinel the sleep
            # gate keys on).
            if rssi is not None and rssi <= -127:
                continue
            scanner = sd.scanner
            name = (
                getattr(scanner, "name", None)
                or getattr(scanner, "source", None)
                or "?"
            )
            paths.append({
                "name": name,
                "source": getattr(scanner, "source", None),
                "rssi": rssi,
                "is_local": isinstance(scanner, HaScanner),
            })
    except Exception:  # noqa: BLE001 — preview only, never break the flow
        return []
    paths.sort(
        key=lambda p: p["rssi"] if isinstance(p["rssi"], int) else -999,
        reverse=True,
    )
    return paths


def register_advertisements(
    address: str, source: str | None, cb: Callable[[Any], None]
) -> Callable[[], None]:
    """Call ``cb`` for every packet of ``address`` received via ``source``.

    ``source`` None: via any scanner.

    Returns the cancel callable. Uses habluetooth's per-address callback,
    which fires for every packet and every scanner — local adapters
    included, which keep no per-device timestamps of their own, and
    packets the manager discards in favour of a stronger scanner. Raises
    LookupError when this core has no such callback.
    """
    try:
        from habluetooth import get_manager

        register = get_manager().async_register_advertisement_callback
    except Exception as err:  # noqa: BLE001 — older habluetooth
        raise LookupError(str(err) or type(err).__name__) from err
    wanted = source.upper() if source else None

    def _on_advertisement(service_info) -> None:
        if wanted is None or str(getattr(service_info, "source", "")).upper() == wanted:
            cb(service_info)

    return register(_on_advertisement, address.upper())


def watch_advertisements(
    address: str, source: str | None
) -> tuple[asyncio.Event, Callable[[], None]]:
    """Set an event on the next advertisement of ``address`` via ``source``.

    Returns (event, cancel). Raises LookupError like
    ``register_advertisements``; callers then go ahead without waiting.
    """
    event = asyncio.Event()
    return event, register_advertisements(
        address, source, lambda _service_info: event.set()
    )


def scanner_rssi(hass: HomeAssistant, address: str, source: str) -> int | None:
    """RSSI at which scanner ``source`` receives ``address`` now, if at all."""
    for path in describe_available_paths(hass, address):
        if str(path["source"] or "").upper() == source.upper():
            rssi = path["rssi"]
            return rssi if isinstance(rssi, int) else None
    return None


def describe_local_adapters(
    hass: HomeAssistant, address: str
) -> list[dict[str, object]]:
    """Every connectable local adapter, for picking a fixed one.

    Only local adapters: a stock Bluetooth proxy cannot complete the
    shaver's LE Secure Connections pairing, so it is never a choice. The
    shaver sleeps most of the time, so a list of only the adapters
    hearing it right now would usually be empty. Adapters that do hear
    it come first, strongest first, with their RSSI; the rest follow by
    name with ``rssi`` None. Each entry: ``{"name", "source", "rssi"}``.
    """
    heard = {
        str(p["source"]).upper(): p["rssi"]
        for p in describe_available_paths(hass, address)
        if p["source"] and p["is_local"]
    }
    if async_current_scanners is None:
        # Cores without the scanner list: offer what hears the shaver now.
        return [
            {"name": p["name"], "source": p["source"], "rssi": p["rssi"]}
            for p in describe_available_paths(hass, address)
            if p["source"] and p["is_local"]
        ]
    adapters: list[dict[str, object]] = []
    try:
        for scanner in async_current_scanners(hass):
            source = getattr(scanner, "source", None)
            if (
                not source
                or not getattr(scanner, "connectable", False)
                or not isinstance(scanner, HaScanner)
            ):
                continue
            adapters.append({
                "name": getattr(scanner, "name", None) or source,
                "source": source,
                "rssi": heard.get(str(source).upper()),
            })
    except Exception:  # noqa: BLE001 — options list only, never break the flow
        return []
    adapters.sort(
        key=lambda s: (
            s["rssi"] is None,
            -s["rssi"] if isinstance(s["rssi"], int) else 0,
            str(s["name"]).lower(),
        )
    )
    return adapters


def local_adapter_source(client: BleakClient) -> str | None:
    """MAC of the local adapter that carries ``client``, or None.

    None for a proxy-carried connection or when habluetooth does not say
    which scanner connected. The adapter MAC is what BlueZ keys a bond
    on (via the adapter object) and what the Bluetooth adapter option
    stores.
    """
    if not is_local_bluez_connection(client):
        return None
    scanner = getattr(client, "_connected_scanner", None)
    source = getattr(scanner, "source", None)
    return str(source).upper() if source else None


def is_local_bluez_connection(client: BleakClient) -> bool:
    """Whether a BleakClient connection is carried by the local BlueZ stack.

    Bond state is per-controller: a bond in BlueZ says nothing about an
    ESPHome proxy's NVS and vice versa. habluetooth routes connects by
    RSSI, so even a "Direct BLE" probe may ride a remote scanner — any
    conclusion drawn from an auth error about the *BlueZ* bond is only
    valid when the connection actually went through BlueZ.
    """
    try:
        backend = getattr(client, "_backend", None)
        if backend is None:
            return False
        return "bluezdbus" in (type(backend).__module__ or "")
    except Exception:  # noqa: BLE001
        return False


def _scanner_device_label(item) -> str:
    """Return 'scanner (rssi dBm)' for a debug line, never raising."""
    scanner = getattr(item, "scanner", None)
    name = getattr(scanner, "name", None) or getattr(scanner, "source", "?")
    rssi = getattr(getattr(item, "advertisement", None), "rssi", None)
    return f"{name} ({rssi} dBm)"


def _is_invalid_rssi(item) -> bool:
    """True for the -127 sentinel BlueZ leaves after invalidating RSSI."""
    rssi = getattr(getattr(item, "advertisement", None), "rssi", None)
    return isinstance(rssi, (int, float)) and rssi <= -127


class _LocalBluezHaBleakClient(HaBleakClientWithServiceCache):
    """HA BLE client that only considers local BlueZ scanners.

    With ``_fixed_source`` set (subclasses from local_bluez_client_class)
    it considers exactly one local adapter: when that adapter does not
    receive the shaver or has no free slot, the connect fails rather than
    moving to another adapter — the message names the ones that do
    receive it, so the log says why.
    """

    _fixed_source: str = ""

    def _async_get_best_available_backend_and_device(self, manager):
        """Select a HA-managed backend from local adapters only.

        These are private habluetooth hooks. If their signature changes, fall
        back to HA's normal selector; callers still verify the connected
        backend with is_local_bluez_connection() before using it.
        """
        try:
            address = self._HaBleakClientWrapper__address  # noqa: SLF001
            backend_for_device = getattr(
                self, "_async_get_backend_for_ble_device"
            )
            all_devices = manager.async_scanner_devices_by_address(address, True)
            if self._fixed_source:
                return self._fixed_backend(
                    manager, address, all_devices, backend_for_device
                )
            local_devices = [
                item for item in all_devices if isinstance(item.scanner, HaScanner)
            ]
            local_devices.sort(
                key=lambda item: (
                    item.advertisement.rssi
                    if isinstance(item.advertisement.rssi, (int, float))
                    else -999
                ),
                reverse=True,
            )

            for item in local_devices:
                backend = backend_for_device(
                    manager, item.scanner, item.ble_device
                )
                if backend is not None:
                    # Shows whether the pin overrode a remote scanner that
                    # HA's own selector might have preferred.
                    if _LOGGER.isEnabledFor(logging.DEBUG):
                        _LOGGER.debug(
                            "%s: Direct Bluetooth pinned to %s; "
                            "skipped remote scanners: %s",
                            address,
                            _scanner_device_label(item),
                            ", ".join(
                                _scanner_device_label(other)
                                for other in all_devices
                                if not isinstance(other.scanner, HaScanner)
                            )
                            or "none",
                        )
                    return backend

            if local_devices:
                raise BleakError(
                    f"No local Bluetooth adapter with an available connection "
                    f"slot can reach {address}"
                )
            raise BleakError(
                f"No local Bluetooth adapter can currently reach {address}"
            )
        except (AttributeError, TypeError):
            _LOGGER.warning(
                "habluetooth private backend-selection API changed; "
                "falling back to normal HA selection and verifying the "
                "connected adapter afterwards",
                exc_info=True,
            )
            fallback = getattr(
                super(), "_async_get_best_available_backend_and_device", None
            )
            if fallback is None:
                raise BleakError(
                    "habluetooth no longer exposes the backend-selection hook "
                    "required to pin Direct Bluetooth to a local adapter"
                )
            return fallback(manager)

    def _fixed_backend(self, manager, address, all_devices, backend_for_device):
        """Backend of the fixed local adapter, or BleakError."""
        wanted = self._fixed_source.upper()
        fixed = next(
            (
                item for item in all_devices
                if isinstance(item.scanner, HaScanner)
                and str(getattr(item.scanner, "source", "")).upper() == wanted
                # A -127 entry is a BlueZ RSSI-invalidation leftover,
                # not a packet: the adapter does not receive the shaver.
                and not _is_invalid_rssi(item)
            ),
            None,
        )
        others = ", ".join(
            _scanner_device_label(item)
            for item in all_devices
            if item is not fixed and not _is_invalid_rssi(item)
        ) or "none"
        if fixed is not None:
            backend = backend_for_device(manager, fixed.scanner, fixed.ble_device)
            if backend is not None:
                _LOGGER.debug(
                    "%s: connecting through fixed adapter %s; other paths: %s",
                    address, _scanner_device_label(fixed), others,
                )
                return backend
            raise BleakError(
                f"Bluetooth adapter {_scanner_device_label(fixed)} has no "
                f"free connection slot for {address}"
            )
        lookup = getattr(manager, "async_scanner_by_source", None)
        fixed_scanner = lookup(self._fixed_source) if lookup else None
        raise BleakError(
            f"Bluetooth adapter "
            f"{getattr(fixed_scanner, 'name', None) or self._fixed_source}"
            f" does not receive {address}; received by: {others}"
        )


_FIXED_CLIENT_CLASSES: dict[str, type] = {}


def local_bluez_client_class(source: str | None = None):
    """Return the pinned HA client, or normal HA client if hooks disappeared.

    ``source`` (a local adapter MAC from the Bluetooth adapter option)
    pins the connect to that one adapter; None/"auto" picks the strongest
    local adapter as before. One subclass per source is cached so
    repeated connects reuse it.
    """
    required_hooks = (
        "_async_get_best_available_backend_and_device",
        "_async_get_backend_for_ble_device",
    )
    if not all(
        hasattr(HaBleakClientWithServiceCache, hook) for hook in required_hooks
    ):
        return HaBleakClientWithServiceCache
    wanted = _fixed(source)
    if wanted is None:
        return _LocalBluezHaBleakClient
    cls = _FIXED_CLIENT_CLASSES.get(wanted)
    if cls is None:
        cls = type(
            "FixedLocalBluezHaBleakClient",
            (_LocalBluezHaBleakClient,),
            {"_fixed_source": wanted},
        )
        _FIXED_CLIENT_CLASSES[wanted] = cls
    return cls


# Return values of async_unpair_bridge_slot.
UNPAIR_OK = "unpaired"
UNPAIR_UNCONFIRMED = "unconfirmed"
UNPAIR_UNAVAILABLE = "unavailable"
UNPAIR_FAILED = "failed"


# Slots whose bond state we changed ourselves, keyed by (esp, bridge_id)
# with the time of the change. A config flow can outlive the state its
# probe was taken from — a discovery banner sits unopened while the user
# pairs or removes a shaver elsewhere — and the flow objects holding those
# probes are not reachable from here. This is the hand-off point instead:
# whoever changes a slot records it, and the picker re-probes exactly the
# slots that went stale rather than everything.
DATA_CHANGED_SLOTS = "philips_shaver_changed_slots"


@callback
def note_slot_changed(
    hass: HomeAssistant, esp_device_name: str, bridge_id: str
) -> None:
    """Record that this slot's bond state just changed."""
    changed = hass.data.setdefault(DATA_CHANGED_SLOTS, {})
    changed[(esp_device_name.lower(), bridge_id.lower())] = time.monotonic()


@callback
def slot_changed_at(
    hass: HomeAssistant, esp_device_name: str, bridge_id: str
) -> float:
    """When this slot last changed, or 0.0 if we never touched it."""
    changed = hass.data.get(DATA_CHANGED_SLOTS) or {}
    return changed.get((esp_device_name.lower(), bridge_id.lower()), 0.0)


async def async_unpair_bridge_slot(
    hass: HomeAssistant,
    esp_device_name: str,
    bridge_id: str,
    timeout: float = 4.0,
) -> str:
    """Clear a bridge slot's bond and wait for the bridge to confirm.

    Fires the slot's ``ble_unpair`` ESPHome service, then waits for the
    bridge's ``unpaired`` status event (deferred by the bridge's drain
    window so the BLE stack can settle). Shared by the config-flow reset
    step and entry removal so both treat a silent failure the same way.

    Returns one of ``UNPAIR_OK`` (bridge confirmed), ``UNPAIR_UNCONFIRMED``
    (call succeeded but no event within ``timeout`` — the bridge may have
    wedged, or runs a firmware without the ``unpaired`` event),
    ``UNPAIR_UNAVAILABLE`` (service missing — bridge offline or firmware
    < 1.8.0), or ``UNPAIR_FAILED`` (the service call raised).
    """
    svc_name = f"{esp_device_name}_ble_unpair"
    if bridge_id:
        svc_name += f"_{bridge_id}"

    if not hass.services.has_service("esphome", svc_name):
        return UNPAIR_UNAVAILABLE

    unpair_done = asyncio.Event()

    @callback
    def _on_status(event: Event) -> None:
        data = event.data
        if data.get("status") != "unpaired":
            return
        # bridge_id compared case-insensitively (HA lowercases service names)
        if data.get("bridge_id", "").lower() != bridge_id.lower():
            return
        unpair_done.set()

    unsub = hass.bus.async_listen(ESP_STATUS_EVENT_NAME, _on_status)
    try:
        try:
            await hass.services.async_call(
                "esphome", svc_name, {}, blocking=True
            )
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("ble_unpair on %s failed: %s", esp_device_name, err)
            return UNPAIR_FAILED

        try:
            await asyncio.wait_for(unpair_done.wait(), timeout=timeout)
            note_slot_changed(hass, esp_device_name, bridge_id)
            return UNPAIR_OK
        except asyncio.TimeoutError:
            # Debug, not warning: a Mode A bridge ignores ble_unpair by
            # design (never emits `unpaired`), so callers decide how loud
            # an unconfirmed outcome should be for their context.
            _LOGGER.debug(
                "ble_unpair on %s did not confirm within %.0fs",
                esp_device_name, timeout,
            )
            return UNPAIR_UNCONFIRMED
    finally:
        unsub()


_PROP_LETTERS = {
    "R": "read",
    "W": "write",
    "w": "write-without-response",
    "N": "notify",
    "I": "indicate",
}


def _canonical_uuid(uuid: str) -> str:
    """Expand 16/32-bit UUIDs to the 128-bit Bluetooth Base form, lowercase."""
    u = uuid.strip().lower()
    if u.startswith("0x"):
        u = u[2:]
    if len(u) == 4:
        return f"0000{u}-0000-1000-8000-00805f9b34fb"
    if len(u) == 8:
        return f"{u}-0000-1000-8000-00805f9b34fb"
    return u


def _parse_service_chars(raw: str) -> list[dict[str, Any]]:
    """Parse a bridge ``service_chars`` field: "uuid/props/handle,...".

    The bridge reports ESP-IDF's ``char_handle``, the characteristic's
    *value* handle. ``handle`` here is the declaration handle (value - 1),
    the one bleak/BlueZ and the test fixtures use.
    """
    chars: list[dict[str, Any]] = []
    for item in filter(None, raw.split(",")):
        parts = item.split("/")
        entry: dict[str, Any] = {
            "uuid": _canonical_uuid(parts[0]),
            "properties": [
                _PROP_LETTERS[c] for c in (parts[1] if len(parts) > 1 else "")
                if c in _PROP_LETTERS
            ],
            "handle": None,
        }
        if len(parts) > 2 and parts[2]:
            try:
                value_handle = int(parts[2], 16)
            except ValueError:
                value_handle = 0
            if value_handle > 0:
                entry["handle"] = value_handle - 1
        chars.append(entry)
    return chars


class ShaverTransport(abc.ABC):
    """Abstract BLE transport for Philips Shaver."""

    @abc.abstractmethod
    async def connect(self) -> None:
        """Establish persistent connection for live monitoring."""

    @abc.abstractmethod
    async def disconnect(self) -> None:
        """Disconnect and clean up."""

    @property
    @abc.abstractmethod
    def is_connected(self) -> bool:
        """Return True if the transport has an active connection."""

    @property
    def is_bridge_alive(self) -> bool:
        """Return True if the bridge (ESP) is reachable. Same as is_connected for direct BLE."""
        return self.is_connected

    @property
    def is_shaver_connected(self) -> bool:
        """Return True if the shaver BLE link is active. Same as is_connected for direct BLE."""
        return self.is_connected

    @property
    def connection_path(self) -> str | None:
        """Label of the adapter/bridge currently carrying the connection."""
        return None

    @property
    def connection_rssi(self) -> int | None:
        """RSSI seen by the scanner currently carrying the connection.

        Distinct from ``async_last_service_info`` which returns the RSSI from
        whichever scanner has the freshest advertisement — that scanner may
        differ from the one serving the active link when multiple scanners
        see the device with different RSSI.
        """
        return None

    @abc.abstractmethod
    async def read_char(self, char_uuid: str) -> bytes | None:
        """Read a single GATT characteristic."""

    @abc.abstractmethod
    async def read_chars(self, char_uuids: list[str]) -> dict[str, bytes | None]:
        """Read multiple GATT characteristics (polling pattern)."""

    @abc.abstractmethod
    async def write_char(self, char_uuid: str, data: bytes) -> None:
        """Write data to a GATT characteristic."""

    @abc.abstractmethod
    async def subscribe(
        self, char_uuid: str, cb: Callable[[str, bytes], None]
    ) -> None:
        """Subscribe to notifications on a characteristic."""

    @abc.abstractmethod
    async def unsubscribe(self, char_uuid: str) -> None:
        """Unsubscribe from notifications on a characteristic."""

    @abc.abstractmethod
    async def unsubscribe_all(self) -> None:
        """Unsubscribe from all active notification subscriptions."""

    async def set_notify_throttle(self, ms: int) -> None:
        """Set the notification throttle on the bridge (no-op for direct BLE)."""

    @abc.abstractmethod
    def set_disconnect_callback(self, cb: Callable[[], None]) -> None:
        """Register a callback invoked when the connection drops."""


# ---------------------------------------------------------------------------
# BleakTransport — wraps existing direct BLE code
# ---------------------------------------------------------------------------


async def _cleanup_disconnected_client(client: BleakClient) -> None:
    """Close the private D-Bus connection bleak opened for this client.

    bleak only tears this down inside ``BleakClient.disconnect()`` — a
    remote disconnect (``disconnected_callback``) never calls it, so the
    connection is otherwise left open — and stays open, since dbus-fast
    registers its socket with the event loop (``loop.add_reader``), which
    keeps it alive until the process exits, not until Python garbage-collects it.
    Until it actually closes, BlueZ keeps every ``StartNotify``
    registration made on it alive and re-arms them on the next connect
    (see mtheli/philips_sonicare_ble#45 — same bleak/BlueZ mechanism).

    Also used at call sites where the client may still be connected: on a
    dead client, ``disconnect()`` is a fast no-op (skips BlueZ's
    ``Device1.Disconnect`` since the link is already down, then closes
    bleak's own bus). On a live one, it sends that D-Bus call and bleak
    bounds the wait for BlueZ's reply itself (its own internal 10s
    timeout) before closing the bus — an outer timeout here must not be
    shorter than that, or it cancels ``disconnect()`` before it reaches
    the bus-closing step, leaking the bus instead of closing it.
    """
    address = getattr(client, "address", "?")
    try:
        await client.disconnect()
    except Exception as err:  # noqa: BLE001
        _LOGGER.debug("Bus cleanup for %s raised (ignored): %s", address, err)
    else:
        _LOGGER.debug("Bus cleanup for %s done", address)


class BleakTransport(ShaverTransport):
    """Direct BLE transport using bleak."""

    def __init__(
        self,
        hass: HomeAssistant,
        address: str,
        bluetooth_adapter: Callable[[], str | None] | None = None,
    ) -> None:
        self._hass = hass
        self._address = address
        # Read on every connect, like the bridge's pipelined-reads switch.
        self._bluetooth_adapter = bluetooth_adapter or (lambda: None)
        self._client: BleakClient | None = None
        self._disconnect_cb: Callable[[], None] | None = None
        self._last_read_errors: dict[str, str] = {}
        self._connection_path: str | None = None
        self._connected_scanner = None
        # Serialize transport state changes across connect and shutdown.
        self._connect_lock = asyncio.Lock()
        self.last_list_error: str | None = None

    @property
    def is_connected(self) -> bool:
        return self._client is not None and self._client.is_connected

    @property
    def connection_path(self) -> str | None:
        return self._connection_path if self.is_connected else None

    @property
    def connection_rssi(self) -> int | None:
        if not self.is_connected or self._connected_scanner is None:
            return None
        try:
            result = self._connected_scanner.get_discovered_device_advertisement_data(
                self._address
            )
        except Exception:  # noqa: BLE001
            return None
        if not result:
            return None
        _device, adv = result
        rssi = getattr(adv, "rssi", None)
        if rssi is None or rssi <= -127:
            return None
        return int(rssi)

    async def connect(self) -> None:
        # Reuse an active client after partial setup failure, and avoid
        # overlapping client establishment and shutdown operations.
        async with self._connect_lock:
            if self.is_connected:
                return
            if self._client is not None:
                # The BlueZ disconnected callback for this client was
                # never delivered (link already dead) — still need
                # disconnect() to close bleak's own D-Bus connection for
                # it, or it leaks (see _cleanup_disconnected_client).
                await _cleanup_disconnected_client(self._client)
            self._client = None
            self._connection_path = None
            self._connected_scanner = None

            fixed = _fixed(self._bluetooth_adapter())
            kind = "fixed"
            if fixed is None:
                fixed = await self._async_paired_adapter()
                kind = "paired"
            scanner_device = local_bluez_scanner_device_from_address(
                self._hass, self._address, fixed
            )
            if not scanner_device:
                if fixed is not None:
                    others = ", ".join(
                        f"{p['name']} ({p['rssi']} dBm)"
                        for p in describe_available_paths(
                            self._hass, self._address
                        )
                    ) or "none"
                    raise TransportError(
                        f"Device {self._address} is not received by the "
                        f"{kind} Bluetooth adapter "
                        f"{_scanner_name_by_source(self._hass, fixed) or fixed}"
                        f"; received by: {others}"
                    )
                raise TransportError(
                    f"Device {self._address} is not reachable via a local "
                    "Bluetooth adapter"
                )
            device = scanner_device.ble_device
            assigned = False

            def _on_disconnect(disconnected_client):
                if disconnected_client is not self._client:
                    if assigned:
                        _LOGGER.debug(
                            "%s: ignoring stale BLE disconnect callback",
                            self._address,
                        )
                        return
                    # A disconnect during bleak_establish() still needs to
                    # reach the coordinator's advertisement wake gate.
                    #
                    # Deliberately NOT scheduling cleanup here: this client
                    # is still owned by the in-flight bleak_establish()
                    # retry loop, which reuses the same client/bus across
                    # attempts. Calling disconnect() on it concurrently
                    # would close the bus a live retry attempt still needs.
                    # bleak's own connect() already tears down each failed
                    # attempt's bus itself (AsyncExitStack callback), so
                    # nothing leaks here either way.
                    _LOGGER.info(
                        "%s: connection lost during setup", self._address
                    )
                    if self._disconnect_cb:
                        self._disconnect_cb()
                    return

                _LOGGER.info("%s: connection lost", self._address)
                self._client = None
                self._connection_path = None
                self._connected_scanner = None
                # Scheduled before the disconnect callback: if that
                # callback raises, cleanup must still happen or
                # disconnected_client leaks its bus.
                # disconnected_client is the now-dead client bleak handed
                # us; self._client is already None above, so nothing else
                # still references it.
                self._hass.async_create_task(
                    _cleanup_disconnected_client(disconnected_client)
                )
                if self._disconnect_cb:
                    self._disconnect_cb()

            client = await bleak_establish(
                local_bluez_client_class(fixed),
                device,
                "philips_shaver",
                disconnected_callback=_on_disconnect,
                timeout=15.0,
            )
            if not is_local_bluez_connection(client):
                path = describe_connection_path(self._hass, client, device)
                await _cleanup_disconnected_client(client)
                raise TransportError(
                    f"Device {self._address} connected via {path}, not a local "
                    "Bluetooth adapter"
                )
            if not client.is_connected:
                await _cleanup_disconnected_client(client)
                raise TransportError(
                    f"Device {self._address} disconnected during BLE setup"
                )

            self._client = client
            assigned = True
            self._connected_scanner = (
                getattr(client, "_connected_scanner", None)
                or scanner_device.scanner
            )
            self._connection_path = describe_connection_path(
                self._hass, client, device
            )
            _LOGGER.info(
                "%s: connected via %s", self._address, self._connection_path
            )

    async def _async_paired_adapter(self) -> str | None:
        """On Automatic: the local adapter holding the shaver's bond.

        The shaver keeps one pairing only, so a stronger adapter without
        a bond is useless: the shaver accepts the link and drops it again,
        every couple of seconds. Of several bonded adapters (one of them
        stale) the strongest that receives the shaver; a bonded adapter
        that does not receive it still wins over an unbonded one — the
        connect then fails with a readable reason instead of looping.
        None without any bond (first pairing) or when BlueZ cannot be
        asked: then the strongest local adapter, as before.
        """
        from .dbus_pairing import async_paired_adapters, is_dbus_available

        if not is_dbus_available():
            return None
        paired = await async_paired_adapters(self._address)
        if not paired:
            return None
        best: tuple[float, str] | None = None
        for source in paired:
            device = local_bluez_scanner_device_from_address(
                self._hass, self._address, source
            )
            if device is None:
                continue
            rssi = getattr(device.advertisement, "rssi", None)
            rank = rssi if isinstance(rssi, (int, float)) else -999
            if best is None or rank > best[0]:
                best = (rank, source)
        chosen = best[1] if best is not None else paired[0]
        _LOGGER.debug(
            "%s: automatic adapter choice limited to paired adapters %s: %s",
            self._address, ", ".join(paired), chosen,
        )
        return chosen

    async def disconnect(self) -> None:
        # Detach before awaiting BlueZ. Late callbacks should not clear a
        # replacement client; inform the coordinator once on disconnect.
        async with self._connect_lock:
            client = self._client
            self._client = None
            self._connection_path = None
            self._connected_scanner = None
            if client is None:
                return

            try:
                # Not gated on is_connected: if the BlueZ disconnected
                # callback was never delivered (see
                # test_intentional_disconnect_from_lost_link_still_notifies),
                # self._client still points to a dead client here. Calling
                # disconnect() unconditionally is what actually closes
                # bleak's own D-Bus connection for it.
                await client.disconnect()
            except Exception:  # noqa: BLE001
                _LOGGER.debug(
                    "%s: error disconnecting BLE client",
                    self._address,
                    exc_info=True,
                )
            else:
                _LOGGER.debug("%s: bus cleanup done", self._address)
            finally:
                if self._disconnect_cb:
                    self._disconnect_cb()

    def pop_read_error(self, char_uuid: str) -> str | None:
        """Return and clear the last read error for a characteristic, if any."""
        return self._last_read_errors.pop(char_uuid, None)

    async def list_services(self, timeout: float = 10.0) -> list[dict[str, Any]] | None:
        """Return the GATT table of the live connection in the bridge's format.

        Bleak resolved the table while connecting, so nothing goes over
        the air here. Each service is ``{"uuid", "characteristics":
        [{"uuid", "properties", "handle"}]}``. ``handle`` is the
        declaration handle, as BlueZ reports it; the ESPHome proxy backend
        reports the value handle, one higher. Returns None when not
        connected.
        """
        self.last_list_error = None
        if not self.is_connected:
            self.last_list_error = "not_connected"
            return None
        backend = getattr(self._client, "_backend", None)
        value_handles = "bluezdbus" not in (type(backend).__module__ or "")
        table: list[dict[str, Any]] = []
        try:
            for service in self._client.services:
                chars = []
                for char in service.characteristics:
                    handle = getattr(char, "handle", None)
                    if handle is not None and value_handles:
                        handle -= 1
                    chars.append({
                        "uuid": str(char.uuid).lower(),
                        "properties": list(char.properties),
                        "handle": handle,
                    })
                table.append({"uuid": str(service.uuid).lower(), "characteristics": chars})
        except Exception as err:  # noqa: BLE001 — services not resolved
            _LOGGER.debug("GATT table not available: %s", err)
            self.last_list_error = str(err)
            return None
        return table

    async def read_chars_connected(self, char_uuids: list[str]) -> dict[str, bytes | None]:
        """Read characteristics over the live connection, one after another.

        Unlike read_chars, which connects on its own for polling, this
        stops as soon as the shaver disconnects. A characteristic that
        answers with 0 bytes comes back as b"", a failed read as None.
        """
        results: dict[str, bytes | None] = {}
        for char_uuid in char_uuids:
            if not self.is_connected:
                break
            try:
                results[char_uuid] = bytes(await self._client.read_gatt_char(char_uuid))
            except Exception as e:  # noqa: BLE001
                _LOGGER.debug("Read failed for %s: %s", char_uuid, e)
                self._last_read_errors[char_uuid] = str(e)
                results[char_uuid] = None
        return results

    async def read_char(self, char_uuid: str) -> bytes | None:
        if not self.is_connected:
            return None
        try:
            value = await self._client.read_gatt_char(char_uuid)
            return bytes(value) if value else None
        except Exception as e:
            _LOGGER.debug("Read failed for %s: %s", char_uuid, e)
            self._last_read_errors[char_uuid] = str(e)
            return None

    async def read_chars(self, char_uuids: list[str]) -> dict[str, bytes | None]:
        """Connect-read-disconnect pattern for polling."""
        results: dict[str, bytes | None] = {u: None for u in char_uuids}
        device = local_bluez_device_from_address(self._hass, self._address)
        if not device:
            _LOGGER.warning(
                "Device %s not reachable via a local Bluetooth adapter",
                self._address,
            )
            return results

        client: BleakClient | None = None
        try:
            client = await bleak_establish(
                local_bluez_client_class(),
                device,
                "philips_shaver",
                timeout=15.0,
            )
            if not client or not client.is_connected:
                return results
            if not is_local_bluez_connection(client):
                path = describe_connection_path(self._hass, client, device)
                raise TransportError(
                    f"Device {self._address} connected via {path}, not a local "
                    "Bluetooth adapter"
                )

            for uuid in char_uuids:
                try:
                    value = await client.read_gatt_char(uuid)
                    if value:
                        results[uuid] = bytes(value)
                except Exception as e:
                    _LOGGER.debug("Read failed for %s: %s", uuid, e)
        except Exception as err:
            _LOGGER.debug("BLE poll error (device likely sleeping): %s", err)
        finally:
            # Not gated on is_connected: a client the shaver already
            # disconnected still needs disconnect() called to close
            # bleak's own D-Bus connection. Reuses the shared helper
            # instead of a duplicated inline try/except.
            if client:
                await _cleanup_disconnected_client(client)
        return results

    async def write_char(self, char_uuid: str, data: bytes) -> None:
        if not self.is_connected:
            raise TransportError("Not connected")
        await self._client.write_gatt_char(char_uuid, data)

    async def subscribe(
        self, char_uuid: str, cb: Callable[[str, bytes], None]
    ) -> None:
        if not self.is_connected:
            raise TransportError("Not connected")

        def _bleak_cb(_sender, data):
            cb(char_uuid, data)

        await self._client.start_notify(char_uuid, _bleak_cb)

    async def unsubscribe(self, char_uuid: str) -> None:
        if not self.is_connected:
            return
        try:
            await self._client.stop_notify(char_uuid)
        except Exception:
            pass

    async def unsubscribe_all(self) -> None:
        pass  # bleak handles cleanup on disconnect

    def set_disconnect_callback(self, cb: Callable[[], None]) -> None:
        self._disconnect_cb = cb


# ---------------------------------------------------------------------------
# EspBridgeTransport — via ESP32 ESPHome bridge
# ---------------------------------------------------------------------------


class EspBridgeTransport(ShaverTransport):
    """BLE transport via ESP32 ESPHome bridge.

    Outbound: HA service calls (ble_read_char, ble_write_char, etc.)
    Inbound: HA events (esphome.philips_shaver_ble_data) with uuid + payload.
    """

    # Class default so instances built without __init__ (tests) have it too.
    _bond_keys_fix: bool = False

    def __init__(
        self,
        hass: HomeAssistant,
        address: str,
        esphome_device_name: str,
        esp_bridge_id: str = "",
        pipelined_reads_enabled: bool = True,
    ) -> None:
        self._hass = hass
        self._address = address
        self._device_name = esphome_device_name  # e.g. "atom_lite"
        # Lowercase: HA's ServiceRegistry lowercases service names, so the
        # bridge_id suffix is always lowercase on the wire — canonicalize so
        # service-name building and bridge_id event filtering stay consistent.
        self._esp_bridge_id = (esp_bridge_id or "").lower()  # e.g. "shaver" — suffix for multi-device ESP
        self._setup_done = False  # event listeners registered
        self._shaver_connected = False  # ESP↔Shaver BLE link active
        self._esp_alive = False  # heartbeat received from ESP
        self._last_heartbeat: float = 0.0
        self._disconnect_cb: Callable[[], None] | None = None
        self._event_unsub: Callable | None = None
        self._status_unsub: Callable | None = None
        self._heartbeat_check_unsub: Callable | None = None
        # Waiters per characteristic. A list, not a single slot: with the
        # pipelined poll cycle a concurrent entity/service read of the
        # same uuid must not clobber the poll's future (both waiters get
        # resolved by the one bridge reply).
        self._pending_reads: dict[str, list[asyncio.Future[bytes | None]]] = {}
        # User opt-out from the options flow; the entry reloads on change,
        # so this is fixed for the transport's lifetime.
        self._pipelined_reads_enabled = pipelined_reads_enabled
        # True once the bridge reported a firmware that serialises
        # overlapping GATT reads (>= BRIDGE_PIPELINED_READS_VERSION) and the
        # user hasn't disabled pipelining. Computed once per version report,
        # not per poll.
        self._pipelined_reads = False
        self._last_read_errors: dict[str, str] = {}
        self._notify_callbacks: dict[str, Callable[[str, bytes], None]] = {}
        # Pre-set MAC filter from config to prevent cross-device event mixing
        self._detected_mac: str | None = address if ":" in address else None
        self._bridge_version: str | None = None
        # Build environment reported by the bridge (info events, firmware
        # >= 1.12.0): which ESPHome/ESP-IDF the running firmware was built
        # with. Purely diagnostic — surfaced by the ESP Build sensor.
        self._esphome_version: str | None = None
        self._idf_version: str | None = None
        # True once the bridge reports that its firmware carries ESPHome's
        # workaround for the ESP-IDF bond loss (esphome#22559, firmware
        # >= 1.15.1). Bridges without the workaround, and older bridge
        # firmware, never send it.
        self._bond_keys_fix = False
        # Chip and where rotating peer addresses get resolved (firmware
        # >= 1.14.2): "host", "ctrl" or "ctrl_priv". Diagnostic — surfaced
        # by the ESP Chip sensor.
        self._chip: str | None = None
        self._addr_res: str | None = None
        # Called when any of the build fields above changes. The info event
        # often arrives after the coordinator's setup has already read them
        # (e.g. right after a reflash), so checks that depend on them must
        # re-run then instead of waiting for the next shaver connection.
        self._build_info_cb: Callable[[], None] | None = None
        # Called with False when the bridge gives up on the pairing for now,
        # and with True when the shaver is ready again.
        self._pairing_cb: Callable[[bool], None] | None = None
        self._pending_info: asyncio.Future[dict[str, str]] | None = None
        self._needs_resubscribe = False
        self._ready_event = asyncio.Event()
        # Counts "disconnected" status events. The coordinator compares
        # this against the count it saw when live setup ran to detect
        # reconnects it never observed: the shaver can drop the link and
        # be back within ~0.3 s, faster than the monitor loop wakes, so
        # is_connected never reads False from the loop's perspective and
        # the fresh read batch never runs. "disconnected" fires exactly
        # once per real disconnect — unlike "ready", which the bridge
        # heartbeat re-fires while no subscriptions exist and which would
        # oscillate with a teardown/re-setup cycle.
        self._disconnect_count = 0
        self._last_uptime: int | None = None
        self._boot_time: datetime | None = None
        # char uuid → service uuid from the last list_services() call
        self._listed_char_services: dict[str, str] = {}
        # characteristics whose last read returned 0 bytes
        self._empty_reads: set[str] = set()

    def _svc_name(self, action: str) -> str:
        """Full ESPHome service name, e.g. 'atom_lite_ble_read_char_shaver'."""
        base = f"{self._device_name}_{action}"
        if self._esp_bridge_id:
            return f"{base}_{self._esp_bridge_id}"
        return base

    def _get_service_uuid(self, char_uuid: str) -> str:
        """Look up the parent service UUID for a characteristic UUID.

        The GATT table of the last list_services() call comes first: it is
        what this shaver actually has. CHAR_SERVICE_MAP covers the known
        characteristics before (or without) such a call.
        """
        svc = self._listed_char_services.get(char_uuid.lower()) or CHAR_SERVICE_MAP.get(
            char_uuid
        )
        if not svc:
            raise TransportError(
                f"No service UUID mapping for characteristic {char_uuid}"
            )
        return svc

    def _cancel_pending_reads(self) -> None:
        """Cancel all pending read futures (e.g. after ESP API disconnect)."""
        if not self._pending_reads:
            return
        count = sum(len(futures) for futures in self._pending_reads.values())
        for futures in self._pending_reads.values():
            for future in futures:
                if not future.done():
                    future.set_result(None)
        self._pending_reads.clear()
        _LOGGER.debug("Cancelled %d pending reads", count)

    def _resolve_pending_reads(
        self, uuid: str, result: bytes | None
    ) -> bool:
        """Resolve every waiter registered for ``uuid``.

        Returns True if at least one waiter was resolved.
        """
        futures = self._pending_reads.pop(uuid, None)
        if not futures:
            return False
        for future in futures:
            if not future.done():
                future.set_result(result)
        return True

    def _discard_pending_read(
        self, uuid: str, future: asyncio.Future[bytes | None]
    ) -> None:
        """Remove one waiter without touching others for the same uuid."""
        futures = self._pending_reads.get(uuid)
        if not futures:
            return
        try:
            futures.remove(future)
        except ValueError:
            pass
        if not futures:
            self._pending_reads.pop(uuid, None)

    @property
    def detected_mac(self) -> str | None:
        """Return the shaver's BLE MAC address detected from events."""
        return self._detected_mac

    @property
    def bridge_version(self) -> str | None:
        """Return the ESP bridge component version (from status events)."""
        return self._bridge_version

    @property
    def esphome_version(self) -> str | None:
        return self._esphome_version

    @property
    def idf_version(self) -> str | None:
        return self._idf_version

    @property
    def bond_keys_fix(self) -> bool:
        return self._bond_keys_fix

    def _update_bond_keys_fix(self, data: Mapping[str, Any]) -> bool:
        """Take the bond-keys flag from an info event; True if it changed.

        Every info event of bridge >= 1.12.0 carries ``idf_version``, so a
        missing flag next to it means the workaround is not in this build.
        Events without ``idf_version`` (heartbeats) leave the flag alone.
        """
        if "idf_version" not in data:
            return False
        fix = str(data.get("bond_keys_fix", "")).strip().strip("\"'") == "true"
        if fix == self._bond_keys_fix:
            return False
        self._bond_keys_fix = fix
        return True

    @property
    def chip(self) -> str | None:
        return self._chip

    @property
    def addr_res(self) -> str | None:
        return self._addr_res

    def set_build_info_callback(self, cb: Callable[[], None]) -> None:
        """Register a callback for changes of the reported build fields."""
        self._build_info_cb = cb

    def set_pairing_callback(self, cb: Callable[[bool], None]) -> None:
        """Register a callback for the pairing failing or working again."""
        self._pairing_cb = cb

    def _report_pairing(self, data: Mapping[str, Any]) -> None:
        """Pass on what a status event says about the pairing."""
        if self._pairing_cb is None:
            return
        # Before the shaver's MAC is known, only the slot tells the shavers
        # on one ESP apart.
        slot = str(data.get("bridge_id", "")).lower()
        if slot and self._esp_bridge_id and slot != self._esp_bridge_id:
            return
        status = data.get("status")
        if status == "auth_failed":
            self._pairing_cb(False)
        # The bridge also reports "ready" when the encryption has failed and
        # it only gave up waiting. Firmware before 1.16.0 does not tell.
        elif status == "ready" and data.get("auth_failed") != "true":
            self._pairing_cb(True)

    @property
    def bridge_boot_time(self) -> datetime | None:
        """Return the ESP bridge boot timestamp.

        Computed from uptime on first sighting and refreshed only on
        detected restart (uptime regression) — stable during runtime.
        """
        return self._boot_time

    @property
    def is_bridge_alive(self) -> bool:
        """Return True if the ESP bridge is reachable (heartbeat within timeout)."""
        if not self._setup_done:
            return False
        if not self._hass.services.has_service("esphome", self._svc_name("ble_read_char")):
            return False
        return self._esp_alive

    @property
    def is_shaver_connected(self) -> bool:
        """Return True if the ESP↔Shaver BLE link is active."""
        return self._shaver_connected

    @property
    def is_connected(self) -> bool:
        return self.is_bridge_alive and self._shaver_connected

    @property
    def connection_path(self) -> str | None:
        return self._device_name if self._esp_alive else None

    @property
    def disconnect_count(self) -> int:
        """Number of BLE "disconnected" status events seen so far."""
        return self._disconnect_count

    @property
    def needs_resubscribe(self) -> bool:
        """True when the ESP bridge rebooted and subscriptions need re-setup."""
        return self._needs_resubscribe

    def acknowledge_resubscribe(self) -> None:
        """Clear the resubscribe flag after coordinator has re-established subscriptions."""
        self._needs_resubscribe = False

    async def connect(self) -> None:
        """Start listening for ESP32 bridge events."""
        # Check if ESPHome service is available (device connected and registered)
        svc = self._svc_name("ble_read_char")
        if not self._hass.services.has_service("esphome", svc):
            raise TransportError(
                f"ESPHome service esphome.{svc} not available yet"
            )

        if self._event_unsub:
            self._setup_done = True
            # Re-wait for bridge if it went offline and came back
            if not self._esp_alive:
                await self._wait_for_bridge()
            return

        @callback
        def _handle_event(event: Event) -> None:
            data = event.data
            _LOGGER.log(TRACE, "BLE data event: uuid=%s, pending=%s",
                        data.get("uuid", "?"), list(self._pending_reads.keys()))

            mac = data.get("mac", "")

            # Filter: only process events from our shaver (once MAC is known)
            if mac and self._detected_mac and mac.upper() != self._detected_mac.upper():
                return

            uuid = data.get("uuid", "")
            payload_hex = data.get("payload", "")
            error = data.get("error", "")

            # Handle error events from ESP (not_found, not_connected, gatt_err_*)
            if error and uuid and uuid in self._pending_reads:
                self._last_read_errors[uuid] = error
                self._resolve_pending_reads(uuid, None)
                _LOGGER.debug("ESP read error for %s: %s", uuid, error)
                return

            if not uuid:
                return

            if not payload_hex:
                self._on_empty_payload(uuid, error)
                return

            if mac and not self._detected_mac:
                self._detected_mac = mac
                _LOGGER.debug("Detected shaver MAC: %s", mac)

            try:
                payload = bytes.fromhex(payload_hex)
            except ValueError:
                _LOGGER.warning("Invalid hex payload: %s", payload_hex)
                return

            # Resolve pending read(s)
            if self._resolve_pending_reads(uuid, payload):
                _LOGGER.log(TRACE, "Resolved pending read for %s", uuid)
            else:
                _LOGGER.log(TRACE, "No pending read for %s", uuid)

            # Fire notification callback
            if uuid in self._notify_callbacks:
                self._notify_callbacks[uuid](uuid, payload)

        self._event_unsub = self._hass.bus.async_listen(
            ESP_EVENT_NAME, _handle_event
        )

        # Listen for ESP↔Shaver BLE status events (connected/disconnected/ready/heartbeat)
        @callback
        def _handle_status_event(event: Event) -> None:
            mac = event.data.get("mac", "")

            # Filter: only process status events from our shaver (once MAC is known)
            if mac and self._detected_mac and mac.upper() != self._detected_mac.upper():
                return

            status = event.data.get("status", "")

            # Store bridge component version if present
            version = event.data.get("version")
            if version:
                # Defensive: normalise stray surrounding quotes/whitespace so a
                # firmware that reports e.g. '"1.8.2"' still parses as 1.8.2.
                if isinstance(version, str):
                    version = version.strip().strip("\"'").strip()
                if version != self._bridge_version:
                    self._bridge_version = version
                    try:
                        self._pipelined_reads = (
                            self._pipelined_reads_enabled
                            and Version(version)
                            >= Version(BRIDGE_PIPELINED_READS_VERSION)
                        )
                    except Exception:  # noqa: BLE001 — unparseable (dev build)
                        self._pipelined_reads = False

            # Build-environment fields ride on info events only (not on
            # heartbeats), so keep the last seen value.
            build_changed = False
            for key, attr in (
                ("esphome_version", "_esphome_version"),
                ("idf_version", "_idf_version"),
                ("chip", "_chip"),
                ("addr_res", "_addr_res"),
            ):
                value = event.data.get(key)
                if value:
                    value = str(value).strip().strip("\"'").strip()
                    if value != getattr(self, attr):
                        setattr(self, attr, value)
                        build_changed = True
            if self._update_bond_keys_fix(event.data):
                build_changed = True
            if build_changed and self._build_info_cb is not None:
                self._build_info_cb()

            self._report_pairing(event.data)

            # Every status event (including heartbeat) proves ESP is alive
            self._last_heartbeat = time.monotonic()
            was_alive = self._esp_alive
            was_connected = self._shaver_connected

            if not self._esp_alive:
                self._esp_alive = True

            # Detect ESP restart via uptime regression.  After reboot the
            # bridge loses all BLE subscriptions, but HA's notify_callbacks
            # still hold stale entries.  Clear them so the "ready" handler
            # below flags a resubscribe.  Fires on info/heartbeat/ready
            # events (all include uptime_s).
            uptime_str = event.data.get("uptime_s")
            if uptime_str is not None:
                try:
                    new_uptime = int(uptime_str)
                    is_restart = (
                        self._last_uptime is not None
                        and new_uptime < self._last_uptime
                    )
                    if is_restart:
                        _LOGGER.info(
                            "ESP bridge restarted (uptime %ds → %ds) — "
                            "clearing stale subscriptions",
                            self._last_uptime, new_uptime,
                        )
                        self._notify_callbacks.clear()
                        self._needs_resubscribe = True
                    # Set boot_time on first sighting and on every restart —
                    # keeps the timestamp stable during normal runtime.
                    if is_restart or self._boot_time is None:
                        self._boot_time = datetime.now(timezone.utc) - timedelta(
                            seconds=new_uptime
                        )
                    self._last_uptime = new_uptime
                except ValueError:
                    pass

            if status == "info":
                # Filter by bridge_id if present (multi-device ESP).
                # Lowercase to match the canonicalized self._esp_bridge_id.
                event_bridge_id = event.data.get("bridge_id", "").lower()
                if event_bridge_id and self._esp_bridge_id and event_bridge_id != self._esp_bridge_id:
                    return
                # Only set _detected_mac from info events (bridge_id filtered)
                if mac and not self._detected_mac:
                    self._detected_mac = mac
                paired = event.data.get("paired")
                if paired is not None:
                    self._ble_paired = paired
                ble_connected = event.data.get("ble_connected")
                if ble_connected is not None:
                    self._shaver_connected = ble_connected == "true"
                if self._pending_info and not self._pending_info.done():
                    self._pending_info.set_result(dict(event.data))
            elif status == "heartbeat":
                ble_connected = event.data.get("ble_connected") == "true"
                self._shaver_connected = ble_connected
                if not ble_connected:
                    self._cancel_pending_reads()
            elif status == "ready":
                self._shaver_connected = True
                self._ready_event.set()
                if not self._notify_callbacks:
                    self._needs_resubscribe = True
            elif status == "connected":
                pass  # GATT discovery still in progress
            elif status == "disconnected":
                self._shaver_connected = False
                self._disconnect_count += 1
                self._cancel_pending_reads()

            # Fire callback when any component of state changed
            if self._disconnect_cb and (
                was_alive != self._esp_alive
                or was_connected != self._shaver_connected
            ):
                self._disconnect_cb()

        self._status_unsub = self._hass.bus.async_listen(
            ESP_STATUS_EVENT_NAME, _handle_status_event
        )

        # Periodic heartbeat timeout check
        @callback
        def _check_heartbeat(now=None) -> None:
            if not self._setup_done:
                return
            if self._last_heartbeat == 0:
                return  # no heartbeat received yet
            elapsed = time.monotonic() - self._last_heartbeat
            if elapsed > ESP_HEARTBEAT_TIMEOUT and self._esp_alive:
                self._esp_alive = False
                _LOGGER.warning(
                    "ESP heartbeat timeout (%.0fs) — bridge offline", elapsed
                )
                # An unreachable bridge cannot hold the shaver link either;
                # the next heartbeat reports the real state again.
                self._shaver_connected = False
                self._cancel_pending_reads()
                if self._disconnect_cb:
                    self._disconnect_cb()

        self._heartbeat_check_unsub = async_track_time_interval(
            self._hass, _check_heartbeat, timedelta(seconds=15)
        )

        self._setup_done = True

        # Wait for bridge to report alive and device connected
        await self._wait_for_bridge()

    async def _wait_for_bridge(self) -> None:
        """Wait until the ESP bridge reports alive and BLE device connected."""
        if self.is_connected:
            return
        self._ready_event.clear()
        _LOGGER.debug("%s: Waiting for ESP bridge ready event...", self._address)
        # Trigger immediate info event instead of waiting for next heartbeat
        try:
            await self._hass.services.async_call(
                "esphome", self._svc_name("ble_get_info"), {}, blocking=True,
            )
        except Exception:
            pass
        # Wait up to 10s for ESP to report alive
        for _ in range(10):
            await asyncio.sleep(1)
            if self._esp_alive:
                break
        if not self._esp_alive:
            raise TransportError("ESP bridge did not respond within 10s")
        if self.is_connected:
            _LOGGER.info(
                "ESP bridge ready (mac=%s, version=%s)",
                self._detected_mac,
                self._bridge_version,
            )
            return
        # ESP alive but device not connected — wait for "ready" event
        _LOGGER.debug(
            "%s: ESP bridge alive, waiting for BLE device to connect...",
            self._address,
        )
        try:
            await asyncio.wait_for(self._ready_event.wait(), timeout=10.0)
        except asyncio.TimeoutError:
            if self.is_connected:
                _LOGGER.info("ESP bridge ready after timeout (mac=%s)", self._detected_mac)
                return
            _LOGGER.debug("ESP bridge alive but BLE device not connected (yet)")
            return
        _LOGGER.info(
            "ESP bridge ready (mac=%s, version=%s)",
            self._detected_mac,
            self._bridge_version,
        )

    async def disconnect(self) -> None:
        if self._event_unsub:
            self._event_unsub()
            self._event_unsub = None
        if self._status_unsub:
            self._status_unsub()
            self._status_unsub = None
        if self._heartbeat_check_unsub:
            self._heartbeat_check_unsub()
            self._heartbeat_check_unsub = None
        self._setup_done = False
        self._shaver_connected = False
        self._esp_alive = False
        self._ready_event.clear()
        self._pending_reads.clear()
        self._notify_callbacks.clear()

    def _on_empty_payload(self, uuid: str, error: str) -> None:
        """Handle a data event without payload.

        A successful read of an empty value (0-byte payload, no error
        field) — e.g. a blank Device Information string. Resolve the
        waiters with None instead of dropping the event, which would leave
        them running into the read timeout and stall every poll on affected
        characteristics. Remembered so a GATT capture can tell "empty"
        apart from "unreadable" — but not for a late error event whose read
        already timed out (no waiter left, so it lands here).
        """
        if not error:
            self._empty_reads.add(uuid)
        self._resolve_pending_reads(uuid, None)

    def pop_empty_read(self, char_uuid: str) -> bool:
        """True (once) if the last read of the characteristic was 0 bytes."""
        if char_uuid in self._empty_reads:
            self._empty_reads.discard(char_uuid)
            return True
        return False

    def pop_read_error(self, char_uuid: str) -> str | None:
        """Return and clear the last read error for a characteristic, if any."""
        return self._last_read_errors.pop(char_uuid, None)

    async def read_char(
        self, char_uuid: str, timeout: float = ESP_READ_TIMEOUT
    ) -> bytes | None:
        if not self._setup_done:
            return None

        service_uuid = self._get_service_uuid(char_uuid)
        self._last_read_errors.pop(char_uuid, None)
        self._empty_reads.discard(char_uuid)

        future: asyncio.Future[bytes | None] = self._hass.loop.create_future()
        self._pending_reads.setdefault(char_uuid, []).append(future)

        try:
            await self._hass.services.async_call(
                "esphome",
                self._svc_name("ble_read_char"),
                {"service_uuid": service_uuid, "char_uuid": char_uuid},
                blocking=True,
            )
        except HomeAssistantError as err:
            self._discard_pending_read(char_uuid, future)
            _LOGGER.debug("ESP read_char failed for %s: %s", char_uuid, err)
            # Mark bridge as not alive so read_chars skips remaining reads
            self._esp_alive = False
            return None

        try:
            return await asyncio.wait_for(future, timeout=timeout)
        except asyncio.TimeoutError:
            self._discard_pending_read(char_uuid, future)
            _LOGGER.debug("Read timeout for %s (other reads continue)", char_uuid)
            return None

    async def read_chars(self, char_uuids: list[str]) -> dict[str, bytes | None]:
        if not self._setup_done:
            await self.connect()
        if not self.is_connected:
            return {u: None for u in char_uuids}

        if self._pipelined_reads:
            # Fire all reads at once — the bridge serialises GATT ops via its
            # pending-calls queue (drained one at a time on each completion),
            # so we get back-to-back BLE reads without HA-loop overhead
            # between them. read_char never raises (returns None on failure)
            # so a bare gather is safe.
            #
            # The timeout must cover the whole queue, not one read: with N
            # reads queued behind each other, the last one legitimately waits
            # N × read-time. Budget for one bridge-side ATT watchdog stall
            # (10 s) plus the slow connection interval right after an ESP
            # reboot (~0.5–0.9 s/read observed) — bridge error events
            # (read_timeout, queue_full, not_found) still resolve futures
            # early, so a failure-free ceiling costs nothing in wall-clock.
            batch_timeout = BATCH_READ_TIMEOUT_BASE + 1.0 * len(char_uuids)
            started = time.monotonic()
            offsets: dict[str, float] = {}

            async def _timed_read(u: str) -> bytes | None:
                value = await self.read_char(u, timeout=batch_timeout)
                offsets[u] = time.monotonic() - started
                return value

            results = await asyncio.gather(
                *(_timed_read(u) for u in char_uuids)
            )
            batch = dict(zip(char_uuids, results))
            self._log_batch_timing("pipelined", batch, started)
            # Completion timeline: uniform ~x-ms gaps mean the link paces the
            # queue (connection interval); a burst at the end means delivery
            # stalls elsewhere.
            if _LOGGER.isEnabledFor(logging.DEBUG):
                timeline = " ".join(
                    f"{u[:8].lstrip('0') or '0'}={t:.2f}"
                    for u, t in sorted(offsets.items(), key=lambda kv: kv[1])
                )
                _LOGGER.debug(
                    "Read batch timeline for %s [%s]: %s",
                    self._address,
                    self._esp_bridge_id or self._device_name,
                    timeline,
                )
            return batch

        # Serial fallback: older bridges have a single response slot that
        # silently drops all-but-the-last overlapping read.
        started = time.monotonic()
        sequential: dict[str, bytes | None] = {}
        for uuid in char_uuids:
            if not self.is_connected:
                sequential[uuid] = None
                continue
            sequential[uuid] = await self.read_char(uuid)
        self._log_batch_timing("sequential", sequential, started)
        return sequential

    def _log_batch_timing(
        self, mode: str, results: dict[str, bytes | None], started: float
    ) -> None:
        """One line per poll batch so pipelined vs. sequential is comparable."""
        elapsed = time.monotonic() - started
        ok = sum(1 for v in results.values() if v is not None)
        slot = self._esp_bridge_id or self._device_name
        _LOGGER.info(
            "Read batch (%s) for %s [%s]: %d/%d chars in %.2f s (bridge %s)",
            mode,
            self._address,
            slot,
            ok,
            len(results),
            elapsed,
            self._bridge_version or "unknown",
        )
        failed = [u for u, v in results.items() if v is None]
        if failed:
            _LOGGER.debug(
                "Read batch for %s [%s]: no data for %s",
                self._address,
                slot,
                ", ".join(failed),
            )

    async def write_char(self, char_uuid: str, data: bytes) -> None:
        if not self._setup_done:
            raise TransportError("Not connected")

        service_uuid = self._get_service_uuid(char_uuid)

        try:
            await self._hass.services.async_call(
                "esphome",
                self._svc_name("ble_write_char"),
                {
                    "service_uuid": service_uuid,
                    "char_uuid": char_uuid,
                    "data": data.hex(),
                },
                blocking=True,
            )
        except HomeAssistantError as err:
            raise TransportError(f"ESP write_char failed: {err}") from err

    async def subscribe(
        self, char_uuid: str, cb: Callable[[str, bytes], None]
    ) -> None:
        if not self._setup_done:
            raise TransportError("Not connected")

        service_uuid = self._get_service_uuid(char_uuid)
        self._notify_callbacks[char_uuid] = cb

        try:
            await self._hass.services.async_call(
                "esphome",
                self._svc_name("ble_subscribe"),
                {"service_uuid": service_uuid, "char_uuid": char_uuid},
                blocking=True,
            )
        except HomeAssistantError as err:
            self._notify_callbacks.pop(char_uuid, None)
            raise TransportError(f"ESP subscribe failed: {err}") from err

    async def unsubscribe(self, char_uuid: str) -> None:
        self._notify_callbacks.pop(char_uuid, None)
        if not self._setup_done or not self._shaver_connected:
            return

        service_uuid = self._get_service_uuid(char_uuid)
        try:
            await self._hass.services.async_call(
                "esphome",
                self._svc_name("ble_unsubscribe"),
                {"service_uuid": service_uuid, "char_uuid": char_uuid},
                blocking=True,
            )
        except Exception:
            pass

    async def unsubscribe_all(self) -> None:
        if not self._shaver_connected:
            # Device already gone — just clear local callbacks
            self._notify_callbacks.clear()
            return
        for char_uuid in list(self._notify_callbacks.keys()):
            await self.unsubscribe(char_uuid)

    async def list_services(self, timeout: float = 10.0) -> list[dict[str, Any]] | None:
        """Return the connected shaver's GATT table as seen by the bridge.

        Calls ``ble_list_services`` (bridge v1.15.0+) and collects one
        ``esphome.philips_shaver_ble_services`` event per service. Each
        service is ``{"uuid", "characteristics": [{"uuid", "properties",
        "handle"}]}`` with lowercase 128-bit UUIDs and bleak-style property
        names. Returns None when the bridge lacks the service, the shaver
        is not connected or the events do not arrive in time — callers
        must treat that as "unknown", not as "no services".
        """
        svc = self._svc_name("ble_list_services")
        if not self.is_connected or not self._hass.services.has_service("esphome", svc):
            return None

        loop = self._hass.loop
        done: asyncio.Future[None] = loop.create_future()
        collected: dict[int, dict[str, Any]] = {}
        expected: int | None = None

        @callback
        def _handler(event: Event) -> None:
            nonlocal expected
            data = event.data
            bridge_id = str(data.get("bridge_id", "")).lower()
            if bridge_id and self._esp_bridge_id and bridge_id != self._esp_bridge_id:
                return
            mac = str(data.get("mac", "")).upper()
            if mac and self._detected_mac and mac != self._detected_mac.upper():
                return
            if data.get("error"):
                # Bridge could not enumerate (discovery incomplete, …)
                if not done.done():
                    done.set_exception(TransportError(str(data["error"])))
                return
            try:
                count = int(data.get("service_count", "0"))
                index = int(data.get("service_index", "0"))
            except (TypeError, ValueError):
                return
            expected = count
            uuid = str(data.get("service_uuid") or "")
            if uuid:
                collected[index] = {
                    "uuid": _canonical_uuid(uuid),
                    "characteristics": _parse_service_chars(
                        str(data.get("service_chars") or "")
                    ),
                }
            if not done.done() and len(collected) >= expected:
                done.set_result(None)

        unsub = self._hass.bus.async_listen(ESP_SERVICES_EVENT_NAME, _handler)
        try:
            await self._hass.services.async_call("esphome", svc, {}, blocking=True)
            await asyncio.wait_for(done, timeout=timeout)
        except (HomeAssistantError, TimeoutError, TransportError) as err:
            _LOGGER.debug("ESP list_services failed: %s", err or "timeout")
            return None
        finally:
            unsub()
        services = [collected[i] for i in sorted(collected)]
        self._listed_char_services = {
            c["uuid"]: svc["uuid"] for svc in services for c in svc["characteristics"]
        }
        return services

    async def set_notify_throttle(self, ms: int) -> None:
        """Send throttle setting to ESP32 bridge."""
        if not self.is_connected:
            return
        try:
            await self._hass.services.async_call(
                "esphome",
                self._svc_name("ble_set_throttle"),
                {"throttle_ms": str(ms)},
                blocking=True,
            )
            _LOGGER.info("Notification throttle set to %d ms on ESP bridge", ms)
        except HomeAssistantError as err:
            _LOGGER.debug("Failed to set throttle on ESP bridge: %s", err)

    async def get_bridge_info(self) -> dict[str, str] | None:
        """Request diagnostic info from ESP bridge via ble_get_info service."""
        if not self._setup_done:
            return None

        self._pending_info = self._hass.loop.create_future()

        try:
            await self._hass.services.async_call(
                "esphome",
                self._svc_name("ble_get_info"),
                {},
                blocking=True,
            )
        except HomeAssistantError as err:
            _LOGGER.debug("ESP get_bridge_info failed: %s", err)
            self._pending_info = None
            return None

        try:
            return await asyncio.wait_for(self._pending_info, timeout=5.0)
        except asyncio.TimeoutError:
            _LOGGER.warning("ESP get_bridge_info timeout")
            self._pending_info = None
            return None

    def set_disconnect_callback(self, cb: Callable[[], None]) -> None:
        self._disconnect_cb = cb
