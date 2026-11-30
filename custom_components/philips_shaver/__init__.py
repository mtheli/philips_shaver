# custom_components/philips_shaver/__init__.py
from __future__ import annotations

import json
import logging
from typing import Any

import voluptuous as vol

from homeassistant.components.bluetooth import async_rediscover_address
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.helpers import area_registry as ar, config_validation as cv, device_registry as dr
from homeassistant.helpers.typing import ConfigType

from . import capture
from .const import (
    DOMAIN,
    CONF_ADDRESS,
    CONF_TRANSPORT_TYPE,
    TRANSPORT_ESP_BRIDGE,
    CONF_ESP_DEVICE_NAME,
    CONF_ESP_BRIDGE_ID,
    CONF_ESP_DEVICE_ID_LEGACY,
    CONF_RECHECK_CONTROL,
    CONF_SERVICES,
    SVC_CONTROL,
    CONF_AREA,
    CONF_PIPELINED_READS,
    CONF_BLUETOOTH_ADAPTER,
    DEFAULT_PIPELINED_READS,
    CHAR_SYSTEM_NOTIFICATIONS,
)
from .coordinator import PhilipsShaverCoordinator, async_remove_stored_data
from .utils import async_get_own_device, device_id_for_entry
from .frontend import (
    async_ensure_card_resource,
    async_register_card,
    async_remove_card_resource,
)
from .transport import (
    UNPAIR_OK,
    UNPAIR_UNAVAILABLE,
    BleakTransport,
    EspBridgeTransport,
    async_unpair_bridge_slot,
)

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

PLATFORMS = [Platform.SENSOR, Platform.LIGHT, Platform.SELECT, Platform.BINARY_SENSOR, Platform.BUTTON, Platform.SWITCH, Platform.UPDATE]

SERVICE_FETCH_HISTORY = "fetch_history"
SERVICE_READ_CHARACTERISTIC = "read_characteristic"
SERVICE_READ_CHARACTERISTIC_RAW = "read_characteristic_raw"
SERVICE_CAPTURE_GATT = "capture_gatt"
SERVICE_WRITE_CHARACTERISTIC = "write_characteristic"
SERVICE_ACKNOWLEDGE_NOTIFICATION = "acknowledge_notification"
SERVICE_SET_CARTRIDGE = "set_cartridge_remaining"

NOTIFICATION_BIT_MAP = {
    "notification_motor_blocked": 0x01,
    "notification_clean_reminder": 0x02,
    "notification_head_replacement": 0x04,
    "notification_battery_overheated": 0x08,
    "notification_unplug_required": 0x10,
}

UUID_TEMPLATE_PHILIPS = "8d56%s-3cb9-4387-a7e8-b79d826a7025"
UUID_TEMPLATE_BLE_STANDARD = "0000%s-0000-1000-8000-00805f9b34fb"


def _expand_char_uuid(raw_uuid: str) -> str:
    """Expand short form (0x0319 or 0319) to full UUID.

    Philips-specific chars live in 0x0100–0x07FF range.
    Standard BLE chars (0x2A00+) use the Bluetooth Base UUID.
    """
    short = raw_uuid.strip().lower().replace("0x", "")
    if len(short) == 4 and "-" not in raw_uuid:
        code = int(short, 16)
        if code >= 0x2000:
            return UUID_TEMPLATE_BLE_STANDARD % short
        return UUID_TEMPLATE_PHILIPS % short
    return raw_uuid.strip().lower()


def _get_coordinator(hass: HomeAssistant, entry_id: str | None):
    """Resolve coordinator from entry_id or use first available."""
    if entry_id and entry_id in hass.data[DOMAIN]:
        return hass.data[DOMAIN][entry_id]["coordinator"]
    first = next(iter(hass.data[DOMAIN].values()), None)
    return first["coordinator"] if first else None


def _async_get_esphome_device(
    dev_reg: dr.DeviceRegistry, esp_mac: str, esp_entry: ConfigEntry
) -> dr.DeviceEntry | None:
    """Return the ESPHome node's own device entry, never a composite.

    HA 2026.8 split every device that belonged to more than one config entry.
    An ESP running bluetooth_proxy is exactly that case — its device entry was
    shared by the esphome and bluetooth entries — so a lookup by MAC connection
    alone now matches both splits and is answered with a synthesized read-only
    composite whose id no longer refers to a registered device. Passing that id
    as via_device_id is deprecated: it resolves to an arbitrary split today and
    stops resolving in HA 2027.8. Scoping the lookup to the ESPHome entry makes
    it unambiguous — connections are unique within a config entry.

    async_get_device_by_connection is itself new in 2026.8, hence the fallback:
    on older cores the split doesn't exist and the plain lookup is correct.
    """
    if hasattr(dev_reg, "async_get_device_by_connection"):
        return dev_reg.async_get_device_by_connection(
            (dr.CONNECTION_NETWORK_MAC, esp_mac), esp_entry.entry_id
        )
    return dev_reg.async_get_device(
        connections={(dr.CONNECTION_NETWORK_MAC, esp_mac)}
    )


def _async_link_via_esp_device(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Link the shaver device to its ESP32 bridge in the device registry."""
    esp_device_name = entry.data[CONF_ESP_DEVICE_NAME]
    dev_reg = dr.async_get(hass)

    # Find the ESPHome config entry matching our bridge device name
    # ESPHome uses hyphens (atom-lite), we store underscores (atom_lite)
    esp_mac: str | None = None
    esp_entry: ConfigEntry | None = None
    normalized = esp_device_name.replace("_", "-")
    for esphome_entry in hass.config_entries.async_entries("esphome"):
        entry_name = esphome_entry.data.get("device_name", "")
        if entry_name == esp_device_name or entry_name == normalized:
            esp_mac = esphome_entry.unique_id
            esp_entry = esphome_entry
            break

    if not esp_mac or esp_entry is None:
        _LOGGER.debug("ESPHome config entry for '%s' not found", esp_device_name)
        return

    esp_device = _async_get_esphome_device(dev_reg, esp_mac, esp_entry)
    if not esp_device:
        _LOGGER.debug("ESPHome device for '%s' not in registry", esp_device_name)
        return

    # Find our shaver device and set via_device
    device_id = device_id_for_entry(entry)
    shaver_device = async_get_own_device(dev_reg, device_id, entry.entry_id)
    if shaver_device:
        dev_reg.async_update_device(shaver_device.id, via_device_id=esp_device.id)
        _LOGGER.info("Linked shaver device to ESP bridge '%s'", esp_device_name)

    # Also link the bridge sub-device to the ESPHome device
    bridge_device = async_get_own_device(
        dev_reg, f"{device_id}_bridge", entry.entry_id
    )
    if bridge_device:
        dev_reg.async_update_device(bridge_device.id, via_device_id=esp_device.id)


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Migrate config entry to current version."""
    if entry.version == 1 and entry.minor_version < 3:
        # v1.2 → v1.3: rename esp_device_id → esp_bridge_id
        new_data = {**entry.data}
        if CONF_ESP_DEVICE_ID_LEGACY in new_data:
            new_data[CONF_ESP_BRIDGE_ID] = new_data.pop(CONF_ESP_DEVICE_ID_LEGACY)
            hass.config_entries.async_update_entry(
                entry, data=new_data, minor_version=3,
            )
            _LOGGER.info(
                "Migrated config entry %s: esp_device_id → esp_bridge_id",
                entry.entry_id,
            )
        else:
            hass.config_entries.async_update_entry(entry, minor_version=3)
    if entry.version == 1 and entry.minor_version < 4:
        # v1.3 → v1.4: the ESP setup probed the Control service via Handle
        # Load Type (0x0322), which some models (S7885) lack, so their
        # entries were stored without it. Flag those for a one-time
        # re-check via Capabilities (0x0302) once the shaver connects.
        new_data = {**entry.data}
        services = {s.lower() for s in new_data.get(CONF_SERVICES, [])}
        if (
            new_data.get(CONF_TRANSPORT_TYPE) == TRANSPORT_ESP_BRIDGE
            and services
            and SVC_CONTROL.lower() not in services
        ):
            new_data[CONF_RECHECK_CONTROL] = True
        hass.config_entries.async_update_entry(
            entry, data=new_data, minor_version=4,
        )
    return True


def _async_link_sub_devices(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Hang the Connection sub-device under the shaver.

    DeviceInfo(via_device=…) is deprecated since HA 2026.8 and its replacement,
    via_device_id, needs the parent's registry id — which the entities cannot
    know when they are built. The devices exist once the platforms are set up,
    so the link is made here instead. Only an unset link is filled: the ESP
    bridge path moves the Connection device under the ESPHome node, and that
    must survive a restart.
    """
    device_id = device_id_for_entry(entry)
    dev_reg = dr.async_get(hass)
    main_device = async_get_own_device(dev_reg, device_id, entry.entry_id)
    if main_device is None:
        _LOGGER.debug(
            "Shaver device '%s' not in registry, Connection left unlinked",
            device_id,
        )
        return
    sub_device = async_get_own_device(
        dev_reg, f"{device_id}_bridge", entry.entry_id
    )
    if sub_device is not None and sub_device.via_device_id is None:
        dev_reg.async_update_device(sub_device.id, via_device_id=main_device.id)


def _async_apply_yaml_area(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Fill the device's area_id from the ESP YAML ``area:`` when unset.

    DeviceInfo.suggested_area only applies at device-creation time, so a YAML
    ``area:`` value won't move an already-created device on its own. We fill
    the gap here — but only when area_id is currently None, to avoid
    overwriting a user's manual assignment. The Connection sub-device inherits
    the same area so the whole device group stays grouped in the HA UI.
    """
    area_name = entry.data.get(CONF_AREA)
    if not area_name:
        return

    device_id = entry.data.get(CONF_ADDRESS) or entry.data.get(CONF_ESP_DEVICE_NAME)
    if not device_id:
        return

    dev_reg = dr.async_get(hass)
    device = async_get_own_device(dev_reg, device_id, entry.entry_id)
    if device is None:
        return

    area = ar.async_get(hass).async_get_or_create(area_name)

    if device.area_id is None:
        dev_reg.async_update_device(device.id, area_id=area.id)
        _LOGGER.info("Applied YAML area '%s' to Philips Shaver device", area_name)

    # Sub-devices belong to the same config_entry; the ESP host device lives
    # in its own esphome entry and won't appear here. The Connection sub-device
    # has its ``via_device_id`` rewired to the ESP host (see
    # ``_async_link_via_esp_device``), so we deliberately don't filter on it.
    for sub_device in dr.async_entries_for_config_entry(dev_reg, entry.entry_id):
        if sub_device.id == device.id:
            continue
        if sub_device.area_id is not None:
            continue
        dev_reg.async_update_device(sub_device.id, area_id=area.id)
        _LOGGER.info(
            "Applied YAML area '%s' to sub-device '%s'", area_name, sub_device.name
        )


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up the Philips Shaver component (one-time, entry-independent)."""
    # Serve the bundled Lovelace card on every dashboard.
    await async_register_card(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Philips Shaver from a config entry."""
    # Removing the last entry deletes the card's Lovelace resource — a later
    # re-add must restore it without a restart (idempotent otherwise).
    await async_ensure_card_resource(hass)

    # Create transport based on config
    transport_type = entry.data.get(CONF_TRANSPORT_TYPE)
    if transport_type == TRANSPORT_ESP_BRIDGE:
        esp_device_name = entry.data[CONF_ESP_DEVICE_NAME]
        esp_bridge_id = entry.data.get(CONF_ESP_BRIDGE_ID, "")
        address = entry.data.get(CONF_ADDRESS, "")
        transport = EspBridgeTransport(
            hass,
            address,
            esp_device_name,
            esp_bridge_id,
            pipelined_reads_enabled=entry.options.get(
                CONF_PIPELINED_READS, DEFAULT_PIPELINED_READS
            ),
        )
    else:
        address = entry.data["address"]
        transport = BleakTransport(
            hass,
            address,
            bluetooth_adapter=lambda: entry.options.get(CONF_BLUETOOTH_ADAPTER),
        )

    coordinator = PhilipsShaverCoordinator(hass, entry, transport)

    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = {"coordinator": coordinator}

    # Non-blocking: shaver sleeps most of the time, don't block HA startup.
    # Entities come up with the persisted last-known values (or "Unknown" on
    # a fresh install) until the device next wakes up.
    await coordinator.async_load_stored_data()
    coordinator.async_set_updated_data(coordinator.data or {})

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    _async_link_sub_devices(hass, entry)

    # Link shaver device to ESP bridge device via device registry
    if transport_type == TRANSPORT_ESP_BRIDGE:
        _async_link_via_esp_device(hass, entry)

    # Apply YAML-pushed area (per-slot `area:`) when the device has none yet
    _async_apply_yaml_area(hass, entry)

    # Start event-driven live monitoring after platforms are registered
    await coordinator.async_start()

    # Register services (only once)
    if not hass.services.has_service(DOMAIN, SERVICE_FETCH_HISTORY):
        async def handle_fetch_history(call: ServiceCall) -> ServiceResponse:
            """Handle the fetch_history service call."""
            # Find the coordinator for the requested device (or use first one)
            entry_id = call.data.get("entry_id")
            if entry_id and entry_id in hass.data[DOMAIN]:
                coord = hass.data[DOMAIN][entry_id]["coordinator"]
            else:
                # Use first available coordinator
                first = next(iter(hass.data[DOMAIN].values()), None)
                if not first:
                    _LOGGER.error("No Philips Shaver devices configured")
                    return {"sessions": []}
                coord = first["coordinator"]

            sessions = await coord.async_fetch_history()
            return {"sessions": sessions}

        hass.services.async_register(
            DOMAIN,
            SERVICE_FETCH_HISTORY,
            handle_fetch_history,
            schema=vol.Schema({
                vol.Optional("entry_id"): str,
            }),
            supports_response=SupportsResponse.ONLY,
        )

    # Register read_characteristic debug services (only once)
    _char_schema = vol.Schema({
        vol.Required("characteristic_uuid"): vol.Any(str, [str]),
        vol.Optional("entry_id"): str,
    })

    async def _read_uuids(coord, raw_input) -> tuple[str, dict[str, dict]]:
        """Read one or more characteristics. Returns (global_status, {uuid: {value, bytes, _raw}})."""
        if isinstance(raw_input, list):
            uuids = [_expand_char_uuid(u) for u in raw_input]
        else:
            uuids = [_expand_char_uuid(u) for u in raw_input.split(",")]

        if not coord.transport.is_connected:
            return "not_connected", {u: {"value": None, "bytes": 0} for u in uuids}

        results = {}
        for char_uuid in uuids:
            try:
                raw = await coord.transport.read_char(char_uuid)
            except Exception as e:
                _LOGGER.error("Failed to read characteristic %s: %s", char_uuid, e)
                results[char_uuid] = {"value": None, "bytes": 0, "error": str(e)}
                continue
            if raw is None:
                entry: dict[str, Any] = {"value": None, "bytes": 0}
                error = getattr(coord.transport, "pop_read_error", lambda u: None)(char_uuid)
                if error:
                    entry["error"] = error
                results[char_uuid] = entry
            else:
                results[char_uuid] = {"value": raw.hex(), "bytes": len(raw), "_raw": raw}
        has_errors = any("error" in r for r in results.values())
        has_data = any(r.get("value") is not None for r in results.values())
        if has_errors:
            status = "partial" if has_data else "error"
        else:
            status = "ok"
        return status, results

    if not hass.services.has_service(DOMAIN, SERVICE_READ_CHARACTERISTIC_RAW):
        async def handle_read_characteristic_raw(call: ServiceCall) -> ServiceResponse:
            """Read GATT characteristics by UUID and return raw hex values."""
            coord = _get_coordinator(hass, call.data.get("entry_id"))
            if not coord:
                return {"status": "no_device", "results": {}}

            status, results = await _read_uuids(coord, call.data["characteristic_uuid"])

            clean = {uuid: {k: v for k, v in r.items() if k != "_raw"} for uuid, r in results.items()}
            return {"status": status, "results": clean}

        hass.services.async_register(
            DOMAIN, SERVICE_READ_CHARACTERISTIC_RAW, handle_read_characteristic_raw,
            schema=_char_schema, supports_response=SupportsResponse.ONLY,
        )

    if not hass.services.has_service(DOMAIN, SERVICE_CAPTURE_GATT):
        async def handle_capture_gatt(call: ServiceCall) -> ServiceResponse:
            """Capture the GATT table plus all readable values as a fixture."""
            coord = _get_coordinator(hass, call.data.get("entry_id"))
            if not coord:
                return {"status": "no_device"}
            transport = coord.transport
            list_services = getattr(transport, "list_services", None)
            if list_services is None:
                return {"status": "not_supported", "reason": "esp_bridge_only"}
            if not transport.is_connected:
                return {"status": "not_connected"}
            services = await list_services()
            if not services:
                return {
                    "status": "not_supported",
                    "reason": getattr(transport, "last_list_error", None)
                    or "bridge_too_old_or_no_answer",
                }
            readable = capture.readable_chars(services)
            values = await capture.async_read_values(transport, readable)
            missing = sum(1 for u in readable if values.get(u) is None)
            if missing == len(readable):
                # Nothing read at all (shaver gone mid-capture): no file
                return {"status": "not_connected" if not transport.is_connected else "no_data"}
            model = (coord.data or {}).get("model_number")
            snapshot = capture.build_snapshot(
                services,
                values,
                mac=getattr(transport, "detected_mac", None) or coord.address,
                source=coord.adapter_type,
            )
            filename = "philips_shaver_capture_{}.json".format(
                "".join(c for c in (model or "unknown") if c.isalnum()) or "unknown"
            )
            path = hass.config.path(filename)

            def _write() -> None:
                with open(path, "w", encoding="utf-8") as fh:
                    json.dump(snapshot, fh, indent=2, ensure_ascii=False)
                    fh.write("\n")

            response: dict[str, Any] = {
                "status": "ok" if not missing else "partial",
                "unreadable": missing,
                "file": path,
                "capture": snapshot,
            }
            try:
                await hass.async_add_executor_job(_write)
            except OSError as err:
                _LOGGER.warning("Could not write GATT capture to %s: %s", path, err)
                response["file"] = None
                response["write_error"] = str(err)
            else:
                _LOGGER.info("GATT capture written to %s", path)
            return response

        hass.services.async_register(
            DOMAIN, SERVICE_CAPTURE_GATT, handle_capture_gatt,
            schema=vol.Schema({vol.Optional("entry_id"): str}),
            supports_response=SupportsResponse.ONLY,
        )

    if not hass.services.has_service(DOMAIN, SERVICE_READ_CHARACTERISTIC):
        async def handle_read_characteristic(call: ServiceCall) -> ServiceResponse:
            """Read GATT characteristics and return parsed values (same as internal data dict)."""
            coord = _get_coordinator(hass, call.data.get("entry_id"))
            if not coord:
                return {"status": "no_device", "results": {}, "parsed": {}}

            status, results = await _read_uuids(coord, call.data["characteristic_uuid"])

            # Parse requested characteristics in isolation (empty base)
            to_parse = {uuid: r["_raw"] for uuid, r in results.items() if "_raw" in r}
            parsed = {}
            if to_parse:
                saved_data = coord.data
                try:
                    coord.data = {}
                    parsed_data = coord._process_results(to_parse)
                finally:
                    coord.data = saved_data
                for key, val in parsed_data.items():
                    if key == "last_seen" or key.endswith("_raw"):
                        continue
                    parsed[key] = val

            clean = {uuid: {k: v for k, v in r.items() if k != "_raw"} for uuid, r in results.items()}
            return {"status": status, "results": clean, "parsed": parsed}

        hass.services.async_register(
            DOMAIN, SERVICE_READ_CHARACTERISTIC, handle_read_characteristic,
            schema=_char_schema, supports_response=SupportsResponse.ONLY,
        )

    if not hass.services.has_service(DOMAIN, SERVICE_WRITE_CHARACTERISTIC):
        async def handle_write_characteristic(call: ServiceCall) -> ServiceResponse:
            """Write a hex value to a BLE GATT characteristic."""
            coord = _get_coordinator(hass, call.data.get("entry_id"))
            if not coord:
                return {"status": "no_device"}

            raw_uuid = call.data["characteristic_uuid"]
            char_uuid = _expand_char_uuid(raw_uuid)
            hex_value = call.data["value"].replace(" ", "")

            if not coord.transport.is_connected:
                return {"status": "not_connected", "characteristic": char_uuid}

            try:
                payload = bytes.fromhex(hex_value)
            except ValueError:
                return {"status": "error", "error": f"Invalid hex value: {hex_value}"}

            try:
                await coord.transport.write_char(char_uuid, payload)
            except Exception as e:
                _LOGGER.error("Failed to write characteristic %s: %s", char_uuid, e)
                return {"status": "error", "characteristic": char_uuid, "error": str(e)}

            return {
                "status": "ok",
                "characteristic": char_uuid,
                "written": hex_value,
                "bytes": len(payload),
            }

        hass.services.async_register(
            DOMAIN, SERVICE_WRITE_CHARACTERISTIC, handle_write_characteristic,
            schema=vol.Schema({
                vol.Required("characteristic_uuid"): str,
                vol.Required("value"): str,
                vol.Optional("entry_id"): str,
            }),
            supports_response=SupportsResponse.ONLY,
        )

    if not hass.services.has_service(DOMAIN, SERVICE_ACKNOWLEDGE_NOTIFICATION):
        async def handle_acknowledge_notification(call: ServiceCall) -> None:
            """Clear a specific notification bit via read-modify-write on 0x0110."""
            coord = _get_coordinator(hass, call.data.get("entry_id"))
            if not coord:
                _LOGGER.warning("acknowledge_notification: no coordinator found")
                return

            notification = call.data["notification"]
            bit_mask = NOTIFICATION_BIT_MAP.get(notification)
            if bit_mask is None:
                _LOGGER.error("Unknown notification key: %s", notification)
                return

            if not coord.transport.is_connected:
                _LOGGER.warning("Shaver not connected – cannot acknowledge notification")
                return

            try:
                raw = await coord.transport.read_char(CHAR_SYSTEM_NOTIFICATIONS)
                if raw is None:
                    _LOGGER.warning("Could not read system notifications")
                    return
                current = int.from_bytes(raw, "little")
                updated = current & ~bit_mask
                await coord.transport.write_char(
                    CHAR_SYSTEM_NOTIFICATIONS, updated.to_bytes(4, "little")
                )
                _LOGGER.info(
                    "Notification %s cleared (0x%08X → 0x%08X)",
                    notification, current, updated,
                )
            except Exception as e:
                _LOGGER.error("Failed to acknowledge notification %s: %s", notification, e)
                return

            # Re-read to confirm and update state
            try:
                raw = await coord.transport.read_char(CHAR_SYSTEM_NOTIFICATIONS)
                if raw is not None:
                    updated = int.from_bytes(raw, "little")
            except Exception:
                pass

            new_data = coord.data.copy()
            new_data["system_notifications"] = updated
            coord.async_set_updated_data(new_data)

        hass.services.async_register(
            DOMAIN, SERVICE_ACKNOWLEDGE_NOTIFICATION, handle_acknowledge_notification,
            schema=vol.Schema({
                vol.Required("notification"): vol.In(list(NOTIFICATION_BIT_MAP.keys())),
                vol.Optional("entry_id"): str,
            }),
        )

    if not hass.services.has_service(DOMAIN, SERVICE_SET_CARTRIDGE):
        async def handle_set_cartridge(call: ServiceCall) -> None:
            """Set the cleaning cartridge remaining value."""
            value = call.data["value"]
            entry_id = call.data.get("entry_id")
            sensor = None
            if entry_id:
                data = hass.data[DOMAIN].get(entry_id)
                if data:
                    sensor = data.get("remaining_cycles_sensor")
            else:
                for eid, data in hass.data[DOMAIN].items():
                    s = data.get("remaining_cycles_sensor") if isinstance(data, dict) else None
                    if s is not None:
                        sensor = s
                        break
            if sensor is None:
                _LOGGER.warning("set_cartridge_remaining: no remaining cycles sensor found")
                return
            sensor.set_cartridge_value(value)
            _LOGGER.info("Cleaning cartridge remaining set to %.1f", value)

        hass.services.async_register(
            DOMAIN, SERVICE_SET_CARTRIDGE, handle_set_cartridge,
            schema=vol.Schema({
                vol.Required("value"): vol.All(
                    vol.Coerce(float), vol.Range(min=0, max=30),
                ),
                vol.Optional("entry_id"): str,
            }),
        )

    device_id = entry.data.get("address") or entry.data.get(CONF_ESP_DEVICE_NAME)
    _LOGGER.info("Philips Shaver integration loaded – device: %s", device_id)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    _LOGGER.info("Unloading philips shaver integration started")

    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if not unload_ok:
        return False

    coordinator = hass.data[DOMAIN].pop(entry.entry_id)["coordinator"]
    await coordinator.async_shutdown()

    # Remove services if no more entries
    if not hass.data[DOMAIN]:
        hass.services.async_remove(DOMAIN, SERVICE_FETCH_HISTORY)
        hass.services.async_remove(DOMAIN, SERVICE_READ_CHARACTERISTIC)
        hass.services.async_remove(DOMAIN, SERVICE_READ_CHARACTERISTIC_RAW)
        hass.services.async_remove(DOMAIN, SERVICE_CAPTURE_GATT)
        hass.services.async_remove(DOMAIN, SERVICE_WRITE_CHARACTERISTIC)
        hass.services.async_remove(DOMAIN, SERVICE_ACKNOWLEDGE_NOTIFICATION)
        hass.services.async_remove(DOMAIN, SERVICE_SET_CARTRIDGE)

    _LOGGER.info("Unloading philips shaver integration finished")
    return True


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Best-effort cleanup on entry removal: drop the transport's BLE bond.

    Fires only when the user explicitly removes the integration entry.
    ESP transport: clears the bridge's NVS bond (Mode B; Mode A re-bonds
    automatically, coord-side `unpair()` is a designed no-op there).
    Direct BLE: releases the host-side BlueZ bond so a later re-add
    starts clean — the D-Bus pre-check then routes straight to the
    pairing step instead of burning ~85 s of connect attempts against a
    bond the shaver may no longer honour (Sonicare parity).
    Afterwards the shaver is offered for Bluetooth discovery again.
    """
    await async_remove_stored_data(hass, entry.entry_id)

    # Last entry gone: drop the card's Lovelace resource entry, otherwise it
    # would 404 once the integration no longer serves the static path.
    remaining = [
        other
        for other in hass.config_entries.async_entries(DOMAIN)
        if other.entry_id != entry.entry_id
    ]
    if not remaining:
        await async_remove_card_resource(hass)

    try:
        await _async_release_bond(hass, entry)
    finally:
        # HA only re-offers a removed entry's device when the entry carries a
        # Bluetooth discovery key, which a shaver added by hand and removed in
        # the same run never gets. Runs after the bond cleanup, once the
        # entry is already gone, so the next advertisement opens a fresh
        # discovery instead of aborting as already configured.
        if entry.unique_id:
            async_rediscover_address(hass, entry.unique_id)


async def _async_release_bond(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Drop the transport's BLE bond for a removed entry (best effort)."""
    if entry.data.get(CONF_TRANSPORT_TYPE) != TRANSPORT_ESP_BRIDGE:
        # Direct BLE — release the host-side BlueZ bond.
        address = entry.data.get(CONF_ADDRESS)
        if not address:
            return
        from .dbus_pairing import async_remove_device, is_dbus_available

        if not is_dbus_available():
            _LOGGER.debug(
                "D-Bus unavailable — skipping host-side unpair for %s", address
            )
            return
        try:
            # No adapter given: drop the bond on every local adapter — after
            # a change of the Bluetooth adapter option there can be several.
            await async_remove_device(address)
        except Exception as err:  # noqa: BLE001 — removal must not fail
            _LOGGER.warning(
                "Host-side unpair failed during entry removal for %s: %s",
                address, err,
            )
        return

    esp_device_name = entry.data.get(CONF_ESP_DEVICE_NAME)
    if not esp_device_name:
        return
    bridge_id = entry.data.get(CONF_ESP_BRIDGE_ID, "")
    # Best-effort: clear the bridge-side bond, waiting for the `unpaired`
    # confirmation. Entry removal must not fail regardless of the outcome
    # (HA deletes the entry either way); an offline bridge leaves its bond
    # in place until the slot is unpaired or re-paired later.
    outcome = await async_unpair_bridge_slot(hass, esp_device_name, bridge_id)
    if outcome == UNPAIR_OK:
        _LOGGER.info(
            "Removed bond on ESP bridge %s for %s",
            esp_device_name,
            entry.unique_id or entry.data.get(CONF_ADDRESS, "<unknown>"),
        )
    elif outcome == UNPAIR_UNAVAILABLE:
        # Bridge offline, or firmware < 1.8.0 without ble_unpair — expected
        # and harmless (Mode A re-bonds automatically anyway).
        _LOGGER.info(
            "ESP bridge %s offline at remove time — skipping ble_unpair "
            "(bond on bridge stays)", esp_device_name,
        )
    else:
        # UNPAIR_UNCONFIRMED covers Mode A bridges (ble_unpair is a
        # designed no-op there, never confirmed) — keep it quiet.
        _LOGGER.debug(
            "ble_unpair on %s during entry removal: %s",
            esp_device_name, outcome,
        )
