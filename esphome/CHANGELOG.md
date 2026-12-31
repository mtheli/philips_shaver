# ESP Bridge Changelog

<!-- Entries that carry no version of their own — build-time changes that leave
     the binary untouched — collect here until the next firmware release folds
     them into its section. The update entity only matches `## vX.Y.Z` headings,
     so nothing below this one reaches a user until it is renamed. Keep the
     section at the very top: sections run until the next *version* heading, so
     an Unreleased block placed between two releases would be served as part of
     the release above it. -->

## v1.16.0 — 2026-12-31

- **A single failed encryption no longer costs the pairing.** The bridge removed the bond as soon as one encryption failed, which a weak signal can cause, and the shaver refuses to pair anew while it still holds its half. The bridge now keeps the bond when the link was lost or the shaver refuses a new pairing, and removes it only after the shaver has rejected the key on two connections in a row, so it still pairs anew by itself after a Bluetooth reset on the shaver. `ble_pair_mode` no longer removes the bond of a slot that already has a shaver either. Three quick disconnects only count until a bond has worked once since the start. **Needs ESP-IDF 5.5.6 or newer (6.1.1 or newer on 6.x), so change `version: 5.5.5` to `version: 5.5.7` in your bridge's YAML before you update:** ESP-IDF 5.5.5 removes the bond on its own. The example configs now pin 5.5.7. The build turns that off with `CONFIG_BT_BLE_SMP_REMOVE_BOND_ON_PAIR_FAIL_AS_CENTRAL`, for all devices on the same ESP32, `bluetooth_proxy` included; a value set under `sdkconfig_options` wins.
- **A pairing attempt without success no longer turns off a slot that already has a shaver.** After `ble_pair_mode` or a scan ran out or was cancelled, such a slot stayed off until the ESP restarted.
- **`ready` tells whether the encryption has failed.** The status event carries `auth_failed`, because the bridge also reports `ready` when it gave up waiting for the encryption.

## v1.15.1 — 2026-12-18

- **The bridge reports ESPHome's workaround for the ESP-IDF bond loss.** ESPHome 2026.11 and newer link a workaround for the bond loss in ESP-IDF 5.5.6 and 6.1.1 ([espressif/esp-idf#19286](https://github.com/espressif/esp-idf/issues/19286)) when they build with the native ESP-IDF toolchain on Linux or macOS. `ble_get_info` now carries `bond_keys_fix` for such builds, and the integration then skips the repair issue. The build warning now also covers ESP-IDF 6.1.1, the default of ESPHome 2026.12, and stays quiet when the workaround is linked.

## v1.15.0 — 2026-11-23

- **New service `ble_list_services`.** Lists the connected shaver's services and characteristics with their properties and handles, one `esphome.philips_shaver_ble_services` event per service. The integration uses it for the new `philips_shaver.capture_gatt` action, which saves an anonymized GATT capture for bug reports without needing a PC. Older integrations ignore the service.

## v1.14.3 — 2026-11-08

- **Builds with ESPHome 2026.11.** ESPHome 2026.5 moved `format_hex` and the other heap-allocating helpers to `alloc_helpers.h`; from 2026.11 on `helpers.h` no longer brings them along, and the build failed with `'format_hex' was not declared in this scope`. The bridge includes the new header where it exists, so older ESPHome versions keep building as well.

## v1.14.2 — 2026-10-26

- **The bridge reports its chip and how it resolves rotating addresses.** `ble_get_info` now carries `chip` (e.g. `esp32s3`) and `addr_res`: `host` on the original ESP32 or with `-DCONFIG_BT_BLE_RPA_SUPPORTED=0` under `esphome: build_flags`, `ctrl` on newer chips, `ctrl_priv` when local privacy is on. The integration shows both on the new ESP Chip sensor; `MIN_BRIDGE_VERSION` does not move, older firmware leaves the sensor unknown.

## v1.14.1 — 2026-10-25

- **Builds with ESP-IDF 5.5.6 print a warning.** ESP-IDF 5.5.6, the default of ESPHome 2026.10.0, forgets a pairing after the first reconnect ([espressif/esp-idf#19286](https://github.com/espressif/esp-idf/issues/19286)). The build still runs, but a framed warning names the YAML pin to 5.5.5 and links the known issue.
- **No more deprecation warnings on ESPHome 2026.8 and later.** `ESPBTDevice::address_str()` is deprecated there and removed in ESPHome 2027.2.0; the bridge now formats the scanned address itself, with the same `AA:BB:CC:DD:EE:FF` text as before, so it keeps building on older ESPHome versions as well.
- **Missing `api:` flags now fail with their own name.** The bridge registers
  its services through `CustomAPIDevice` and fires events via
  `fire_homeassistant_event`, both gated behind `custom_services` and
  `homeassistant_services` since ESPHome 2025.7.0. A config without them used
  to fail deep inside the api headers, with nothing in the error pointing back
  at this component — the flags are documented in `SETUP.md`, but only someone
  who already suspects them goes looking. Reported against the Sonicare bridge
  ([philips_sonicare_ble#32](https://github.com/mtheli/philips_sonicare_ble/issues/32)),
  which shares this component's structure. Validation now names the flag that
  is actually missing and quotes the block to paste.

## v1.14.0 — 2026-07-27

- **A slot no longer bonds a device that another slot already owns.** In
  pair-mode a slot grabbed the first shaver it matched by service UUID —
  with no regard for the other slots on the node. If a second, already
  bonded device happened to advertise inside that window (e.g. after its
  hourly link drop), the armed slot could hijack it and save its identity,
  leaving two slots pointing at one device. Since the controller keeps one
  bond per peer MAC, that bond is shared: unpairing one slot then drops the
  other's, cascading into repeated auth failures. Pair-mode now skips any
  address a sibling slot already targets — bonded (even while the device
  sleeps) or mid-connect — at both the discovery and the post-auth stage.
  Only affects nodes running more than one slot; `MIN_BRIDGE_VERSION` stays
  1.8.0.

## v1.13.0 — 2026-07-26

- **Report a discovery window that ran on a passive scanner.** A pair or
  scan window can only match a shaver through its service UUID, and the
  handle sends that UUID only in the scan response — which a passive scan
  never requests. Home Assistant changed its default Bluetooth scanning
  mode to "Auto" in 2026.6 and migrates an active proxy into it, so a
  bridge that had been pairing fine can silently stop finding anything.
  The bridge now samples the scan mode while a window is open and, if it
  stayed passive the whole time, logs how to switch the device to Active
  and rides the state along in the `pair_timeout` event
  (`scanner_passive`) so Home Assistant can explain the failure. Purely
  additive — `MIN_BRIDGE_VERSION` stays `1.8.0`, and older bridges that
  omit the field degrade to the previous generic message.

## v1.12.0 — 2026-07-22

- **Build environment in `ble_get_info`.** Info events now carry
  `esphome_version` and `idf_version`, taken from the running binary —
  the same bridge version behaves differently depending on the
  underlying stack (Bluedroid fixes ship via ESP-IDF), so this answers
  the first support question of any bug report automatically. Surfaced
  in Home Assistant as the new "ESP Build" diagnostic sensor.
- **New `ble_unpair_mac(mac)` service.** Clears a bond by MAC from the
  controller's shared NVS store — useful for an orphaned bond that no
  slot has an identity to target. Because the store is slot-independent,
  the service is registered once per node (not per bridge_id), so a
  dual-slot board exposes a single copy instead of one per slot. Emits
  `bond_removed` / `bond_not_found` (distinct from the slot-unpair
  `unpaired` event).
- Fixed `-Wformat` warnings under the ESPHome 2026.7 native toolchain
  (GCC 14.2 defines `uint32_t` as `long unsigned int`). No behaviour
  change.

## v1.11.0 — 2026-07-04

- **Connection-parameter boost for batched reads.** After ~1–2 minutes of
  idle the device renegotiates the link into a power-save profile (245 ms
  connection interval + slave latency 1), which slows every ATT
  round-trip to ~490 ms — a full poll batch on such a link took ~14 s
  even with pipelining. When three or more calls pile up in the bridge's
  pending queue while the link sits in a slow profile, the bridge now
  requests a short interval (30–45 ms, latency 0) via
  `esp_ble_gap_update_conn_params()`. Measured live on XP9201 and QP4530:
  the device accepts within ~2.5–3 s and the rest of the batch runs at
  fresh-connection pace — an 18-characteristic batch dropped from ~9–13 s
  to ~4 s.
  - No restore step needed: the device renegotiates its own power-save
    profile once the link goes idle again, exactly as it does after a
    fresh connect.
  - Fresh (35 ms) and motor-on (15 ms) links are detected and left
    untouched; a 10 s cooldown prevents repeated GAP requests while a
    negotiation is still pending.
  - The request is logged as `Requesting conn-param boost …` (INFO); the
    accepted parameters appear in the next `Conn params now` line.

## v1.10.0 — 2026-07-03

- **Pipelined GATT reads.** `ble_read_char` calls that arrive while another
  read is in flight are no longer clobbering the single response-routing
  slot (which silently dropped the earlier read's result). They are now
  deferred through the bridge's pending-calls queue and drained one at a
  time as each read completes, so a burst of reads executes back-to-back at
  BLE pace without a Wi-Fi round-trip between them. Reads that race the SMP
  handshake (encryption still being established) are requeued and drained
  once authentication completes instead of failing.

  > The Home Assistant integration fires its poll cycle concurrently
  > (`asyncio.gather`) when it detects bridge **1.10.0+**, cutting the
  > post-connect read phase from ~15–23 s to ~2–3 s on a warm connection.
  > Against older bridges it keeps reading sequentially —
  > `MIN_BRIDGE_VERSION` stays `1.8.0`.

- **Single ATT-operation scheduler.** Only one ATT request may be
  outstanding per connection, and Bluedroid has been observed (live,
  three times) to lose the response of an operation racing another one —
  e.g. a read racing the post-reconnect CCCD subscribe burst. All
  coordinator-issued GATT operations now share one in-flight gate:
  - Reads **and characteristic writes** defer through the pending-calls
    queue while any tracked operation is outstanding (a read, a write,
    the encryption probe — whose characteristic `8d560117` doubles as a
    regular poll characteristic — or the subscribe burst, armed
    synchronously at registration so the very first queued read cannot
    race the CCCD writes; `WRITE_DESCR_EVT` handler newly added).
  - The queue drains as a loop on every completion path, so calls that
    fail synchronously (`not_found`, `gatt_err_*`) can never strand the
    entries queued behind them.
  - One ATT watchdog: if the in-flight operation makes no progress for
    10 s, all markers are force-cleared, a stuck read is resolved to HA
    as `error=read_timeout`, a stuck probe falls back to firing `ready`,
    and the queue keeps draining.
  - Late completion events are matched against the issued handle and
    ignored as stray if they don't belong to the current operation.

- **Connection-parameter visibility.** The bridge now logs the link's
  connection parameters: `Conn params initial: interval=… ms latency=…`
  on connect, and `Conn params now: …` whenever they change (polled on
  read/notify completions, since ESPHome drops the GAP update event
  before it reaches components). Devices renegotiate these parameters
  by state — fast after connecting, a power-save interval with slave
  latency once idle — which directly bounds how fast a poll batch can
  run. These INFO lines make that visible when debugging slow reads.

## v1.9.0 — 2026-06-30

- **Per-slot `friendly_name:` and `area:`.** Each `philips_shaver:` slot can
  now carry an optional `friendly_name:` and `area:` (both default empty).
  They are emitted in `ble_get_info` and printed in `dump_config`, so the Home
  Assistant integration can pre-fill the device name during setup, label the
  BLE-device picker by friendly name, and assign the device's area
  automatically. Purely additive — `MIN_BRIDGE_VERSION` stays `1.8.0`, and
  older bridges that omit these fields keep working unchanged.

  > Consumed by Home Assistant integration version **0.17.0** onwards.

## v1.8.2 — 2026-06-26

- **Firmware version is now a single source of truth.** The bridge version
  lives in `esphome/components/philips_shaver/VERSION` and is baked into the
  firmware at build time (injected as a compile define by `__init__.py`, read
  via the `PHILIPS_SHAVER_BRIDGE_VERSION` macro in `coordinator.h`) instead of
  a hard-coded constant. The Home Assistant integration reads the same file
  from GitHub to power a passive firmware-update notification, so new bridge
  firmware is surfaced without shipping an integration release. No behavioural
  change to the bridge itself — the bump from v1.8.1 only reflects the new
  version plumbing.

  > The firmware-update notification in Home Assistant is supported from
  > **integration version 0.16.0** onwards. Older integration versions ignore
  > this and keep working unchanged.

## v1.8.1 — 2026-05-22

- **Fix Mode B YAML validation error (Issue #10).** Configurations that
  followed the documented Fixed-MAC example (`mac_address:` without
  `ble_client_id:`) failed with the misleading `"'ble_client_id' is a
  required option for [philips_shaver]"` error. Root cause: `cv.Any`'s
  backtracking could not fall back cleanly from Mode A to Mode B when the
  nested `connected:` binary_sensor schema fired its deferred `declare_id`
  during the first attempt. Replaced `cv.Any` with explicit key-based
  routing — presence of `ble_client_id` selects Mode A, absence selects
  Mode B. Each schema now runs exactly once against a fresh config dict.
  No YAML changes needed; existing Mode A and Mode B configs continue to
  validate.

## v1.8.0 — 2026-05-08

- **Mode B auto-discovery pair flow.** YAML configs without
  `ble_client_id:` now define a self-contained `BLEClientBase` subclass
  that pairs to the first `8d560100`-advertising shaver via the new
  `ble_pair_mode` service, persists the bonded MAC in NVS, and
  auto-reconnects on subsequent boots. Eliminates the manual
  `pair.sh` round-trip for Bluetooth-Proxy-only setups.
- **Component refactored to 3 classes** (`ShaverCoordinator`,
  `ShaverBridge`, `PhilipsShaver` / `PhilipsShaverStandalone`). All
  GATT logic lives in the mode-agnostic Coordinator; the Bridge owns
  HA service registration; Workers are thin BLE-stack adapters. No
  user-visible behavior change in Mode A — the existing
  `ble_client_id`-based YAML configs flash and run unchanged.
- **4 new HA services** (Mode B only — guarded inside the Coordinator):
  - `ble_pair_mode(enabled, timeout_s)` — arm/disarm UUID-scan
  - `ble_unpair()` — remove the bond + clear NVS identity
  - `ble_scan(timeout_s)` — discovery-only; emits `scan_result` events
  - `ble_pair_mac(mac, timeout_s)` — targeted pair to a specific MAC
- **`ble_get_info` extended** with `mode`, `identity_source`
  (yaml/nvs/none), `identity_address`, `pair_capable`. HA-side config
  flow uses these to detect Mode B unpaired bridges and route to the
  setup-dialog pair flow instead of attempting a doomed capability
  fetch.
- **Auto-injected `bridge_id` on every event.** `fire_event()` now
  fills the `bridge_id` field if the emitting site didn't, so
  HA-side multi-bridge filtering works for `pair_complete`,
  `scan_result`, `unpaired`, etc. without each emit-site having to
  remember to set it.
- **Fix `pair_capable` semantic in `ble_get_info`.** The field used to be
  hardcoded `true` for every Mode B (standalone) bridge regardless of
  bond state. Now correctly reports `true` only when
  `mode == standalone && identity_source == "none"` — service-call
  consumers (Developer Tools, third-party automations) now see the
  field's real meaning.

## v1.7.0 — 2026-05-01

- **Fix BLE re-encrypt race on ESP32-S3 with hot GATT cache (Issue #6).**
  Bonded reconnects on ESP32-S3 could fail with auth `reason=97`
  (`SMP_ENC_FAIL`) when `SEARCH_CMPL_EVT` fires before BTM has
  rehydrated the bonded device record from NVS. The proactive
  `esp_ble_set_encryption()` call then ran while BTM still reported
  "Device not found", and the 3-strike auto-clean nuked the otherwise
  valid bond. Replaced with a lazy-encrypt pattern: `SEARCH_CMPL` issues
  a probe read on a Philips proprietary characteristic with
  `ESP_GATT_AUTH_REQ_NONE`. Bluedroid's automatic peer-encryption
  handles the bonded path transparently; if the probe surfaces
  `INSUF_AUTH`/`INSUF_ENCR`, encryption is initiated then and the read
  is retried after `AUTH_CMPL.success`. Fallback path for unknown
  models without the probe characteristic preserves the previous v1.5.2
  behaviour.
- **Defer `ready` event when `AUTH_CMPL.success` fires before
  `SEARCH_CMPL_EVT`.** When Bluedroid auto-encrypts on bonded
  reconnect, the auth event arrives before service discovery completes;
  firing `ready` from there raced with the probe-OK path and produced
  duplicate events. Three-way logic now distinguishes (a) probe-retry
  pending, (b) probe done or absent, and (c) discovery not yet
  complete. The new `start_post_auth_setup_()` helper is guarded by a
  per-connection `ready_fired_` flag.
- **Per-instance log tag for multi-bridge YAMLs.** Each
  `philips_shaver:` entry now uses `philips_shaver.<bridge_id>` as its
  ESP-IDF log tag, so dual-bridge setups (e.g. OneBlade + XP9201 on the
  same AtomS3R) produce unambiguous lines. Logger filter can target a
  single bridge by suffix.

## v1.6.2 — 2026-04-22

- Include `uptime_s` in `heartbeat` and `ready` events (previously only
  in `info`). Enables HA to detect bridge restarts via uptime
  regression and clear stale subscription state, so auto-resubscribe
  triggers when the API reconnects after an ESP reboot — even without
  HA actively requesting `ble_get_info`.

## v1.6.1 — 2026-04-17

- Stale-bond detection tuning: `RAPID_DISCONNECT_THRESHOLD_MS` raised
  from 5s to 10s. Service discovery on the XP9201 takes ~5.5s, so a
  disconnect right after re-encrypt (observed at ~5.7s) was missing the
  previous 5s window and the 3-fail auto-clear never triggered. 10s
  covers it with margin. Disconnect log now includes connect duration
  and reason code to make rapid-disconnect traces easier to read.

## v1.6.0 — 2026-04-17

- Fire `ready` status event from `AUTH_CMPL_EVT` (on success) instead of
  `SEARCH_CMPL_EVT`. Some shaver models expose a larger GATT table after
  bonding; reading before encryption completes caused "not found" errors
  for characteristics that only appear in the post-auth cache (observed
  with S7887 / Firmware Revision 0x2A26).
- Heartbeat-based `ready` re-fire is gated on `auth_completed_` for the
  same reason.
- `auth_completed_` is reset on disconnect as a safety.
- Subscribe guard: reject `on_subscribe` calls for characteristics that
  advertise neither `NOTIFY` nor `INDICATE`. Previously the CCCD write
  would fail silently and no data would ever arrive.
- Indicate support: CCCD value is now chosen from the characteristic
  properties (0x0001 notify, 0x0002 indicate, 0x0003 both) instead of
  always writing 0x0001. Notify log line distinguishes Notify vs
  Indicate events.

## v1.5.2 — 2026-04-12

- Fix BLE auth failure after reboot on ESP32-S3. The stricter BLE 5.0
  stack rejected `SEC_ENCRYPT_MITM` on bonds that had originally been
  created via Just Works (e.g. OneBlade QP4530). The bridge now checks
  the stored bond list and uses `SEC_ENCRYPT` for known bonds,
  reserving `SEC_ENCRYPT_MITM` for fresh pairings.

## v1.5.1 — 2026-04-07

- Rename `device_id` to `bridge_id` in config and heartbeat/info events
  to align with the multi-device setup model. Backwards-compatible
  YAML: both keys are accepted.

## v1.5.0 — 2026-03-18

- Move BLE encryption params from YAML to C++ so pairing is driven by
  the component itself.
- Fix CCCD handle discovery to use the ESP-IDF API directly
  (`esp_ble_gattc_get_descr_by_char_handle`) instead of ESPHome's
  descriptor cache, which could be empty after service discovery.

## v1.4.0 — 2026-03-10

- Fire error events from `on_read_characteristic` when a read fails or
  the characteristic is not found (`not_found`, `not_connected`,
  `gatt_err_*`). HA can now resolve the pending read immediately
  instead of waiting for the timeout.

## v1.3.1 — 2026-03-09

- Auto-clear stale BLE bond after OTA or re-flash. Detects rapid
  disconnects without successful auth and removes the bond so the next
  connection starts fresh pairing.

## v1.3.0 — 2026-03-09

- Heartbeat-based `ready` re-fire when BLE is connected but no
  subscriptions are active (e.g. after OTA reboot, when the initial
  ready event is lost before the HA API stream is up). Self-terminates
  once any subscription is registered.

## v1.2.0 — 2026-03-08

- Re-apply SMP params right before pairing (in `GATTC_OPEN_EVT`) so
  Numeric Comparison is advertised correctly on reconnect.
- Auto-confirm Numeric Comparison requests in the GAP event handler so
  pairing works unattended on models that report DisplayYesNo.

## v1.1.0 — 2026-03-08

- Initial ESP32 Bridge release.
- BLE client for Philips shavers (S7000/S8000/S9000/XP9000 series) and
  OneBlade groomers (QP4000).
- Read, write, subscribe/unsubscribe via ESPHome service calls.
- Status events: `connected`, `ready`, `disconnected`, `heartbeat`,
  `auth_failed`.
- `connected` binary sensor for device presence.
- `ble_get_info` diagnostic service for runtime stats.
- Component version reporting in heartbeat and ready events.
