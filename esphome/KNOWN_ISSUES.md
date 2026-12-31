# ESP bridge known issues

Issues with the ESP32 bridge, ESPHome and ESP-IDF. Issues with Bluetooth adapters on the Home Assistant host and with the shavers themselves are in the [general known issues](../docs/KNOWN_ISSUES.md).

## Contents

| Issue | Affects | Known since | Status |
| :--- | :--- | :--- | :--- |
| [ESP bridge loses pairings with ESP-IDF 5.5.6 and 6.1.1](#esp-bridge-loses-pairings-with-esp-idf-556) | ESPHome 2026.10 to 2026.12 (ESP-IDF 5.5.6, 6.1.1) without ESPHome's workaround | 2026-10-25 | ⚠️ Workaround: ESP-IDF 5.5.7 |
| [A failed encryption can cost the pairing](#a-failed-encryption-can-cost-the-pairing) | Bridge firmware before 1.16.0, or built with ESP-IDF 5.5.5 or older | 2026-12-31 | ✅ Fixed in bridge firmware 1.16.0 with ESP-IDF 5.5.7 |
| [Standard ESPHome Bluetooth proxies cannot pair a shaver](#standard-esphome-bluetooth-proxies-cannot-pair-a-shaver) | Standard ESPHome Bluetooth proxies | 2026-07-22 | ℹ️ By design, use the bridge |

---

<a id="esp-bridge-loses-pairings-with-esp-idf-556"></a>

## ESP bridge loses pairings with ESP-IDF 5.5.6 and 6.1.1

**Known since:** 2026-10-25

**Status:** Bug in ESP-IDF 5.5.6 and 6.1.1 ([espressif/esp-idf#19286](https://github.com/espressif/esp-idf/issues/19286)). ESP-IDF 5.5.7 has the fix, and so will the next 6.1 release; no ESPHome release uses either by default yet. ESPHome 2026.11 and newer work around the bug when they build with the native ESP-IDF toolchain (the default) on Linux or macOS. Otherwise, build the bridge with ESP-IDF 5.5.7, as the example configs do.

ESPHome 2026.10 and 2026.11 build with ESP-IDF 5.5.6 by default, ESPHome 2026.12 with ESP-IDF 6.1.1. In these versions, the Bluetooth stack drops the stored pairing from memory when a paired shaver reconnects, and deletes the device record when the connection ends. On the next connection attempt the bridge has no key anymore and starts a new pairing, which the shaver refuses because it is still paired.

### Symptoms

- The shaver stays connected for hours, but after the first disconnect it does not reconnect anymore.
- The bridge log shows `Deleting unpaired device` when the connection ends, and then `auth fail reason=82` on the next attempts.
- With bridge firmware before 1.16.0, the bridge deletes its copy of the pairing. From then on only unpairing on the shaver and pairing again helps.
- Home Assistant shows a repair issue "Philips Shaver: ESP bridge … loses pairings (ESP-IDF v5.5.6)" (or v6.1.1). The bridge reports its ESP-IDF version, and the integration raises the issue for 5.5.6 and 6.1.1, unless the bridge also reports that ESPHome's workaround is in its firmware (bridge firmware 1.15.1 and newer).

### Fix

**ESPHome 2026.11 or newer with the native ESP-IDF toolchain (the default) on Linux or macOS:** nothing to pin. ESPHome links its own workaround into the firmware. Update the bridge component to firmware 1.15.1 or newer, then rebuild and flash the bridge. It then reports the workaround, and the repair issue clears.

**In all other cases, or to be independent of the workaround:** pin ESP-IDF 5.5.7 in the bridge's YAML, then rebuild and flash it:

```yaml
esp32:
  framework:
    type: esp-idf
    version: 5.5.7
```

ESPHome prints a warning that this is not the recommended framework version; that is expected. A working pairing stays valid. If the bridge is already in the `reason=82` loop, unpair on the shaver and pair again once.

ESP-IDF 5.5.7 needs ESPHome 2026.7.1 or newer and the native ESP-IDF toolchain, which is the default there. With `toolchain: platformio` the build stops with "Framework version not recognized"; remove that line, or pin 5.5.5, which does not have this bug either but can [lose the pairing after a failed encryption](#a-failed-encryption-can-cost-the-pairing).

The pin stays in the example configs until an ESPHome release uses an ESP-IDF version with the fix by default.

---

## A failed encryption can cost the pairing

**Known since:** 2026-12-31

**Status:** Fixed in bridge firmware 1.16.0, built with ESP-IDF 5.5.7

The bridge deleted its pairing as soon as the encryption of one connection failed. A weak signal is enough for that. The bridge then tries to pair anew, which a shaver refuses as long as it still holds its own half of the pairing.

### Symptoms

- The shaver worked and does not reconnect anymore, although it is awake and close to the bridge.
- The bridge log shows `Auth failed` with `removing bond`, and `reason=82` on the next attempts.
- Home Assistant shows a repair issue "Philips Shaver: the pairing between … and ESP bridge … does not work" (integration versions after 0.38.3).

### Fix

1. Update the bridge component to firmware 1.16.0 and pin ESP-IDF 5.5.7 in the bridge's YAML, then rebuild and flash the bridge. ESP-IDF 5.5.5 and older delete the pairing on their own, whatever the bridge does.
2. If the bridge is already in the `reason=82` loop, [unpair on the shaver](../docs/UNPAIRING.md) once. The bridge then pairs again by itself.

From firmware 1.16.0 on, the bridge keeps the pairing when the connection was lost or the shaver refuses a new pairing, and pairs anew only when the shaver has rejected the key on two connections in a row, for example after its Bluetooth was reset.

---

## Standard ESPHome Bluetooth proxies cannot pair a shaver

**Known since:** 2026-07-22

**Status:** By design (proxy firmware limitation), use the dedicated bridge instead

Philips shavers pair via **LE Secure Connections with numeric comparison**.
A standard ESPHome `bluetooth_proxy` runs with `io_capability: none`, which
can only produce Just Works pairings — the proxy-side stack does not even
attempt the handshake, and every encrypted read fails with
`status=5` (insufficient authentication). Verified at the protocol level:
the proxy holds the connection, both probe reads fail, no SMP traffic
appears.

The config flow detects a proxy-carried connection and shows a dedicated
dialog with the working alternatives instead of running pairing tools that
cannot reach the proxy's bond store:

1. Set the shaver up via a **local Bluetooth adapter** on the Home
   Assistant host.
2. Use the dedicated **[ESP32 BLE Bridge](ESP_BRIDGE_SETUP.md)** — its
   firmware ships display-capable IO (DisplayYesNo) with auto-confirm, so
   the numeric-comparison pairing completes on the ESP32.

A proxy is still useful *alongside* the bridge for other BLE devices — the
bridge component and a `bluetooth_proxy` can share one ESP32.
