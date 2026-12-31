import logging
import zlib
from pathlib import Path

import esphome.codegen as cg
import esphome.config_validation as cv
import esphome.final_validate as fv
from esphome.components import binary_sensor, ble_client, esp32_ble_tracker
from esphome.const import CONF_ID, CONF_MAC_ADDRESS, KEY_CORE, KEY_FRAMEWORK_VERSION
from esphome.core import CORE

DEPENDENCIES = ["esp32_ble_tracker", "api"]
AUTO_LOAD = ["binary_sensor", "esp32_ble_client"]
MULTI_CONF = True

CONF_AUTO_CONNECT = "auto_connect"
CONF_BLE_CLIENT_ID = "ble_client_id"
CONF_BRIDGE_GENERATED_ID = "bridge_generated_id"
CONF_BRIDGE_ID = "bridge_id"
CONF_COORD_GENERATED_ID = "coord_generated_id"
CONF_CONNECTED_SENSOR = "connected"
CONF_DEVICE_ID_LEGACY = "device_id"
CONF_NOTIFY_THROTTLE = "notify_throttle_ms"
CONF_FRIENDLY_NAME = "friendly_name"
CONF_AREA = "area"

philips_shaver_ns = cg.esphome_ns.namespace("philips_shaver")
PhilipsShaver = philips_shaver_ns.class_(
    "PhilipsShaver",
    ble_client.BLEClientNode,
    cg.Component,
)
PhilipsShaverStandalone = philips_shaver_ns.class_(
    "PhilipsShaverStandalone",
    cg.Component,
)
ShaverBridge = philips_shaver_ns.class_(
    "ShaverBridge",
    cg.Component,
)
ShaverCoordinator = philips_shaver_ns.class_("ShaverCoordinator")

# Shared optional fields. The per-mode schemas below extend this; the
# primary `cv.GenerateID()` (no key) is added per mode so cv.Any can
# distinguish them.
_BASE_SCHEMA = cv.Schema(
    {
        cv.GenerateID(CONF_BRIDGE_GENERATED_ID): cv.declare_id(ShaverBridge),
        cv.GenerateID(CONF_COORD_GENERATED_ID): cv.declare_id(
            ShaverCoordinator
        ),
        cv.Optional(CONF_BRIDGE_ID, default=""): cv.string,
        cv.Optional(CONF_FRIENDLY_NAME, default=""): cv.string,
        cv.Optional(CONF_AREA, default=""): cv.string,
        cv.Optional(CONF_DEVICE_ID_LEGACY): cv.string,  # deprecated
        cv.Optional(CONF_NOTIFY_THROTTLE, default=500): cv.positive_int,
        cv.Optional(CONF_CONNECTED_SENSOR): binary_sensor.binary_sensor_schema(
            device_class="connectivity",
        ),
    }
).extend(cv.COMPONENT_SCHEMA)

# Mode A — external ble_client (backward compatible). Worker is PhilipsShaver.
# `ble_client_id` is Required so cv.Any can route a config without it to
# _INTERNAL_SCHEMA cleanly.
_EXTERNAL_SCHEMA = _BASE_SCHEMA.extend(
    {
        cv.GenerateID(): cv.declare_id(PhilipsShaver),
        cv.Required(CONF_BLE_CLIENT_ID): cv.use_id(ble_client.BLEClient),
    }
)

# Mode B — standalone client. Worker IS the BLE client (BLEClientBase
# subclass). Optional mac_address pins identity in YAML; without it, NVS
# auto-discovery via ble_pair_mode kicks in.
_INTERNAL_SCHEMA = _BASE_SCHEMA.extend(
    esp32_ble_tracker.ESP_BLE_DEVICE_SCHEMA
).extend(
    {
        cv.GenerateID(): cv.declare_id(PhilipsShaverStandalone),
        cv.Optional(CONF_MAC_ADDRESS): cv.mac_address,
        cv.Optional(CONF_AUTO_CONNECT): cv.boolean,
    }
)


def _internal_set_defaults(config):
    # Without mac_address, the bridge would auto-pair with the first
    # shaver in range — risky in mixed Direct-BLE / multi-bridge setups.
    # auto_connect defaults to false unless the user explicitly targets
    # one device via mac_address (or opts in by setting auto_connect: true).
    if CONF_AUTO_CONNECT not in config:
        config[CONF_AUTO_CONNECT] = CONF_MAC_ADDRESS in config
    return config


_INTERNAL_VALIDATOR = cv.All(_INTERNAL_SCHEMA, _internal_set_defaults)


def _validate_config(config):
    # Route to the appropriate schema based on the user's keys before any
    # schema runs. Previously this used cv.Any(_EXTERNAL_SCHEMA, _INTERNAL_VALIDATOR),
    # but nested schemas with deferred-ID generation (e.g. binary_sensor_schema
    # inside `connected:`) pollute cv.Any's backtracking — when Mode A's
    # validation attempt fires the deferred declare_id, Mode B can no longer
    # be entered cleanly and cv.Any reports Mode A's error verbatim
    # ("'ble_client_id' is a required option"), even when the user supplied
    # a valid Mode B config with `mac_address`.
    #
    # Explicit routing avoids backtracking entirely: presence of `ble_client_id`
    # selects Mode A, absence selects Mode B. Each schema then runs exactly
    # once against a fresh config dict.
    if CONF_BLE_CLIENT_ID in config:
        return _EXTERNAL_SCHEMA(config)
    return _INTERNAL_VALIDATOR(config)


CONFIG_SCHEMA = _validate_config

_LOGGER = logging.getLogger(__name__)

# ESP-IDF releases whose Bluetooth stack forgets a bond after the first
# reconnect (espressif/esp-idf#19286): 5.5.6 (default of ESPHome 2026.10/11)
# and 6.1.1 (default of ESPHome 2026.12). ESP-IDF 5.5.7 and the 6.1 branch
# after 6.1.1 carry the fix. Building is still allowed — a bridge without
# paired devices works — but the warning names the fix. The integration raises
# a matching repair issue once such a bridge reports in.
_IDF_BOND_LOSS = (cv.Version(5, 5, 6), cv.Version(6, 1, 1))
_IDF_BOND_LOSS_URL = (
    "https://github.com/mtheli/philips_shaver/blob/main/esphome/KNOWN_ISSUES.md"
    "#esp-bridge-loses-pairings-with-esp-idf-556"
)
_warned_idf_bond_loss = False


def _esphome_wraps_bond_keys(idf_version):
    """True if ESPHome links its own workaround for the bond loss (esphome#22559).

    ESPHome 2026.11+ wraps the affected Bluedroid functions, but only with the
    native ESP-IDF toolchain and not on Windows. Mirrors the condition in
    esp32_ble that sets USE_ESP32_BLE_BLUEDROID_BOND_KEYS; older ESPHome has
    no _drops_bond_keys and no toolchain switch.
    """
    try:
        from esphome.components.esp32_ble import _drops_bond_keys
        from esphome.helpers import IS_WINDOWS
    except ImportError:
        return False
    return (
        bool(getattr(CORE, "using_toolchain_esp_idf", False))
        and not IS_WINDOWS
        and _drops_bond_keys(idf_version)
    )


def _warn_idf_bond_loss():
    global _warned_idf_bond_loss
    if _warned_idf_bond_loss:
        return
    if not CORE.is_esp32 or CORE.target_framework != "esp-idf":
        return
    idf_version = CORE.data[KEY_CORE][KEY_FRAMEWORK_VERSION]
    if idf_version not in _IDF_BOND_LOSS:
        return
    if _esphome_wraps_bond_keys(idf_version):
        return
    _warned_idf_bond_loss = True
    _LOGGER.warning(
        "\n"
        "**************************************************************\n"
        "philips_shaver: ESP-IDF %s LOSES PAIRINGS AFTER THE FIRST RECONNECT\n"
        "**************************************************************\n"
        "This build uses ESP-IDF %s. Its Bluetooth stack forgets a paired\n"
        "device after the first disconnect, until the ESP restarts.\n"
        "ESPHome 2026.11 and newer work around it when building with the\n"
        "native ESP-IDF toolchain (the default) on Linux or macOS. This\n"
        "build does not (PlatformIO toolchain or Windows), so pin the\n"
        "ESP-IDF version instead (PlatformIO: 5.5.5, it rejects 5.5.7):\n"
        "\n"
        "esp32:\n"
        "  framework:\n"
        "    type: esp-idf\n"
        "    version: 5.5.7\n"
        "\n"
        "Details: %s",
        idf_version,
        idf_version,
        _IDF_BOND_LOSS_URL,
    )


# From ESP-IDF 5.5.6 and 6.1.1 on, Bluedroid lets the build decide whether a
# failed encryption deletes the stored bond (default: yes). One failure can be a
# weak link, and a shaver that still has its half refuses to pair anew, so the
# bridge turns that off and decides itself. Older releases always delete it.
_KEEP_BOND_OPTION = "CONFIG_BT_BLE_SMP_REMOVE_BOND_ON_PAIR_FAIL_AS_CENTRAL"


def _has_keep_bond_option(idf_version):
    return (
        cv.Version(5, 5, 6) <= idf_version < cv.Version(6, 0, 0)
        or idf_version >= cv.Version(6, 1, 1)
    )


def _keep_bond_on_failure():
    """Keep bonds after a failed encryption; a value set in the YAML wins."""
    if not CORE.is_esp32 or CORE.target_framework != "esp-idf":
        return
    if not _has_keep_bond_option(CORE.data[KEY_CORE][KEY_FRAMEWORK_VERSION]):
        return
    from esphome.components.esp32 import add_idf_sdkconfig_option

    framework = (CORE.config.get("esp32") or {}).get("framework") or {}
    if _KEEP_BOND_OPTION in (framework.get("sdkconfig_options") or {}):
        return
    add_idf_sdkconfig_option(_KEEP_BOND_OPTION, False)


def _final_validate(config):
    """Check the required api flags, and bridge_id when multiple instances exist."""
    # ShaverBridge registers its HA services via CustomAPIDevice
    # (register_service) and pushes events via fire_homeassistant_event. Since
    # ESPHome 2025.7.0 both code paths are compiled in only when the matching
    # api flags are set — otherwise the build fails inside the api headers with
    # no reference to this component, leaving the user to guess. The bridge is
    # instantiated in every mode, so the flags are unconditionally required.
    api = fv.full_config.get().get("api") or {}
    missing = [
        flag
        for flag in ("custom_services", "homeassistant_services")
        if not api.get(flag, False)
    ]
    if missing:
        raise cv.Invalid(
            f"philips_shaver requires "
            f"{' and '.join(f'`{f}: true`' for f in missing)} under `api:` "
            f"(required since ESPHome 2025.7.0). Without "
            f"{'them' if len(missing) > 1 else 'it'} the bridge cannot register "
            f"its services and the build fails in the api headers. Add:\n\n"
            f"api:\n  custom_services: true\n  homeassistant_services: true"
        )

    if isinstance(config, list) and len(config) > 1:
        for i, entry in enumerate(config):
            bid = entry.get(CONF_BRIDGE_ID) or entry.get(CONF_DEVICE_ID_LEGACY, "")
            if not bid:
                raise cv.Invalid(
                    f"'bridge_id' is required when using multiple philips_shaver "
                    f"instances (missing in entry {i + 1})"
                )
        ids = [
            entry.get(CONF_BRIDGE_ID) or entry.get(CONF_DEVICE_ID_LEGACY, "")
            for entry in config
        ]
        if len(ids) != len(set(ids)):
            raise cv.Invalid(
                f"Each philips_shaver instance must have a unique 'bridge_id', "
                f"found duplicates: {ids}"
            )

    _warn_idf_bond_loss()
    return config


FINAL_VALIDATE_SCHEMA = _final_validate


async def to_code(config):
    # Single source of truth for the bridge firmware version: the VERSION file
    # next to this component, baked into the binary as a compile define so the
    # ESP reports it at runtime and the HA integration's update entity can read
    # the same file from GitHub. Bare string — add_define quotes it itself via
    # safe_exp()/StringLiteral; adding our own quotes would double-quote it.
    version = (Path(__file__).parent / "VERSION").read_text(encoding="utf-8").strip()
    cg.add_define("PHILIPS_SHAVER_BRIDGE_VERSION", version)

    _keep_bond_on_failure()

    # Accept both bridge_id (new) and device_id (deprecated)
    bridge_id = config.get(CONF_BRIDGE_ID) or config.get(CONF_DEVICE_ID_LEGACY, "")

    # Per-instance log tag — every ESP_LOG call routes through it so
    # multi-bridge log streams are unambiguous.
    log_tag = f"philips_shaver.{bridge_id}" if bridge_id else "philips_shaver"

    # Coordinator (plain C++ object — owns BLE/GATT logic)
    coord_var = cg.new_Pvariable(config[CONF_COORD_GENERATED_ID])
    cg.add(coord_var.set_notify_throttle(config[CONF_NOTIFY_THROTTLE]))
    cg.add(coord_var.set_log_tag(log_tag))

    # Bridge — HA service registration, event firing, sensors
    bridge_var = cg.new_Pvariable(config[CONF_BRIDGE_GENERATED_ID])
    await cg.register_component(bridge_var, config)
    cg.add(bridge_var.set_bridge_id(bridge_id))
    cg.add(bridge_var.set_friendly_name(config[CONF_FRIENDLY_NAME]))
    cg.add(bridge_var.set_area(config[CONF_AREA]))
    cg.add(bridge_var.set_log_tag(log_tag))
    cg.add(bridge_var.set_coordinator(coord_var))
    cg.add(coord_var.set_bridge(bridge_var))

    if CONF_CONNECTED_SENSOR in config:
        sens = await binary_sensor.new_binary_sensor(config[CONF_CONNECTED_SENSOR])
        cg.add(bridge_var.set_connected_sensor(sens))

    if CONF_BLE_CLIENT_ID in config:
        # Mode A — PhilipsShaver as BLEClientNode of an external ble_client.
        # ESPHome 2026.4.5+ does not auto-define USE_BLE_CLIENT, so we set
        # it ourselves: philips_shaver.h's `#ifdef USE_BLE_CLIENT` block
        # gates the Mode A class on this. Defining it once here is enough
        # for the whole compilation unit.
        cg.add_define("USE_BLE_CLIENT")
        var = cg.new_Pvariable(config[CONF_ID])
        await cg.register_component(var, config)
        cg.add(var.set_coordinator(coord_var))
        cg.add(var.set_log_tag(log_tag))
        await ble_client.register_ble_node(var, config)
    else:
        # Mode B — PhilipsShaverStandalone extends BLEClientBase directly
        var = cg.new_Pvariable(config[CONF_ID])
        await cg.register_component(var, config)
        cg.add(var.set_coordinator(coord_var))
        cg.add(var.set_log_tag(log_tag))

        pref_ns = zlib.crc32(config[CONF_ID].id.encode())
        cg.add(var.set_pref_namespace(pref_ns))

        if CONF_MAC_ADDRESS in config:
            cg.add(var.set_address(config[CONF_MAC_ADDRESS].as_hex))
        cg.add(var.set_auto_connect(config[CONF_AUTO_CONNECT]))

        await esp32_ble_tracker.register_client(var, config)
