# Philips Shaver Integration for Home Assistant

[![Home Assistant Marketplace](https://img.shields.io/badge/Marketplace-listed-41BDF5.svg)](https://www.home-assistant.io/integrations/marketplace/)
[![GitHub Release](https://img.shields.io/github/v/release/mtheli/philips_shaver)](https://github.com/mtheli/philips_shaver/releases)
[![License: MIT](https://img.shields.io/github/license/mtheli/philips_shaver)](LICENSE)

This is a custom component for Home Assistant to integrate **Philips Bluetooth-enabled shavers**.

The integration connects to your shaver via **Bluetooth Low Energy (BLE)** to provide status, usage, and advanced telemetry data. It automatically detects the capabilities of your specific model during setup to only show relevant entities.

<a href="./images/device.png"><img src="./images/device.png" alt="Device overview in Home Assistant" width="880"></a>

Two connection methods are supported:

1.  **Direct Bluetooth** — connects from the HA host's Bluetooth adapter. Event-driven: detects when the shaver wakes up via BLE advertisements, then establishes a persistent live connection.
2.  **ESP32 BLE Bridge** — an ESP32 running ESPHome acts as a wireless BLE relay. Ideal when the shaver is out of Bluetooth range of the HA host.

> [!NOTE]
> The standard ESPHome `bluetooth_proxy` is **not currently supported** — it does not handle the shaver's LE Secure Connections pairing. Use the dedicated ESP32 BLE Bridge component (Option B) instead, which can run a `bluetooth_proxy` for *other* BLE devices alongside it.

See [Configuration](#configuration) for setup instructions.

---

## Table of Contents

- [Tested Models](#tested-models)
- [Lovelace Card](#lovelace-card)
- [Community](#community)
- [Supported Languages](#supported-languages)
- [Features](#features)
- [Prerequisites](#prerequisites)<!-- ha-marketplace:exclude-start -->
- [Installation](#installation)<!-- ha-marketplace:exclude-end -->
- [Configuration](#configuration)
  - [Option A: Direct Bluetooth](#option-a-direct-bluetooth-pairing)
  - [Option B: ESP32 BLE Bridge](#option-b-esp32-ble-bridge)
  - [Bluetooth adapter](#bluetooth-adapter)
- [Example Automations](#example-automations)
- [Troubleshooting & Caveats](#troubleshooting--caveats)
- [Sending a capture](#sending-a-capture)
- [BLE Protocol](#ble-protocol)
- [Screenshots](#screenshots)

---

## Tested Models

| Model | Direct BLE | ESP32 Bridge | Tested by |
| :--- | :---: | :---: | :--- |
| **Shaver Series 7000** | | | |
| [S7886](https://www.usa.philips.com/c-p/S7886_84/shaver-series-7000-wet-dry-electric-shaver) | :white_check_mark: | | Community ([#5](https://github.com/mtheli/philips_shaver/issues/5)) |
| [S7887](https://www.usa.philips.com/c-p/S7887_82/shaver-series-7000-wet-dry-electric-shaver) | :white_check_mark: | :white_check_mark: | Community ([forum](https://community.home-assistant.io/t/philips-bluetooth-shaver-monitoring/858822/8), [#27](https://github.com/mtheli/philips_shaver/issues/27)) |
| [S7786](https://www.philips.co.uk/c-p/S7786_50/shaver-series-7000-wet-and-dry-electric-shaver) | :white_check_mark: | | Community ([#21](https://github.com/mtheli/philips_shaver/issues/21)) |
| [S7788](https://www.usa.philips.com/c-p/S7788_82/norelco-shaver-7100-wet-dry-electric-shaver-series-7000) | | :white_check_mark: | Community ([#13](https://github.com/mtheli/philips_shaver/pull/13)) |
| S7785 | | :white_check_mark: | Community ([#28](https://github.com/mtheli/philips_shaver/issues/28)) |
| **Shaver Series 8000** | | | |
| [S8697](https://www.philips.co.uk/c-p/S8697_55/shaver-series-8000-wet-and-dry-electric-shaver) | | :white_check_mark: | Community ([#25](https://github.com/mtheli/philips_shaver/issues/25)) |
| **Shaver Series 9000** | | | |
| [S9986](https://www.philips.co.uk/c-p/S9986_55/shaver-series-9000-wet-and-dry-electric-shaver) | | :white_check_mark: | Community ([#7](https://github.com/mtheli/philips_shaver/issues/7)) |
| [S9987](https://www.philips.co.uk/c-p/S9987_55/shaver-series-9000-wet-and-dry-electric-shaver) | :white_check_mark: | | Community ([#9](https://github.com/mtheli/philips_shaver/issues/9)) |
| **Shaver Series 9000 Prestige (i9000)** | | | |
| [XP9201](https://www.usa.philips.com/c-p/XP9201_88/i9000-prestige-wet-dry-electric-shaver-with-senseiq) | :white_check_mark: | :white_check_mark: | Maintainer |
| [XP9202](https://www.philips.com.au/c-p/XP9202_33/i9000-prestige-wet-dry-electric-shaver-with-skiniq) | :white_check_mark: | | Community ([#11](https://github.com/mtheli/philips_shaver/issues/11)) |
| [XP9400](https://www.usa.philips.com/c-p/XP9400_89/i9000-prestige-ultra-wet-dry-electric-shaver-with-senseiq-pr) | :white_check_mark: | :white_check_mark: | Community ([#1](https://github.com/mtheli/philips_shaver/issues/1), [#3](https://github.com/mtheli/philips_shaver/issues/3)) |
| [XP9402](https://www.philips.com.au/c-p/XP9402_27/i9000-prestige-ultra-wet-dry-electric-shaver-with-skiniq-pro) | :white_check_mark: | :white_check_mark: | Community ([#11](https://github.com/mtheli/philips_shaver/issues/11), [#16](https://github.com/mtheli/philips_shaver/issues/16)) |
| [XP9405](https://www.usa.philips.com/c-p/XP9405_84/i9000-prestige-ultra-wet-dry-electric-shaver-with-senseiq-pr) | :white_check_mark: | | Community ([forum](https://community.home-assistant.io/t/has-anyone-integrated-philips-s9000-with-home-assistant/592101/6)) |
| **OneBlade 360** | | | |
| [QP4530](https://www.usa.philips.com/c-p/QP4530_90/oneblade-360-with-connectivity-face) | :white_check_mark: | :white_check_mark: | Maintainer |

Other BLE-enabled Philips shavers and groomers using the same GATT services may also work. The integration auto-detects available services and capabilities during setup — entities are only created for features your device supports. If your model works, please [let me know](https://github.com/mtheli/philips_shaver/issues) so I can add it to the list! If your model is listed but an entity shows a wrong value or is missing, a [capture](#sending-a-capture) helps to find out why.

---

## Lovelace Card

A dedicated dashboard card — the **Philips Shaver Card** — ships with this integration. No separate installation and no dashboard resource setup needed: the integration registers the card automatically (you'll see one entry under *Settings → Dashboards → Resources*, which it keeps up to date). Add it via the dashboard card picker or in YAML:

```yaml
type: custom:philips-shaver-card
device_id: <your-device-id>
title: My Shaver   # optional, defaults to the device's name
show_model: true   # optional, show model number as subtitle (default: true)
compact: false     # optional, hide the drawing of the device (default: false)
```

| Ready | Shaving | OneBlade |
| :---: | :---: | :---: |
| <a href="./images/card_standby.png"><img src="./images/card_standby.png" alt="Card while the shaver is not in use" width="270"></a> | <a href="./images/card_shaving.png"><img src="./images/card_shaving.png" alt="Card while shaving" width="270"></a> | <a href="./images/card_oneblade.png"><img src="./images/card_oneblade.png" alt="Card of a OneBlade" width="270"></a> |

The card switches between standby, shaving, charging, and cleaning. While shaving it shows a live pressure gauge (OneBlade: speed). Otherwise it shows the battery level, the number of shaves the battery is still good for, and how the last shave went. `compact: true` leaves out the drawing.

When fewer than three cleanings are left in the cleaning cartridge, the card says so. After you have put in a new one, tap the arrow and confirm to set the counter back to 30.

| Cartridge almost empty | After tapping the arrow |
| :---: | :---: |
| <a href="./images/card_cartridge.png"><img src="./images/card_cartridge.png" alt="Hint that the cleaning cartridge is almost empty, with an arrow to reset the counter" width="270"></a> | <a href="./images/card_cartridge_confirm.png"><img src="./images/card_cartridge_confirm.png" alt="The card asks whether the cartridge was replaced" width="270"></a> |

> [!NOTE]
> **Upgrading from the standalone card?** The card was previously distributed separately as [philips_shaver_card](https://github.com/mtheli/philips_shaver_card). If that copy is still installed, remove it — uninstall *Philips Shaver Card* in the Marketplace (in HACS before Home Assistant 2026.11; this also removes the dashboard resource), or delete the manually added resource under *Settings → Dashboards → Resources*. A leftover standalone copy can shadow the bundled, up-to-date card; the integration raises a repair issue if it detects one. Your dashboards keep working unchanged — the card type stays `custom:philips-shaver-card`. Card development continues in that repository; releases ship here.

---

## Community

### Videos

[<img src="https://img.youtube.com/vi/ROI91x2Swv8/maxresdefault.jpg" alt="Smartes Badezimmer? So hilft dir ein Shelly Wall Display beim Zähneputzen & Rasieren!" width="480">](https://www.youtube.com/watch?v=ROI91x2Swv8)

[Smartes Badezimmer? So hilft dir ein Shelly Wall Display beim Zähneputzen & Rasieren!](https://www.youtube.com/watch?v=ROI91x2Swv8) — Video by [@smartmatic](https://github.com/smartmatic) showing the integration and card on a Shelly Wall Display with XP9405 and ESP32 Bridge (German)

[Philips Rasierer in Home Assistant integrieren und per Philips Shaver Karte ins Dashboard](https://www.youtube.com/shorts/ILX4mZ7Vg58) — YouTube Short by [@smartmatic](https://github.com/smartmatic) showing the setup and the card (German)

### Display on the ESP bridge

<img src="images/atoms3r_display.jpg" alt="AtomS3R status screen while shaving" width="200">

The ESP32 bridge can drive a small screen in the bathroom: [`atom-s3r-display.yaml`](esphome/atom-s3r-display.yaml) shows a pressure gauge while shaving, the cleaning progress and the battery on an M5Stack AtomS3R. [`atom-s3r-display-combo.yaml`](esphome/atom-s3r-display-combo.yaml) adds two Philips Sonicare toothbrushes on the same device. All screens are in the [ESPHome README](esphome/README.md#atoms3r-display).

### Maintenance reminders

[Maintenance Supporter](https://github.com/iluebbe/maintenance_supporter) by [@iluebbe](https://github.com/iluebbe) and [Home Keeper](https://github.com/prestomation/ha-home-keeper) by [@prestomation](https://github.com/prestomation) detect this integration and offer tasks to replace the shaver head and the cleaning cartridge, based on the **Shaver Head Remaining** and **Cleaning Cartridge Remaining** sensors.

<img src="images/maintenance_supporter_card.png" alt="Maintenance Supporter card with the shaver head replacement due" width="500">

*The Maintenance Supporter card once the shaver head is used up.*

[Maintenance](https://github.com/juju35/ha-maintenance) by [@juju35](https://github.com/juju35) tracks the shaver head (from v0.5.4), based on the **Shaver Head Remaining** sensor.

<img src="images/maintenance_card.png" alt="Maintenance card with a shaver head that is used up" width="500">

*The Maintenance card once the shaver head is used up.*

---

## Supported Languages

| Language | Code | Comment |
|----------|------|---------|
| English  | en | |
| Deutsch  | de | |

Setup dialogs, entity names and entity states all follow the language configured in your Home Assistant instance (per-user profile setting). This includes binary sensor states, which otherwise fall back to English. If your language is not yet supported, it falls back to English. Contributions for additional languages are welcome — copy `custom_components/philips_shaver/translations/en.json`, translate the values and open a pull request.

---

## Features

This integration creates a new device for your shaver and provides the following entities based on your device's hardware:

### Main Controls & Status
| Entity | Type | Description |
| :--- | :--- | :--- |
| **Activity** | Sensor | Current detailed status (`Off`, `Shaving`, `Charging`, `Cleaning`, `Locked`). |
| **Shaving Mode** | Select | Change the shaving intensity (e.g., `Sensitive`, `Normal`, `Intense`, `Custom`, `Foam`). |
| **Battery Level** | Sensor | The current battery charge level (`%`). |
| **Travel Lock** | Binary Sensor | Indicates if the travel lock is active. |
| **Charging** | Binary Sensor | Indicates if the shaver is currently charging. |
| **Light Ring** | Switch | Enable or disable the pressure coaching light ring. |
| **Handle Load Type** | Sensor | Detected head attachment (`Shaving Heads`, `Trimmer`, `Styler`, `Brush`, etc.). |
| **Motion** | Sensor | Live motion feedback (`No Motion`, `Small Circles`, `Large Strokes`). |

### Pressure, Motor & Coaching (S7000/S9000)
| Entity | Type | Description |
| :--- | :--- | :--- |
| **Pressure Value** | Sensor | Live pressure data from the sensor. |
| **Pressure State** | Sensor | Categorized feedback (`Too Low`, `Optimal`, `Too High`). |
| **Pressure Light Ring** | Light | Configure the LED ring colors for various pressure states. |
| **Light Ring Brightness** | Select | Adjust the pressure light ring brightness (`High`, `Medium`, `Low`). |
| **Motor Speed** | Sensor | Live motor speed in RPM (e.g., ~2200 RPM). Only on models with shaving modes (e.g. XP9201); empty on others. |
| **Motor Target Speed** | Sensor | Motor speed the shaver aims for: the set value of the active shaving mode, or the fixed set value on models without shaving modes (e.g. S7885, OneBlade). |
| **Motor Current** | Sensor | Current motor power consumption in mA. |

### Speed Coaching (OneBlade)
| Entity | Type | Description |
| :--- | :--- | :--- |
| **Speed** | Sensor | Live grooming speed (0–200 raw). |
| **Speed Verdict** | Sensor | Real-time feedback (`Optimal`, `Too Slow`, `Too Fast`). Computed locally from speed and zone thresholds. |

### Usage & Maintenance
| Entity | Type | Description |
| :--- | :--- | :--- |
| **Shave Duration** | Sensor | Run time of the current shave in seconds, held as the result of the last one once the device closes the session (30 minutes after the final run). |
| **Last Shave** | Sensor | When the last shave ended. Attributes: `duration` in seconds and `segments`, the rated pressure (OneBlade: speed) over the shave as `[state, seconds]`. Runs with pauses of less than 30 minutes count as one shave, runs in the cleaning station are left out. Filled from the first shave after installing this version. |
| **Total Motor Runtime** | Sensor | Cumulative motor runtime in minutes. |
| **Device Age** | Sensor | Firmware-reported device age in seconds. Static on most models (disabled by default). |
| **Days Since Last Used** | Sensor | Days elapsed since the last use. |
| **Charge Cycles** | Sensor | Total number of charge cycles. |
| **Remaining Shaves** | Sensor | Estimated number of shaves remaining, based on the battery level and your average motor runtime per use (runs in the cleaning station included). Uses default durations until the shaver has been used 5 times. |
| **Number of Uses** | Sensor | Total number of operational uses. |
| **Head Remaining** | Sensor | The remaining life of the shaver head (`%`). |
| **Blade Replacement** | Button | Confirm a blade replacement — resets the head remaining counter to 100%. |
| **Cleaning Progress** | Sensor | Progress of the cleaning cycle in `%` (if applicable). |
| **Cleaning Cycles** | Sensor | Total number of cleaning cycles. A counted cleaning also clears the shaver's clean reminder, which the shaver does not clear itself. |
| **Cleaning Cartridge Remaining** | Sensor | Estimated remaining cleaning cartridge uses (accounts for fluid evaporation). |
| **Reset Cleaning Cartridge** | Button | Reset the cleaning cartridge counter after inserting a new cartridge. |

### Diagnostics
| Entity | Type | Description |
| :--- | :--- | :--- |
| **Last Seen** | Sensor | Time in minutes since the device was last reachable. |
| **BLE RSSI** | Sensor | Bluetooth signal strength (`dBm`, direct BLE only). |
| **Adapter** | Sensor | Bluetooth adapter currently carrying the connection (e.g. `hci0`, `<esp_name>`). With a fixed adapter it names that adapter even while the shaver is asleep. |
| **Adapter Selection** | Sensor | `automatic` or `fixed` (direct BLE only), see [Bluetooth adapter](#bluetooth-adapter). |
| **Adapter Type** | Sensor | Classification of the active transport: `direct_ble` / `esp_bridge` / `stock_proxy` / `unknown`. |
| **BLE Connected** | Binary Sensor | BLE connection status to the shaver. |
| **ESP Connected** | Binary Sensor | ESP32 bridge online status (ESP bridge only). |
| **ESP Build** | Sensor | ESPHome and ESP-IDF version the bridge firmware was built with (ESP bridge only). |
| **ESP Chip** | Sensor | Chip of the ESP bridge (e.g. *ESP32-S3*); the `address_resolution` attribute shows whether the host (`host`) or the Bluetooth controller (`controller`) resolves rotating Bluetooth addresses (ESP bridge only, bridge firmware 1.14.2 or later). |
| **Bridge Version** | Sensor | ESP bridge firmware version (ESP bridge only). |
| **Bridge Firmware** | Update | Passive notification when newer ESP bridge firmware is available, with cumulative release notes. Informational only — there's no install button; reflash via ESPHome (ESP bridge only). |
| **ESP Last Boot** | Sensor | Timestamp of the ESP bridge's last boot — useful to detect ESP reboots (ESP bridge only). |
| **Status** | Sensor | Raw state reported by the shaver (`Off`, `Shaving`, `Charging`). Reports `Shaving` while the cleaning station runs the motor; use **Activity** for the combined state (disabled by default). |
| **Firmware** | Sensor | Installed firmware version (disabled by default). |
| **Model Number** | Sensor | Device model number (disabled by default). |

---

## Prerequisites

* A compatible Philips Shaver (see [Tested Models](#tested-models) above).
* **Either** a Home Assistant instance with the **Bluetooth integration** enabled and a working Bluetooth adapter, **or** an ESP32 running the [BLE bridge component](esphome/SETUP.md).
* The shaver supports only one active connection at a time — it must be **unpaired from your phone**, any manufacturer app ([GroomTribe](https://www.philips.at/c-w/malegrooming/products/groomtribe-app.html) / [OneBlade](https://www.philips.com/c-w/country-selectorpage/myoneblade.html)), **and from the device itself** before Home Assistant can connect.

---

<!-- ha-marketplace:exclude-start -->
## Installation

### Marketplace (recommended)

This integration is listed in the Home Assistant **Marketplace**. Click the button below, or go to **Settings → Marketplace** and search for "Philips Shaver". Select **Install** and the setup starts right away, no restart needed.

[![Open in the Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=mtheli&repository=philips_shaver&category=integration)

Requires Home Assistant 2025.1 or newer. On Home Assistant before 2026.11, the button opens the repository in [HACS](https://hacs.xyz/docs/use/) instead. Download it there and restart Home Assistant.

<details>
<summary>Manual installation</summary>

1.  Copy the `custom_components/philips_shaver` directory from this repository into your Home Assistant `config/custom_components/` folder.
2.  Restart Home Assistant.

</details>

---
<!-- ha-marketplace:exclude-end -->

## Configuration

The integration supports two connection methods:

| | Method | Best for |
| :--- | :--- | :--- |
| **[Option A](#option-a-direct-bluetooth-pairing)** | **Direct Bluetooth** | HA host is within Bluetooth range of the shaver (typically 5–10 m / 15–30 ft, less through walls) |
| **[Option B](#option-b-esp32-ble-bridge)** | **ESP32 BLE Bridge** | Shaver is out of range — a small ESP32 device placed near the shaver relays data over WiFi |
| ❌ | ~~Stock ESPHome `bluetooth_proxy`~~ | **Not currently supported** — the standard ESPHome Bluetooth Proxy does not handle the shaver's LE Secure Connections pairing. Use Option B (the dedicated bridge component) instead, which can run a `bluetooth_proxy` for *other* BLE devices alongside it. |

> [!IMPORTANT]
> The shaver must be **fully unpaired** (from your phone **and** the device itself) before connecting to Home Assistant.
> Follow the [Unpairing Guide](docs/UNPAIRING.md) for step-by-step instructions.

> [!TIP]
> Want to see the setup dialogs before you start? The **[interactive config-flow walkthrough](https://mtheli.github.io/philips_shaver/config_flow_walkthrough.html)** lets you click through every screen of the setup — normal path, conditional branches, errors and aborts — with example data ([HTML source](docs/config_flow_walkthrough.html)).

### Option A: Direct Bluetooth (Pairing)

1.  Ensure the shaver is **turned on**.
2.  Navigate to **Settings > Devices & Services**.
3.  The shaver should appear under **Discovered** — click **Configure**.
    - If not discovered automatically, click **+ Add Integration**, search for "**Philips Shaver**", and enter the MAC address manually.
4.  Click **Submit**. The integration connects and pairs automatically.

> [!TIP]
> **Automatic pairing** works out of the box on Home Assistant OS and any Linux system with BlueZ. Pairing, trusting, and stale bond removal are handled automatically via D-Bus — no terminal commands needed. If pairing times out repeatedly on a cheap USB dongle, see [Known Issues](docs/KNOWN_ISSUES.md#some-usb-dongles-cannot-complete-smp-bonding).

<details>
<summary>Manual Pairing (Fallback for Docker, macOS, etc.)</summary>

On systems without D-Bus, the integration will show instructions for manual pairing via terminal instead. You have two options:

#### Automated Pairing Script

```bash
bash /config/custom_components/philips_shaver/scripts/pair.sh
```

The script scans for nearby Philips devices, lets you choose which one to pair, and handles the `bluetoothctl` agent setup required for LE Secure Connections.

You can also pair a specific device directly:

```bash
bash /config/custom_components/philips_shaver/scripts/pair.sh AA:BB:CC:11:22:33
```

#### Manual Pairing with `bluetoothctl`

1.  Start the Bluetooth control tool:

    ```bash
    bluetoothctl
    ```

2.  Register the pairing agent (required for LE Secure Connections):

    ```bash
    agent KeyboardDisplay
    default-agent
    ```

3.  Start scanning to find your shaver. It will appear as "Philips XP9201" or similar. Note down its **MAC Address** (e.g., `AA:BB:CC:11:22:33`).

    ```bash
    scan on
    # ... Wait for the shaver to appear and note the address.
    scan off
    ```

4.  Pair and trust the device:

    ```bash
    pair AA:BB:CC:11:22:33
    trust AA:BB:CC:11:22:33
    exit
    ```

After manual pairing, return to the integration setup dialog and click **Submit** to retry.

</details>

### Option B: ESP32 BLE Bridge

If your Home Assistant host is too far from the shaver for a direct Bluetooth connection, you can use an [ESP32](https://esphome.io/components/esp32.html) as a wireless BLE bridge. The ESP32 connects to the shaver and relays data to HA over WiFi.

This is **not** a standard ESPHome Bluetooth Proxy — it is a custom component that handles the shaver's LE Secure Connections pairing and provides full read/write/subscribe access to all GATT characteristics.

A single ESP32 can bridge **multiple devices** (e.g. a shaver and an OneBlade simultaneously).

> **Note:** This option requires basic [ESPHome](https://esphome.io/) knowledge (flashing firmware, editing YAML configs). If you're new to ESPHome, check out [Getting Started with ESPHome](https://esphome.io/guides/getting_started_hassio) first.

The bridge supports two pairing modes per `philips_shaver:` entry:

- **Mode A — Fixed MAC** (`ble_client_id:` references a `ble_client:` block with the shaver's MAC). Pairing happens once, manually via `pair.sh` from the host. Deterministic slot-to-shaver mapping; ideal when you already know the MAC.
- **Mode B — Auto-Discovery** (no `ble_client_id:`, no `mac_address:`). The bridge scans for the universal Philips Shaver Platform Service UUID, bonds to the first match via the HA setup dialog's pair-mode flow, and persists the bonded MAC in NVS. No terminal access needed; ideal for Bluetooth-Proxy-only setups or when you want to swap shavers without re-flashing.

For the complete setup guide and Mode A vs Mode B comparison, see **[ESP Bridge Setup Guide](esphome/SETUP.md)** and [`esphome/README.md`](esphome/README.md).

### Bluetooth adapter

For direct Bluetooth entries only. When the Home Assistant host has more than one local Bluetooth adapter, the setup dialog and the options let you choose which one the shaver uses. The shaver connects only through that adapter: if it does not receive the shaver, there is no connection, and the log names the adapters that do. Preselected is the adapter that receives the shaver best (setup) or the one it is paired with (options).

There is no "automatic" choice: the shaver keeps only one pairing, so a stronger adapter without that pairing cannot connect. Entries without a choice — a single adapter, or set up before this option existed — connect through the adapter the shaver is paired with, and only without any pairing through the strongest one.

Bluetooth proxies are never offered: they cannot complete the shaver's pairing.

To move a shaver to another adapter, open the entry's options. If the new adapter needs a pairing first, that follows in the next step. The shaver keeps only one pairing at a time, so that step asks you to reset Bluetooth on the shaver itself first (see the [Unpairing Guide](docs/UNPAIRING.md#step-2-unpair-on-the-device-itself)); pairings on the other local adapters are removed afterwards. With a single adapter there is nothing to choose, and the options close right away.

The diagnostic sensors **Adapter Selection** and **Adapter** show the current setting and the adapter carrying the link.

---

## Example Automations

See **[AUTOMATIONS.md](docs/AUTOMATIONS.md)** for ready-to-use automation examples, including low battery alerts, smart plug charging, usage reminders, and maintenance notifications.

---

## Troubleshooting & Caveats

* *Pairing fails*: The shaver must be unpaired from **both** your phone's Bluetooth settings **and** from the device itself. Unpairing in the app alone is not enough — see the [unpairing instructions](#configuration) for your model. This is the most common cause of pairing failures.
* *Shaver ignores all pairing requests*: If the shaver no longer pairs with anything — not even the official Philips app — a **30-second factory reset** usually recovers it. See the [Unpairing Guide](docs/UNPAIRING.md#last-resort-factory-reset-30-seconds).
* *Pairing times out on one adapter but works on another*: Some cheap USB Bluetooth dongles cannot complete the SMP bonding handshake at all — see [Known Issues](docs/KNOWN_ISSUES.md#some-usb-dongles-cannot-complete-smp-bonding).
* *Connection Conflict*: If the integration fails to set up, ensure no smartphone is currently connected to the shaver.
* *ESPHome Bluetooth Proxy*: The standard ESPHome Bluetooth Proxy does **not** work with this shaver because it requires LE Secure Connections pairing ([details](esphome/KNOWN_ISSUES.md#standard-esphome-bluetooth-proxies-cannot-pair-a-shaver)). Use the dedicated [ESP32 BLE Bridge](esphome/SETUP.md) instead.
* *Stability:* Bluetooth signals are weak. Ensure your HA host or ESP32 bridge is placed as close to the shaver's location as possible.

---

## Sending a capture

If your model is missing from [Tested Models](#tested-models), or an entity shows a wrong value or is missing, a capture of what the shaver reports helps more than a screenshot. Attach it to a new [issue](https://github.com/mtheli/philips_shaver/issues).

Run the action `philips_shaver.capture_gatt` (**Developer Tools → Actions**) while the shaver is connected. The action works over Direct Bluetooth and the ESP32 BLE Bridge (bridge v1.15.0 or newer). It saves the shaver's GATT table and every readable value as `philips_shaver_capture_<model>.json` in your Home Assistant config folder. The MAC address and the Serial Number and System ID fields are removed. All other values stay as the shaver reports them, including stored usage data (shave history, counters), so have a look through the file before you attach it.

```yaml
action: philips_shaver.capture_gatt
```

---

## BLE Protocol

The integration communicates directly via BLE — no cloud, no app required. All communication is fully local.

The shaver exposes multiple GATT services with individual characteristics for each data point (battery, motor, pressure, light ring, etc.). Data is read directly from these characteristics and live updates are received via GATT notifications.

For a detailed technical description of the BLE protocol including service UUIDs, characteristic reference, data formats, and capability flags, see [BLE_PROTOCOL.md](docs/BLE_PROTOCOL.md).

For debug service actions (reading arbitrary BLE characteristics via Developer Tools), see [ADVANCED.md](docs/ADVANCED.md).

## Screenshots

| Discovery | Capabilities | Device | Diagnostics | Connection |
| :---: | :---: | :---: | :---: | :---: |
| <a href="./images/discovery.png"><img src="./images/discovery.png" alt="Discovery" width="156"></a> | <a href="./images/setup_capabilities.png"><img src="./images/setup_capabilities.png" alt="Capabilities" width="156"></a> | <a href="./images/device.png"><img src="./images/device.png" alt="Device" width="156"></a> | <a href="./images/diagnostic.png"><img src="./images/diagnostic.png" alt="Diagnostics" width="156"></a> | <a href="./images/device_connection.png"><img src="./images/device_connection.png" alt="Connection" width="156"></a> |

| While Shaving | Card: Too Much Pressure | Card: Dark Theme |
| :---: | :---: | :---: |
| <a href="./images/device_shaving.png"><img src="./images/device_shaving.png" alt="Device page while shaving" width="270"></a> | <a href="./images/card_pressure_high.png"><img src="./images/card_pressure_high.png" alt="Pressure too high" width="270"></a> | <a href="./images/card_dark.png"><img src="./images/card_dark.png" alt="Dark theme" width="270"></a> |

| Card: Charging | Card: Cleaning |
| :---: | :---: |
| <a href="./images/card_charging.png"><img src="./images/card_charging.png" alt="Charging" width="414"></a> | <a href="./images/card_cleaning.png"><img src="./images/card_cleaning.png" alt="Cleaning" width="414"></a> |

## Disclaimer

This is an independent community project and is not affiliated with, endorsed by, or sponsored by Philips. All product names, trademarks, and registered trademarks are property of their respective owners.

## License

[MIT](LICENSE)
