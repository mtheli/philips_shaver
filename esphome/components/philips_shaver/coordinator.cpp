#include "coordinator.h"
#include "bridge.h"

#include "esphome/core/log.h"
#include "esphome/core/helpers.h"
// ESPHome 2026.5 moved the heap-allocating helpers (format_hex, ...) to
// alloc_helpers.h; helpers.h stops re-exporting them in 2026.11.
#if __has_include("esphome/core/alloc_helpers.h")
#include "esphome/core/alloc_helpers.h"
#endif
#include "esphome/core/version.h"

#include <esp_system.h>
#include "sdkconfig.h"
#include "soc/soc_caps.h"

namespace espbt = esphome::esp32_ble_tracker;

namespace esphome {
namespace philips_shaver {

static const char *const TAG = "philips_shaver.coord";

static espbt::ESPBTUUID parse_uuid(const std::string &uuid_str) {
  if (uuid_str.length() <= 8) {
    uint16_t uuid16 = std::stoul(uuid_str, nullptr, 16);
    return espbt::ESPBTUUID::from_uint16(uuid16);
  }
  return espbt::ESPBTUUID::from_raw(uuid_str);
}

// Whether Bluedroid hands address resolution to a resolving list in the
// controller. It does on every chip but the original ESP32 (ESP-IDF 5.1+ hides
// the Kconfig option there); -DCONFIG_BT_BLE_RPA_SUPPORTED=0 moves it back to
// the host, as on the original ESP32.
#if defined(CONFIG_BT_BLE_RPA_SUPPORTED)
#define SHAVER_CONTROLLER_RPA_LIST CONFIG_BT_BLE_RPA_SUPPORTED
#elif defined(SOC_BLE_DEVICE_PRIVACY_SUPPORTED) && SOC_BLE_DEVICE_PRIVACY_SUPPORTED
#define SHAVER_CONTROLLER_RPA_LIST 1
#else
#define SHAVER_CONTROLLER_RPA_LIST 0
#endif

// "host": the host resolves rotating peer addresses and connects to the
// current one. "ctrl": the controller resolves them, which it only does with
// local privacy on — a device bonded under a rotating address would not
// reconnect. "ctrl_priv": local privacy is on.
static const char *address_resolution_mode() {
#if SHAVER_CONTROLLER_RPA_LIST
  esp_bd_addr_t own_addr;
  uint8_t own_type = BLE_ADDR_TYPE_PUBLIC;
  if (esp_ble_gap_get_local_used_addr(own_addr, &own_type) == ESP_OK &&
      own_type != BLE_ADDR_TYPE_PUBLIC)
    return "ctrl_priv";
  return "ctrl";
#else
  return "host";
#endif
}

static bool parse_mac_to_bda(const std::string &mac, uint8_t out[6]) {
  if (mac.length() != 17)
    return false;
  auto hex_nibble = [](char c) -> int {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
  };
  for (int i = 0; i < 6; i++) {
    int hi_pos = i * 3;
    int lo_pos = hi_pos + 1;
    if (i < 5 && mac[hi_pos + 2] != ':')
      return false;
    int h = hex_nibble(mac[hi_pos]);
    int l = hex_nibble(mac[lo_pos]);
    if (h < 0 || l < 0)
      return false;
    out[i] = (uint8_t)((h << 4) | l);
  }
  return true;
}

void ShaverCoordinator::emit_(const std::string &event_type,
                               const std::map<std::string, std::string> &data) {
  if (this->bridge_ != nullptr)
    this->bridge_->fire_event(event_type, data);
}

std::string ShaverCoordinator::get_remote_mac() const {
  if (this->parent_ == nullptr)
    return "";
  char mac[18];
  auto *bda = this->parent_->get_remote_bda();
  snprintf(mac, sizeof(mac), "%02X:%02X:%02X:%02X:%02X:%02X",
           bda[0], bda[1], bda[2], bda[3], bda[4], bda[5]);
  return std::string(mac);
}

void ShaverCoordinator::log_conn_params_if_changed_() {
  if (this->parent_ == nullptr || !this->connected_)
    return;
  esp_gap_conn_params_t p;
  if (esp_ble_get_current_conn_params(this->parent_->get_remote_bda(), &p) !=
      ESP_OK)
    return;
  if (p.interval == this->last_conn_interval_units_)
    return;
  this->last_conn_interval_units_ = p.interval;
  ESP_LOGI(this->log_tag_.c_str(),
           "Conn params now: interval=%u ms latency=%u timeout=%u ms",
           (unsigned) (p.interval * 125 / 100), (unsigned) p.latency,
           (unsigned) (p.timeout * 10));
}

void ShaverCoordinator::maybe_boost_conn_params_() {
  if (this->parent_ == nullptr || !this->connected_)
    return;
  if (this->pending_calls_.size() < BOOST_QUEUE_DEPTH)
    return;
  uint32_t now = millis();
  if (this->last_boost_request_ms_ != 0 &&
      (now - this->last_boost_request_ms_) < BOOST_COOLDOWN_MS)
    return;
  esp_gap_conn_params_t current;
  if (esp_ble_get_current_conn_params(this->parent_->get_remote_bda(),
                                      &current) != ESP_OK)
    return;
  // Fresh connections (35 ms) and motor-on links (15 ms) are already
  // fast; only the idle power-save profile (245 ms + latency 1) needs
  // the boost.
  if (current.interval <= BOOST_INTERVAL_MAX_UNITS && current.latency == 0)
    return;

  esp_ble_conn_update_params_t params = {};
  memcpy(params.bda, this->parent_->get_remote_bda(), sizeof(params.bda));
  params.min_int = BOOST_INTERVAL_MIN_UNITS;
  params.max_int = BOOST_INTERVAL_MAX_UNITS;
  params.latency = 0;
  params.timeout = current.timeout;

  this->last_boost_request_ms_ = now;
  auto status = esp_ble_gap_update_conn_params(&params);
  if (status == ESP_OK) {
    ESP_LOGI(this->log_tag_.c_str(),
             "Requesting conn-param boost %u ms/lat %u -> %u-%u ms/lat 0 "
             "(%u call(s) queued)",
             (unsigned) (current.interval * 125 / 100),
             (unsigned) current.latency,
             (unsigned) (BOOST_INTERVAL_MIN_UNITS * 125 / 100),
             (unsigned) (BOOST_INTERVAL_MAX_UNITS * 125 / 100),
             (unsigned) this->pending_calls_.size());
  } else {
    ESP_LOGW(this->log_tag_.c_str(), "Conn-param boost request failed: %d",
             status);
  }
}

void ShaverCoordinator::apply_smp_params_() {
  // --- BLE Security (SMP) configuration ---
  //
  // The Philips shaver requires LE Secure Connections for pairing.
  // ESPHome's default pair() uses ESP_BLE_SEC_ENCRYPT (level 1) which the
  // shaver rejects with disconnect reason 0x13 ("Remote User Terminated").
  //
  // These parameters were derived from a btmon capture of a successful
  // pairing on a Linux host:
  //   Host  → Shaver:  io=DisplayYesNo(0x01), auth=0x2D (Bond+MITM+SC+CT2)
  //   Shaver → Host:   io=NoInputNoOutput(0x03), auth=0x09 (Bond+SC)
  //   Result: LE SC "Just Works" pairing (ECDH key exchange, no PIN)
  //
  // esp_ble_set_encryption(ENCRYPT_MITM) is called in SEARCH_CMPL_EVT
  // to initiate pairing using these params.
  //
  // Note: io_cap must be DisplayYesNo to enable Numeric Comparison (NC)
  // pairing when the shaver also reports DisplayYesNo (e.g. XP9400).
  // Without NC, auth completes without MITM, causing INSUF_AUTHENTICATION
  // (status 5) on models that require authenticated encryption.
  // NC requests are auto-confirmed via gap_event_handler().
  // Models with NoInputNoOutput (e.g. XP9201) still use Just Works.
  uint8_t auth_req = 0x2D;  // Bond(1) | MITM(4) | SC(8) | CT2(0x20)
  esp_ble_io_cap_t io_cap = ESP_IO_CAP_IO;  // DisplayYesNo → enables NC when needed
  uint8_t key_size = 16;
  uint8_t init_key = ESP_BLE_ENC_KEY_MASK | ESP_BLE_ID_KEY_MASK;
  uint8_t rsp_key = ESP_BLE_ENC_KEY_MASK | ESP_BLE_ID_KEY_MASK;

  esp_ble_gap_set_security_param(ESP_BLE_SM_AUTHEN_REQ_MODE, &auth_req,
                                  sizeof(auth_req));
  esp_ble_gap_set_security_param(ESP_BLE_SM_IOCAP_MODE, &io_cap, sizeof(io_cap));
  esp_ble_gap_set_security_param(ESP_BLE_SM_MAX_KEY_SIZE, &key_size,
                                  sizeof(key_size));
  esp_ble_gap_set_security_param(ESP_BLE_SM_SET_INIT_KEY, &init_key,
                                  sizeof(init_key));
  esp_ble_gap_set_security_param(ESP_BLE_SM_SET_RSP_KEY, &rsp_key,
                                  sizeof(rsp_key));
  ESP_LOGI(this->log_tag_.c_str(),
           "SMP security params applied (io_cap=DisplayYesNo, auth=0x2D)");
}

void ShaverCoordinator::on_loop(uint32_t now) {
  // ATT watchdog: an in-flight operation whose completion event never
  // arrives (Bluedroid response loss, event consumed by another dispatch
  // branch, …) would otherwise hold the ATT slot forever — and since
  // v1.10.0 defers concurrent reads/writes behind that slot, the queue
  // would wedge until disconnect. One net for all tracked ops: force-
  // clear every marker after ATT_WATCHDOG_MS without progress, resolve
  // a stuck read towards HA, fall back to ready for a stuck probe, and
  // keep the queue draining.
  if (this->att_busy_() && this->att_last_progress_ms_ != 0 &&
      (now - this->att_last_progress_ms_) > ATT_WATCHDOG_MS) {
    ESP_LOGW(this->log_tag_.c_str(),
             "ATT op got no response in %us (read=0x%04X probe=0x%04X "
             "write=0x%04X reg=%u cccd=%u) — clearing, draining %u queued "
             "call(s)",
             (unsigned) (ATT_WATCHDOG_MS / 1000), this->pending_handle_,
             this->probe_handle_, this->write_handle_,
             (unsigned) this->reg_notify_pending_,
             (unsigned) this->pending_cccd_writes_,
             (unsigned) this->pending_calls_.size());
    if (this->pending_handle_ != 0) {
      this->emit_(EVENT_DATA,
                  {
                      {"uuid", this->pending_char_uuid_},
                      {"payload", ""},
                      {"error", "read_timeout"},
                      {"mac", this->get_remote_mac()},
                  });
    }
    bool probe_stuck = this->probe_handle_ != 0;
    this->pending_handle_ = 0;
    this->write_handle_ = 0;
    this->probe_handle_ = 0;
    this->reg_notify_pending_ = 0;
    this->pending_cccd_writes_ = 0;
    this->att_last_progress_ms_ = 0;
    if (probe_stuck) {
      // The probe gates "ready" — without this fallback a lost probe
      // response wedges the connection permanently (reads defer, ready
      // never fires, subscriptions never restore).
      ESP_LOGW(this->log_tag_.c_str(),
               "Encryption probe never resolved — firing ready as fallback");
      this->retry_read_after_auth_ = false;
      this->start_post_auth_setup_();
    }
    this->drain_pending_calls_();
  }

  // Re-enable BLE client after auth failure backoff expires
  if (this->backoff_until_ms_ != 0 && now >= this->backoff_until_ms_) {
    ESP_LOGI(this->log_tag_.c_str(),
             "Auth backoff expired — re-enabling BLE connection");
    this->backoff_until_ms_ = 0;
    this->auth_fail_count_ = 0;
    if (this->set_enabled_cb_)
      this->set_enabled_cb_(true);
  }

  // Sample the scan mode for as long as a discovery window is open. Cheap
  // (a member read), and it is the only way to tell a window that opened
  // late from one that never opened at all — see scanner_ever_active_.
  if (!this->scanner_ever_active_ &&
      (this->pair_mode_active_ || this->scan_mode_active_)) {
    auto *tracker = espbt::global_esp32_ble_tracker;
    if (tracker != nullptr && tracker->get_scan_active())
      this->scanner_ever_active_ = true;
  }

  // Pair-mode timeout — disarm and emit pair_timeout. Mode B only; in
  // Mode A pair_mode_active_ is never set so this branch is dead.
  if (this->pair_mode_active_ && this->pair_mode_until_ms_ != 0 &&
      now >= this->pair_mode_until_ms_) {
    ESP_LOGW(this->log_tag_.c_str(),
             "Pair-mode timeout — no shaver found in window");
    this->pair_mode_active_ = false;
    this->pair_mode_until_ms_ = 0;
    this->target_mac_.clear();
    if (!this->scanner_ever_active_)
      this->warn_scanner_stayed_passive_("Pair-mode");
    // Carry the scanner state so Home Assistant can tell "no shaver answered"
    // apart from "we were scanning passively and could never have seen one".
    this->emit_(EVENT_STATUS,
                {
                    {"status", "pair_timeout"},
                    {"scanner_passive",
                     this->scanner_ever_active_ ? "false" : "true"},
                    {"version", PHILIPS_SHAVER_VERSION},
                });
    this->end_discovery_window_();
  }

  // Scan-mode timeout — emit scan_complete + count.
  if (this->scan_mode_active_ && this->scan_mode_until_ms_ != 0 &&
      now >= this->scan_mode_until_ms_) {
    char count_str[8];
    snprintf(count_str, sizeof(count_str), "%d",
             (int) this->scan_results_seen_.size());
    bool found_nothing = this->scan_results_seen_.empty();
    ESP_LOGI(this->log_tag_.c_str(),
             "Scan complete — %s unique result(s)", count_str);
    this->scan_mode_active_ = false;
    this->scan_mode_until_ms_ = 0;
    // An empty result on a passive scanner says nothing about what is in
    // range — explain that rather than let it read as "no shaver nearby".
    if (found_nothing && !this->scanner_ever_active_)
      this->warn_scanner_stayed_passive_("Scan-mode");
    this->emit_(EVENT_STATUS,
                {
                    {"status", "scan_complete"},
                    {"count", std::string(count_str)},
                    {"version", PHILIPS_SHAVER_VERSION},
                });
    this->scan_results_seen_.clear();
    if (!this->pair_mode_active_)
      this->end_discovery_window_();
  }

  // Unpair drain — fire `unpaired` after the BLE stack settled.
  if (this->unpair_drain_until_ms_ != 0 &&
      now >= this->unpair_drain_until_ms_) {
    this->unpair_drain_until_ms_ = 0;
    ESP_LOGI(this->log_tag_.c_str(), "Unpair drain complete");
    this->emit_(EVENT_STATUS,
                {
                    {"status", "unpaired"},
                    {"version", PHILIPS_SHAVER_VERSION},
                });
  }
}

bool ShaverCoordinator::has_bond_() const {
  if (this->parent_ == nullptr)
    return false;
  int total = esp_ble_get_bond_device_num();
  if (total <= 0)
    return false;
  std::vector<esp_ble_bond_dev_t> list(total);
  if (esp_ble_get_bond_device_list(&total, list.data()) != ESP_OK)
    return false;
  for (int i = 0; i < total; i++) {
    if (memcmp(list[i].bd_addr, this->parent_->get_remote_bda(), 6) == 0)
      return true;
  }
  return false;
}

void ShaverCoordinator::end_discovery_window_() {
  if (this->identity_address_.empty() && this->set_enabled_cb_)
    this->set_enabled_cb_(false);
}

void ShaverCoordinator::check_stale_bond_(uint8_t reason, uint32_t duration_ms) {
  // Pairing anew only works once the shaver has dropped its half of the bond,
  // so a bond deleted by mistake means a Bluetooth reset on the shaver. A link
  // that was lost says nothing about the keys.
  const bool link_lost = reason == ESP_GATT_CONN_TIMEOUT ||
                         reason == ESP_GATT_CONN_FAIL_ESTABLISH;
  if (this->auth_failed_on_link_) {
    this->rapid_disconnect_count_ = 0;
    // A shaver that refuses a new pairing still holds its half of the bond.
    // The bridge's half may only be missing in the stack's memory (ESP-IDF
    // 5.5.6 and 6.1.1), and then works again after a restart.
    if (!this->key_rejected_on_link_ || link_lost)
      return;
    if (!this->has_bond_()) {
      if (!this->pair_mode_active_)  // where the bridge may have removed it
        ESP_LOGW(this->log_tag_.c_str(),
                 "ESP-IDF removed the bond, pairing anew on the next "
                 "connection");
      return;
    }
    this->rejected_links_++;
    if (this->rejected_links_ < MAX_REJECTED_LINKS) {
      ESP_LOGW(this->log_tag_.c_str(),
               "Keeping the bond, trying again on the next connection");
      return;
    }
    ESP_LOGW(this->log_tag_.c_str(),
             "Encryption failed on %u connections in a row — removing the "
             "bond to pair anew", (unsigned) this->rejected_links_);
  } else {
    if (this->auth_completed_ || duration_ms > RAPID_DISCONNECT_THRESHOLD_MS) {
      this->rapid_disconnect_count_ = 0;
      return;
    }
    // A bond that worked since the start is not stale.
    if (link_lost || this->auth_ok_seen_)
      return;
    this->rapid_disconnect_count_++;
    ESP_LOGD(this->log_tag_.c_str(),
             "Rapid disconnect without auth after %ums (%d/%d), reason=0x%02X",
             (unsigned) duration_ms, this->rapid_disconnect_count_,
             MAX_RAPID_DISCONNECTS, reason);
    if (this->rapid_disconnect_count_ < MAX_RAPID_DISCONNECTS)
      return;
    ESP_LOGW(this->log_tag_.c_str(),
             "Detected %d rapid disconnects without auth — clearing stale "
             "bond for fresh pairing", this->rapid_disconnect_count_);
  }
  esp_ble_remove_bond_device(this->parent_->get_remote_bda());
  this->rapid_disconnect_count_ = 0;
  this->rejected_links_ = 0;
}

std::map<std::string, std::string> ShaverCoordinator::collect_info_data() {
  char subs_str[8];
  snprintf(subs_str, sizeof(subs_str), "%u",
           (unsigned) this->notify_map_.size());

  char throttle_str[16];
  snprintf(throttle_str, sizeof(throttle_str), "%u",
           (unsigned) this->notify_throttle_ms_);

  // Check if shaver MAC is in the bonded device list
  std::string paired = "false";
  if (this->parent_ != nullptr) {
    int bond_num = esp_ble_get_bond_device_num();
    if (bond_num > 0) {
      auto *bond_list = new esp_ble_bond_dev_t[bond_num];
      esp_ble_get_bond_device_list(&bond_num, bond_list);
      auto *bda = this->parent_->get_remote_bda();
      for (int i = 0; i < bond_num; i++) {
        if (memcmp(bond_list[i].bd_addr, bda, 6) == 0) {
          paired = "true";
          break;
        }
      }
      delete[] bond_list;
    }
  }

  std::map<std::string, std::string> data = {
      {"version", PHILIPS_SHAVER_VERSION},
      {"ble_connected", this->connected_ ? "true" : "false"},
      {"mac", this->get_remote_mac()},
      {"subscriptions", std::string(subs_str)},
      {"notify_throttle_ms", std::string(throttle_str)},
      {"paired", paired},
      {"mode", this->mode_},
      {"identity_source", this->identity_source_},
      {"pair_capable",
       (this->mode_ == MODE_STANDALONE
        && this->identity_source_ == IDENTITY_SOURCE_NONE)
           ? "true"
           : "false"},
  };
  if (!this->identity_address_.empty()) {
    data["identity_address"] = this->identity_address_;
  }
  if (!this->remote_name_.empty()) {
    data["ble_name"] = this->remote_name_;
  }

  // Build environment of the running firmware. The same bridge version
  // behaves differently depending on the underlying stack (Bluedroid fixes
  // ship via ESP-IDF), so surface both for support/diagnostics.
  data["esphome_version"] = ESPHOME_VERSION;
  data["idf_version"] = esp_get_idf_version();
  data["chip"] = CONFIG_IDF_TARGET;
  data["addr_res"] = address_resolution_mode();
#ifdef USE_ESP32_BLE_BLUEDROID_BOND_KEYS
  // ESPHome 2026.11+ links a workaround for the ESP-IDF bond loss
  // (esp-idf#19286, esphome#22559), but only with the native ESP-IDF
  // toolchain and not on Windows. The IDF version alone cannot tell.
  data["bond_keys_fix"] = "true";
#endif

  return data;
}

void ShaverCoordinator::on_gattc_event(esp_gattc_cb_event_t event,
                                        esp_gatt_if_t gattc_if,
                                        esp_ble_gattc_cb_param_t *param) {
  if (this->parent_ == nullptr)
    return;

  switch (event) {
    case ESP_GATTC_CONNECT_EVT: {
      if (memcmp(param->connect.remote_bda,
                 this->parent_->get_remote_bda(), 6) != 0)
        break;
      // Initial link parameters (central's defaults). Sizes the fast-interval
      // window the post-connect read batch races against — the peripheral
      // typically requests power-save parameters a few seconds in (logged
      // via ESP_GAP_BLE_UPDATE_CONN_PARAMS_EVT).
      ESP_LOGI(this->log_tag_.c_str(),
               "Conn params initial: interval=%u ms latency=%u timeout=%u ms",
               (unsigned) (param->connect.conn_params.interval * 125 / 100),
               (unsigned) param->connect.conn_params.latency,
               (unsigned) (param->connect.conn_params.timeout * 10));
      this->last_conn_interval_units_ = param->connect.conn_params.interval;
      break;
    }

    case ESP_GATTC_OPEN_EVT: {
      if (param->open.status == ESP_GATT_OK) {
        // Apply SMP params now, before service discovery and pairing.
        // Must happen here because BLEClientBase triggers on_connect (→ pair())
        // in SEARCH_CMPL_EVT before our node handler runs.
        this->apply_smp_params_();
        this->auth_completed_ = false;
        this->auth_failed_on_link_ = false;
        this->key_rejected_on_link_ = false;
        this->connect_time_ms_ = millis();
        ESP_LOGI(this->log_tag_.c_str(), "Connected to shaver (%s)",
                 this->get_remote_mac().c_str());
        this->connected_ = true;
        if (this->bridge_ != nullptr)
          this->bridge_->publish_connected(true);
        this->emit_(EVENT_STATUS,
                    {
                        {"status", "connected"},
                        {"mac", this->get_remote_mac()},
                    });
      } else {
        ESP_LOGW(this->log_tag_.c_str(), "Connection failed, status=%d",
                 param->open.status);
      }
      break;
    }

    case ESP_GATTC_DISCONNECT_EVT: {
      this->check_stale_bond_(param->disconnect.reason,
                              millis() - this->connect_time_ms_);
      this->auth_failed_on_link_ = false;
      this->key_rejected_on_link_ = false;

      ESP_LOGW(this->log_tag_.c_str(),
               "Disconnected from shaver (reason=0x%02X). "
               "%d subscription(s) will be restored on reconnect.",
               param->disconnect.reason,
               this->desired_subscriptions_.size());
      this->connected_ = false;
      this->services_discovered_ = false;
      this->auth_completed_ = false;
      this->encryption_requested_ = false;
      this->retry_read_after_auth_ = false;
      this->probe_handle_ = 0;
      this->ready_fired_ = false;
      // Drop any queued reads/subscribes — they were addressed at this
      // (now-broken) connection. HA's coordinator will re-issue them
      // after the next ready event.
      if (!this->pending_calls_.empty()) {
        ESP_LOGD(this->log_tag_.c_str(),
                 "Discarding %u queued call(s) on disconnect",
                 (unsigned) this->pending_calls_.size());
        this->pending_calls_.clear();
      }
      if (this->bridge_ != nullptr)
        this->bridge_->publish_connected(false);
      this->pending_handle_ = 0;
      this->write_handle_ = 0;
      this->pending_cccd_writes_ = 0;
      this->reg_notify_pending_ = 0;
      this->att_last_progress_ms_ = 0;
      this->last_boost_request_ms_ = 0;
      this->name_handle_ = 0;
      // Clear handle-based maps (handles are invalid after disconnect)
      // but keep desired_subscriptions_ for auto-resubscribe
      this->notify_map_.clear();
      this->cccd_map_.clear();
      this->char_props_map_.clear();
      this->last_notify_ms_.clear();
      char reason_str[5];
      snprintf(reason_str, sizeof(reason_str), "0x%02X",
               param->disconnect.reason);
      this->emit_(EVENT_STATUS,
                  {
                      {"status", "disconnected"},
                      {"mac", this->get_remote_mac()},
                      {"reason", reason_str},
                  });
      break;
    }

    case ESP_GATTC_SEARCH_CMPL_EVT: {
      ESP_LOGI(this->log_tag_.c_str(), "Service discovery complete");
      this->services_discovered_ = true;

      // Read GAP Device Name (0x2A00) for display in HA config flow
      if (this->remote_name_.empty()) {
        auto gap_svc = espbt::ESPBTUUID::from_uint16(0x1800);
        auto name_chr = espbt::ESPBTUUID::from_uint16(0x2A00);
        auto *chr = this->parent_->get_characteristic(gap_svc, name_chr);
        if (chr) {
          this->name_handle_ = chr->handle;
          auto status = esp_ble_gattc_read_char(
              this->parent_->get_gattc_if(),
              this->parent_->get_conn_id(), chr->handle,
              ESP_GATT_AUTH_REQ_NONE);
          if (status != ESP_GATT_OK) {
            ESP_LOGD(this->log_tag_.c_str(),
                     "Failed to initiate device name read: %d", status);
            this->name_handle_ = 0;
          }
        }
      }

      // Lazy encryption: instead of proactively calling
      // esp_ble_set_encryption() (which on cache-hit reconnects can race
      // BTM rehydrate → reason=97 → bond cleared, see Issue #6), issue a
      // probe read on a Philips proprietary characteristic that requires
      // auth. The READ_CHAR_EVT handler then either confirms the
      // connection is encrypted (status OK) or triggers SMP via
      // INSUF_AUTH/INSUF_ENCR.
      auto philips_svc = espbt::ESPBTUUID::from_raw(
          "8d560100-3cb9-4387-a7e8-b79d826a7025");
      auto probe_chr = espbt::ESPBTUUID::from_raw(
          "8d560117-3cb9-4387-a7e8-b79d826a7025");
      auto *chr = this->parent_->get_characteristic(philips_svc, probe_chr);
      if (chr) {
        this->probe_handle_ = chr->handle;
        auto status = esp_ble_gattc_read_char(
            this->parent_->get_gattc_if(),
            this->parent_->get_conn_id(), chr->handle,
            ESP_GATT_AUTH_REQ_NONE);
        if (status != ESP_GATT_OK) {
          ESP_LOGD(this->log_tag_.c_str(),
                   "Probe read request failed, status=%d", status);
          this->probe_handle_ = 0;
        } else {
          this->att_progress_();
          ESP_LOGD(this->log_tag_.c_str(),
                   "Probe read issued for handle 0x%04X — waiting on result",
                   chr->handle);
        }
      }

      if (this->probe_handle_ == 0) {
        // Fallback for unknown models without the probe char: keep the
        // legacy proactive-encrypt path. SEC_ENCRYPT (no MITM) for
        // bonded devices preserves the v1.5.2 fix; SEC_ENCRYPT_MITM
        // for fresh pairing.
        bool already_bonded = this->is_already_bonded_();
        this->encryption_requested_ = true;
        if (already_bonded) {
          ESP_LOGI(this->log_tag_.c_str(),
                   "No probe char — proactively re-encrypting bonded device");
          esp_ble_set_encryption(this->parent_->get_remote_bda(),
                                  ESP_BLE_SEC_ENCRYPT);
        } else {
          ESP_LOGI(this->log_tag_.c_str(),
                   "No probe char and no bond — initiating LE SC pairing");
          esp_ble_set_encryption(this->parent_->get_remote_bda(),
                                  ESP_BLE_SEC_ENCRYPT_MITM);
        }
      }
      // "ready" + resubscribe are deferred to start_post_auth_setup_(),
      // called from probe-success in READ_CHAR_EVT or from
      // AUTH_CMPL_EVT.success on the fallback path.
      break;
    }

    case ESP_GATTC_READ_CHAR_EVT: {
      // Handle device name read (from GAP 0x2A00)
      if (this->name_handle_ != 0 && param->read.handle == this->name_handle_) {
        if (param->read.status == ESP_GATT_OK && param->read.value_len > 0) {
          this->remote_name_ = std::string(
              reinterpret_cast<const char *>(param->read.value),
              param->read.value_len);
          ESP_LOGI(this->log_tag_.c_str(), "Device name: %s",
                   this->remote_name_.c_str());
        } else {
          ESP_LOGD(this->log_tag_.c_str(),
                   "Device name read failed, status=%d", param->read.status);
        }
        this->name_handle_ = 0;
        break;
      }

      // Probe read dispatch (lazy-encrypt path)
      if (this->probe_handle_ != 0 &&
          param->read.handle == this->probe_handle_) {
        if (param->read.status == ESP_GATT_OK) {
          ESP_LOGI(this->log_tag_.c_str(),
                   "Probe OK — connection encrypted, ready");
          this->probe_handle_ = 0;
          this->retry_read_after_auth_ = false;
          this->start_post_auth_setup_();
        } else if (param->read.status == ESP_GATT_INSUF_AUTHENTICATION ||
                   param->read.status == ESP_GATT_INSUF_ENCRYPTION) {
          if (!this->encryption_requested_) {
            bool already_bonded = this->is_already_bonded_();
            ESP_LOGI(this->log_tag_.c_str(),
                     "Probe needs encryption (status=%d, %s) — initiating",
                     param->read.status,
                     already_bonded ? "bonded" : "fresh pair");
            this->encryption_requested_ = true;
            this->retry_read_after_auth_ = true;
            esp_ble_set_encryption(this->parent_->get_remote_bda(),
                already_bonded ? ESP_BLE_SEC_ENCRYPT
                               : ESP_BLE_SEC_ENCRYPT_MITM);
            // probe_handle_ stays set — retry happens in AUTH_CMPL.success
          } else {
            ESP_LOGW(this->log_tag_.c_str(),
                     "Probe still failing after encrypt (status=%d) — "
                     "firing ready as fallback",
                     param->read.status);
            this->probe_handle_ = 0;
            this->retry_read_after_auth_ = false;
            this->start_post_auth_setup_();
          }
        } else {
          ESP_LOGD(this->log_tag_.c_str(),
                   "Probe read returned status=%d — firing ready anyway",
                   param->read.status);
          this->probe_handle_ = 0;
          this->retry_read_after_auth_ = false;
          this->start_post_auth_setup_();
        }
        break;
      }

      // Stray-event guard: only events for the read we actually issued
      // may resolve the slot. After a watchdog force-clear, a late event
      // for the OLD read can arrive while a NEW read owns the slot —
      // without this check it would be misattributed (spurious
      // read_failed for the new uuid, and the new read's real response
      // dropped).
      if (this->pending_handle_ == 0 ||
          param->read.handle != this->pending_handle_) {
        ESP_LOGD(this->log_tag_.c_str(),
                 "Ignoring stray READ_CHAR_EVT (handle 0x%04X, status=%d, "
                 "pending 0x%04X)",
                 param->read.handle, param->read.status,
                 this->pending_handle_);
        break;
      }

      if (param->read.status != ESP_GATT_OK) {
        // Insufficient Authentication / Encryption on a HA-driven read:
        // initiate encryption (once) and report the read as failed — HA
        // retries on its next cycle over the then-encrypted link. Avoids
        // the proactive set_encryption() race with BTM rehydrate.
        if ((param->read.status == ESP_GATT_INSUF_AUTHENTICATION ||
             param->read.status == ESP_GATT_INSUF_ENCRYPTION) &&
            !this->encryption_requested_) {
          bool already_bonded = this->is_already_bonded_();
          ESP_LOGI(this->log_tag_.c_str(),
                   "Read requires encryption (status=%d) — initiating (%s)",
                   param->read.status,
                   already_bonded ? "bonded" : "fresh pair");
          this->encryption_requested_ = true;
          esp_ble_set_encryption(this->parent_->get_remote_bda(),
              already_bonded ? ESP_BLE_SEC_ENCRYPT
                             : ESP_BLE_SEC_ENCRYPT_MITM);
        }
        ESP_LOGW(this->log_tag_.c_str(), "Read failed for %s, status=%d",
                 this->pending_char_uuid_.c_str(), param->read.status);
        this->emit_(EVENT_DATA,
                    {
                        {"uuid", this->pending_char_uuid_},
                        {"payload", ""},
                        {"error", "read_failed"},
                        {"mac", this->get_remote_mac()},
                    });
        this->pending_handle_ = 0;
        this->att_progress_();
        this->drain_pending_calls_();
        break;
      }

      {
        std::string hex_payload =
            format_hex(param->read.value, param->read.value_len);

        ESP_LOGI(this->log_tag_.c_str(), "Read %s: %s (%d bytes)",
                 this->pending_char_uuid_.c_str(), hex_payload.c_str(),
                 param->read.value_len);
        this->log_conn_params_if_changed_();

        this->emit_(EVENT_DATA,
                    {
                        {"uuid", this->pending_char_uuid_},
                        {"payload", hex_payload},
                        {"mac", this->get_remote_mac()},
                    });

        this->pending_handle_ = 0;
        this->att_progress_();
        this->drain_pending_calls_();
      }
      break;
    }

    case ESP_GATTC_WRITE_CHAR_EVT: {
      if (param->write.status == ESP_GATT_OK) {
        ESP_LOGI(this->log_tag_.c_str(), "Write confirmed for handle 0x%04X",
                 param->write.handle);
      } else {
        ESP_LOGW(this->log_tag_.c_str(),
                 "Write FAILED for handle 0x%04X, status=%d",
                 param->write.handle, param->write.status);
      }
      if (this->write_handle_ != 0 &&
          param->write.handle == this->write_handle_) {
        this->write_handle_ = 0;
        this->att_progress_();
        this->drain_pending_calls_();
      }
      break;
    }

    case ESP_GATTC_REG_FOR_NOTIFY_EVT: {
      // One registration of the subscribe burst resolved (the counter was
      // incremented synchronously when register_for_notify was issued, so
      // reads stay deferred across the whole burst including the CCCD
      // writes that follow below).
      if (this->reg_notify_pending_ > 0)
        this->reg_notify_pending_--;
      this->att_progress_();
      if (param->reg_for_notify.status == ESP_GATT_OK) {
        ESP_LOGI(this->log_tag_.c_str(),
                 "Notify registered for handle 0x%04X",
                 param->reg_for_notify.handle);

        // Write CCCD with the right bit: 0x0001 notify, 0x0002 indicate, 0x0003 both.
        auto it = this->cccd_map_.find(param->reg_for_notify.handle);
        if (it != this->cccd_map_.end()) {
          uint16_t cccd_val = 0x0001;  // default: notify
          auto props_it = this->char_props_map_.find(param->reg_for_notify.handle);
          if (props_it != this->char_props_map_.end()) {
            bool has_notify = props_it->second & ESP_GATT_CHAR_PROP_BIT_NOTIFY;
            bool has_indicate =
                props_it->second & ESP_GATT_CHAR_PROP_BIT_INDICATE;
            if (has_indicate && has_notify)
              cccd_val = 0x0003;
            else if (has_indicate)
              cccd_val = 0x0002;
          }
          auto wr_status = esp_ble_gattc_write_char_descr(
              gattc_if, this->parent_->get_conn_id(), it->second,
              sizeof(cccd_val), (uint8_t *) &cccd_val,
              ESP_GATT_WRITE_TYPE_RSP, ESP_GATT_AUTH_REQ_NO_MITM);
          if (wr_status == ESP_OK) {
            this->pending_cccd_writes_++;
            this->att_progress_();
          }
          ESP_LOGI(this->log_tag_.c_str(),
                   "CCCD written for handle 0x%04X (descr 0x%04X, value 0x%04X)",
                   param->reg_for_notify.handle, it->second, cccd_val);
        }
      } else {
        ESP_LOGW(this->log_tag_.c_str(), "Notify registration failed, status=%d",
                 param->reg_for_notify.status);
      }
      // Burst may be over (last registration failed / carried no CCCD) —
      // let deferred reads resume; no-op while anything is still busy.
      this->drain_pending_calls_();
      break;
    }

    case ESP_GATTC_WRITE_DESCR_EVT: {
      // CCCD write completed (success or failure) — reads deferred behind
      // the subscribe burst may resume once the last write is done.
      if (this->pending_cccd_writes_ > 0) {
        this->pending_cccd_writes_--;
        this->att_progress_();
        this->drain_pending_calls_();
      }
      break;
    }

    case ESP_GATTC_NOTIFY_EVT: {
      auto it = this->notify_map_.find(param->notify.handle);
      if (it == this->notify_map_.end())
        break;

      // Throttle: max 1 event per NOTIFY_THROTTLE_MS per characteristic
      uint32_t now = millis();
      auto last_it = this->last_notify_ms_.find(param->notify.handle);
      if (last_it != this->last_notify_ms_.end() &&
          (now - last_it->second) < this->notify_throttle_ms_) {
        break;
      }
      this->last_notify_ms_[param->notify.handle] = now;
      this->log_conn_params_if_changed_();

      std::string hex_payload =
          format_hex(param->notify.value, param->notify.value_len);

      ESP_LOGD(this->log_tag_.c_str(), "%s %s: %s (%d bytes)",
               param->notify.is_notify ? "Notify" : "Indicate",
               it->second.c_str(), hex_payload.c_str(),
               param->notify.value_len);

      this->emit_(EVENT_DATA,
                  {
                      {"uuid", it->second},
                      {"payload", hex_payload},
                      {"mac", this->get_remote_mac()},
                  });
      break;
    }

    default:
      break;
  }
}

void ShaverCoordinator::on_gap_event(esp_gap_ble_cb_event_t event,
                                      esp_ble_gap_cb_param_t *param) {
  if (this->parent_ == nullptr)
    return;

  switch (event) {
    case ESP_GAP_BLE_UPDATE_CONN_PARAMS_EVT: {
      if (memcmp(param->update_conn_params.bda,
                 this->parent_->get_remote_bda(), 6) != 0)
        break;
      ESP_LOGI(this->log_tag_.c_str(),
               "Conn params updated: interval=%u ms latency=%u timeout=%u ms "
               "(status=%d)",
               (unsigned) (param->update_conn_params.conn_int * 125 / 100),
               (unsigned) param->update_conn_params.latency,
               (unsigned) (param->update_conn_params.timeout * 10),
               (int) param->update_conn_params.status);
      break;
    }

    case ESP_GAP_BLE_NC_REQ_EVT:
      ESP_LOGI(this->log_tag_.c_str(),
               "Numeric Comparison request — auto-confirming (passkey %06lu)",
               (unsigned long) param->ble_security.key_notif.passkey);
      esp_ble_confirm_reply(param->ble_security.key_notif.bd_addr, true);
      break;

    case ESP_GAP_BLE_AUTH_CMPL_EVT: {
      // Only handle events for our device (GAP events fire for all connections)
      if (memcmp(param->ble_security.auth_cmpl.bd_addr,
                 this->parent_->get_remote_bda(), 6) != 0) {
        break;
      }

      if (param->ble_security.auth_cmpl.success) {
        this->auth_completed_ = true;
        this->rapid_disconnect_count_ = 0;
        this->auth_fail_count_ = 0;
        this->auth_failed_on_link_ = false;
        this->key_rejected_on_link_ = false;
        this->rejected_links_ = 0;
        this->auth_ok_seen_ = true;
        // Mode B: emit pair_complete on the AUTH_CMPL that ends the
        // pair-mode window. The Worker has already persisted NVS +
        // updated identity_source by the time we get here (it runs
        // pre-forward inside its own gap_event_handler), so the values
        // we report below are post-persist.
        if (this->pair_mode_active_) {
          ESP_LOGI(this->log_tag_.c_str(),
                   "Pair complete — disarming pair-mode (identity_source=%s)",
                   this->identity_source_.c_str());
          this->pair_mode_active_ = false;
          this->pair_mode_until_ms_ = 0;
          this->target_mac_.clear();
          this->emit_(EVENT_STATUS,
                      {
                          {"status", "pair_complete"},
                          {"version", PHILIPS_SHAVER_VERSION},
                          {"mac", this->get_remote_mac()},
                          {"identity_address", this->identity_address_},
                          {"identity_source", this->identity_source_},
                          {"bonding", "bonded"},
                      });
        }
        if (this->retry_read_after_auth_ && this->probe_handle_ != 0) {
          // Path A: probe returned INSUF_AUTH, our explicit set_encryption()
          // triggered SMP, encryption is now up — retry the probe.
          this->retry_read_after_auth_ = false;
          this->att_progress_();
          ESP_LOGI(this->log_tag_.c_str(),
                   "Auth complete — retrying probe read on handle 0x%04X",
                   this->probe_handle_);
          auto status = esp_ble_gattc_read_char(
              this->parent_->get_gattc_if(),
              this->parent_->get_conn_id(),
              this->probe_handle_, ESP_GATT_AUTH_REQ_NONE);
          if (status != ESP_OK) {
            ESP_LOGW(this->log_tag_.c_str(),
                     "Probe retry failed (status=%d) — firing ready anyway",
                     status);
            this->probe_handle_ = 0;
            this->start_post_auth_setup_();
          }
          // Success path: READ_CHAR_EVT fires ready on probe-OK
        } else if (this->services_discovered_ && this->probe_handle_ == 0) {
          // Path B: SEARCH_CMPL already done and no probe pending — either
          // probe-char missing (fallback proactive encrypt) or probe already
          // resolved. Safe to fire ready (start_post_auth_setup_ is idempotent).
          this->start_post_auth_setup_();
        } else {
          // Path C: AUTH_CMPL fired before SEARCH_CMPL (Bluedroid auto-encrypt
          // common case) OR probe is in flight without retry flag. Don't fire
          // ready prematurely — the probe issued in/from SEARCH_CMPL will
          // emit ready when it resolves.
          ESP_LOGD(this->log_tag_.c_str(),
                   "Auth complete — deferring ready to probe-OK");
        }
        // Calls that queued while SMP was in flight can resume — no-op
        // if an op is busy or start_post_auth_setup_ already drained.
        this->drain_pending_calls_();
      } else {
        this->auth_fail_count_++;
        ESP_LOGW(this->log_tag_.c_str(),
                 "Auth failed (reason=%d, attempt %d/%d)",
                 param->ble_security.auth_cmpl.fail_reason,
                 this->auth_fail_count_, MAX_AUTH_FAILURES);
        // One failure may just be a weak link, so check_stale_bond_() decides
        // when the link ends. ESP-IDF 5.5.5 and older remove the bond anyway.
        this->auth_failed_on_link_ = true;
        if (param->ble_security.auth_cmpl.fail_reason == ESP_AUTH_SMP_ENC_FAIL)
          this->key_rejected_on_link_ = true;
        // A leftover bond must not block pairing on a slot without a shaver.
        if (this->pair_mode_active_ && this->identity_address_.empty())
          esp_ble_remove_bond_device(param->ble_security.auth_cmpl.bd_addr);

        if (this->auth_fail_count_ >= MAX_AUTH_FAILURES &&
            this->backoff_until_ms_ == 0) {
          uint32_t backoff_s = AUTH_BACKOFF_MS / 1000;
          ESP_LOGE(this->log_tag_.c_str(),
                   "%d consecutive auth failures — disabling BLE for %us. "
                   "Clear Bluetooth pairing on the shaver.",
                   this->auth_fail_count_, (unsigned) backoff_s);
          this->backoff_until_ms_ = millis() + AUTH_BACKOFF_MS;
          if (this->set_enabled_cb_)
            this->set_enabled_cb_(false);

          char fail_str[4], backoff_str[8];
          snprintf(fail_str, sizeof(fail_str), "%d", this->auth_fail_count_);
          snprintf(backoff_str, sizeof(backoff_str), "%u", (unsigned) backoff_s);
          this->emit_(EVENT_STATUS,
                      {
                          {"status", "auth_failed"},
                          {"mac", this->get_remote_mac()},
                          {"fail_count", std::string(fail_str)},
                          {"backoff_s", std::string(backoff_str)},
                      });
          // If we hit auth-fail-MAX during pair-mode, the shaver almost
          // certainly still has its half of the bond and is rejecting our
          // fresh-pair attempts. Disarm pair-mode immediately and surface
          // a specific pair_failed event — the user needs to clear BT on
          // the shaver before retrying. Without this we'd wait the full
          // 60 s pair-mode window only to time out with a misleading
          // "no shaver appeared" message.
          if (this->pair_mode_active_) {
            ESP_LOGE(this->log_tag_.c_str(),
                     "Pair-mode auth-fail-%d — disarming, emitting "
                     "pair_failed (shaver likely retains stale bond)",
                     this->auth_fail_count_);
            this->pair_mode_active_ = false;
            this->pair_mode_until_ms_ = 0;
            this->target_mac_.clear();
            this->emit_(EVENT_STATUS,
                        {
                            {"status", "pair_failed"},
                            {"reason", "auth_max_failures"},
                            {"mac", this->get_remote_mac()},
                            {"version", PHILIPS_SHAVER_VERSION},
                        });
          }
        }
        // Don't leave calls queued during the failed handshake stranded:
        // drained reads on the unencrypted link fail fast with
        // read_failed (encryption_requested_ prevents re-initiating), so
        // HA's futures resolve instead of timing out.
        this->drain_pending_calls_();
      }
      break;
    }

    default:
      break;
  }
}

void ShaverCoordinator::read_char(const std::string &service_uuid,
                                   const std::string &characteristic_uuid) {
  if (!this->connected_ || this->parent_ == nullptr) {
    ESP_LOGW(this->log_tag_.c_str(), "Cannot read: not connected");
    this->emit_(EVENT_DATA,
                {
                    {"uuid", characteristic_uuid},
                    {"payload", ""},
                    {"error", "not_connected"},
                    {"mac", this->get_remote_mac()},
                });
    return;
  }
  // Defer while service discovery hasn't completed or any ATT operation
  // is in flight (see att_busy_): only one ATT request may be outstanding
  // per connection, and Bluedroid has been observed to lose the response
  // of an operation racing another one (read vs. CCCD burst, live-
  // reproduced three times).
  if (!this->services_discovered_ || this->att_busy_()) {
    if (this->pending_calls_.size() >= MAX_PENDING_CALLS) {
      ESP_LOGW(this->log_tag_.c_str(),
               "Pending queue full — dropping read for %s",
               characteristic_uuid.c_str());
      this->emit_(EVENT_DATA,
                  {
                      {"uuid", characteristic_uuid},
                      {"payload", ""},
                      {"error", "queue_full"},
                      {"mac", this->get_remote_mac()},
                  });
      return;
    }
    const char *reason =
        !this->services_discovered_      ? "awaiting service discovery"
        : this->pending_handle_ != 0     ? "another read in flight"
        : this->probe_handle_ != 0       ? "encryption probe in flight"
        : this->write_handle_ != 0       ? "write in flight"
                                         : "subscription writes in flight";
    ESP_LOGD(this->log_tag_.c_str(), "Queueing read of %s (%s)",
             characteristic_uuid.c_str(), reason);
    this->pending_calls_.push_back(
        [this, service_uuid, characteristic_uuid]() {
          this->read_char(service_uuid, characteristic_uuid);
        });
    this->maybe_boost_conn_params_();
    return;
  }

  auto svc = parse_uuid(service_uuid);
  auto chr_uuid = parse_uuid(characteristic_uuid);

  auto *chr = this->parent_->get_characteristic(svc, chr_uuid);
  if (chr == nullptr) {
    ESP_LOGW(this->log_tag_.c_str(),
             "Characteristic %s not found in service %s",
             characteristic_uuid.c_str(), service_uuid.c_str());
    this->emit_(EVENT_DATA,
                {
                    {"uuid", characteristic_uuid},
                    {"payload", ""},
                    {"error", "not_found"},
                    {"mac", this->get_remote_mac()},
                });
    // Keep the chain alive when this call was popped from the queue —
    // drain_pending_calls_ guards against re-entrancy, so this is a
    // no-op while the drain loop is already running.
    this->drain_pending_calls_();
    return;
  }

  this->pending_handle_ = chr->handle;
  this->pending_char_uuid_ = characteristic_uuid;
  this->pending_service_uuid_ = service_uuid;
  this->att_progress_();

  ESP_LOGI(this->log_tag_.c_str(), "Reading %s (handle 0x%04X)...",
           characteristic_uuid.c_str(), chr->handle);

  auto status = esp_ble_gattc_read_char(
      this->parent_->get_gattc_if(), this->parent_->get_conn_id(),
      chr->handle, ESP_GATT_AUTH_REQ_NO_MITM);

  if (status != ESP_OK) {
    ESP_LOGW(this->log_tag_.c_str(), "Read request failed: %d", status);
    this->pending_handle_ = 0;
    char err_str[16];
    snprintf(err_str, sizeof(err_str), "gatt_err_%d", status);
    this->emit_(EVENT_DATA,
                {
                    {"uuid", characteristic_uuid},
                    {"payload", ""},
                    {"error", std::string(err_str)},
                    {"mac", this->get_remote_mac()},
                });
    this->drain_pending_calls_();
  }
}

void ShaverCoordinator::subscribe(const std::string &service_uuid,
                                   const std::string &characteristic_uuid) {
  if (!this->connected_ || this->parent_ == nullptr) {
    ESP_LOGW(this->log_tag_.c_str(), "Cannot subscribe: not connected");
    return;
  }
  // The CCCD write triggered by this subscription shares the ATT slot —
  // issued mid-read it can cost the read its response event.
  if (!this->services_discovered_ || this->att_busy_()) {
    if (this->pending_calls_.size() >= MAX_PENDING_CALLS) {
      ESP_LOGW(this->log_tag_.c_str(),
               "Pending queue full — dropping subscribe for %s",
               characteristic_uuid.c_str());
      return;
    }
    ESP_LOGD(this->log_tag_.c_str(),
             "Queueing subscribe of %s (%s)", characteristic_uuid.c_str(),
             !this->services_discovered_ ? "awaiting service discovery"
                                         : "ATT operation in flight");
    this->pending_calls_.push_back(
        [this, service_uuid, characteristic_uuid]() {
          this->subscribe(service_uuid, characteristic_uuid);
        });
    this->maybe_boost_conn_params_();
    return;
  }

  auto svc = parse_uuid(service_uuid);
  auto chr_uuid = parse_uuid(characteristic_uuid);

  auto *chr = this->parent_->get_characteristic(svc, chr_uuid);
  if (chr == nullptr) {
    ESP_LOGW(this->log_tag_.c_str(),
             "Characteristic %s not found in service %s",
             characteristic_uuid.c_str(), service_uuid.c_str());
    return;
  }

  // Skip chars that advertise neither NOTIFY nor INDICATE — CCCD write
  // would fail silently and no data would ever arrive.
  if (!(chr->properties & (ESP_GATT_CHAR_PROP_BIT_NOTIFY |
                            ESP_GATT_CHAR_PROP_BIT_INDICATE))) {
    ESP_LOGW(this->log_tag_.c_str(),
             "Characteristic %s has no NOTIFY/INDICATE property (props=0x%02X), skipping",
             characteristic_uuid.c_str(), chr->properties);
    return;
  }

  // Check if already subscribed (e.g., restored after reconnect)
  if (this->notify_map_.count(chr->handle)) {
    ESP_LOGD(this->log_tag_.c_str(),
             "Already subscribed to %s (handle 0x%04X), skipping",
             characteristic_uuid.c_str(), chr->handle);
    return;
  }

  uint16_t cccd_handle = this->find_cccd_handle_(chr->handle);
  this->cccd_map_[chr->handle] = cccd_handle;
  this->char_props_map_[chr->handle] = chr->properties;

  this->notify_map_[chr->handle] = characteristic_uuid;

  // Track for auto-resubscribe after reconnect
  auto pair = std::make_pair(service_uuid, characteristic_uuid);
  bool already_tracked = false;
  for (const auto &entry : this->desired_subscriptions_) {
    if (entry.first == service_uuid && entry.second == characteristic_uuid) {
      already_tracked = true;
      break;
    }
  }
  if (!already_tracked) {
    this->desired_subscriptions_.push_back(pair);
  }

  ESP_LOGI(this->log_tag_.c_str(),
           "Subscribing to %s (handle 0x%04X, cccd 0x%04X)...",
           characteristic_uuid.c_str(), chr->handle, cccd_handle);

  auto status = esp_ble_gattc_register_for_notify(
      this->parent_->get_gattc_if(), this->parent_->get_remote_bda(),
      chr->handle);

  if (status != ESP_OK) {
    ESP_LOGW(this->log_tag_.c_str(), "Subscribe failed: %d", status);
    this->notify_map_.erase(chr->handle);
    this->cccd_map_.erase(chr->handle);
    this->char_props_map_.erase(chr->handle);
  } else {
    // Arm the ATT gate synchronously: the REG_FOR_NOTIFY_EVT and the
    // CCCD write it triggers arrive asynchronously, and reads must not
    // interleave with that burst.
    this->reg_notify_pending_++;
    this->att_progress_();
  }
}

void ShaverCoordinator::unsubscribe(const std::string &service_uuid,
                                     const std::string &characteristic_uuid) {
  if (!this->connected_ || this->parent_ == nullptr) {
    ESP_LOGW(this->log_tag_.c_str(), "Cannot unsubscribe: not connected");
    return;
  }
  if (!this->services_discovered_) {
    if (this->pending_calls_.size() >= MAX_PENDING_CALLS) {
      ESP_LOGW(this->log_tag_.c_str(),
               "Pending queue full — dropping unsubscribe for %s",
               characteristic_uuid.c_str());
      return;
    }
    ESP_LOGD(this->log_tag_.c_str(),
             "Queueing unsubscribe of %s until service discovery completes",
             characteristic_uuid.c_str());
    this->pending_calls_.push_back(
        [this, service_uuid, characteristic_uuid]() {
          this->unsubscribe(service_uuid, characteristic_uuid);
        });
    return;
  }

  auto svc = parse_uuid(service_uuid);
  auto chr_uuid = parse_uuid(characteristic_uuid);

  auto *chr = this->parent_->get_characteristic(svc, chr_uuid);
  if (chr == nullptr) {
    ESP_LOGW(this->log_tag_.c_str(),
             "Characteristic %s not found in service %s",
             characteristic_uuid.c_str(), service_uuid.c_str());
    return;
  }

  // Remove from desired subscriptions
  for (auto it = this->desired_subscriptions_.begin();
       it != this->desired_subscriptions_.end(); ++it) {
    if (it->first == service_uuid && it->second == characteristic_uuid) {
      this->desired_subscriptions_.erase(it);
      break;
    }
  }

  ESP_LOGI(this->log_tag_.c_str(), "Unsubscribing from %s (handle 0x%04X)...",
           characteristic_uuid.c_str(), chr->handle);

  esp_ble_gattc_unregister_for_notify(this->parent_->get_gattc_if(),
                                       this->parent_->get_remote_bda(),
                                       chr->handle);

  this->notify_map_.erase(chr->handle);
}

void ShaverCoordinator::write_char(const std::string &service_uuid,
                                    const std::string &characteristic_uuid,
                                    const std::string &hex_data) {
  if (!this->connected_ || this->parent_ == nullptr) {
    ESP_LOGW(this->log_tag_.c_str(), "Cannot write: not connected");
    return;
  }
  // Writes share the single ATT slot with reads/probe/subscribe — a
  // write racing an in-flight read is the same Bluedroid response-loss
  // class observed live for CCCD descriptor writes.
  if (!this->services_discovered_ || this->att_busy_()) {
    if (this->pending_calls_.size() >= MAX_PENDING_CALLS) {
      ESP_LOGW(this->log_tag_.c_str(),
               "Pending queue full — dropping write for %s",
               characteristic_uuid.c_str());
      return;
    }
    ESP_LOGD(this->log_tag_.c_str(),
             "Queueing write of %s (%s)", characteristic_uuid.c_str(),
             !this->services_discovered_ ? "awaiting service discovery"
                                         : "ATT operation in flight");
    this->pending_calls_.push_back(
        [this, service_uuid, characteristic_uuid, hex_data]() {
          this->write_char(service_uuid, characteristic_uuid, hex_data);
        });
    this->maybe_boost_conn_params_();
    return;
  }

  auto svc = parse_uuid(service_uuid);
  auto chr_uuid = parse_uuid(characteristic_uuid);

  auto *chr = this->parent_->get_characteristic(svc, chr_uuid);
  if (chr == nullptr) {
    ESP_LOGW(this->log_tag_.c_str(),
             "Characteristic %s not found in service %s",
             characteristic_uuid.c_str(), service_uuid.c_str());
    return;
  }

  // Parse hex string to bytes
  std::vector<uint8_t> bytes;
  size_t count = hex_data.length() / 2;
  if (count == 0 || !parse_hex(hex_data, bytes, count)) {
    ESP_LOGW(this->log_tag_.c_str(), "Invalid hex data: %s", hex_data.c_str());
    return;
  }

  ESP_LOGI(this->log_tag_.c_str(),
           "Writing %s (handle 0x%04X): %s (%d bytes)",
           characteristic_uuid.c_str(), chr->handle, hex_data.c_str(),
           bytes.size());

  this->write_handle_ = chr->handle;
  this->att_progress_();

  auto status = esp_ble_gattc_write_char(
      this->parent_->get_gattc_if(), this->parent_->get_conn_id(),
      chr->handle, bytes.size(), bytes.data(),
      ESP_GATT_WRITE_TYPE_RSP, ESP_GATT_AUTH_REQ_NO_MITM);

  if (status != ESP_OK) {
    ESP_LOGW(this->log_tag_.c_str(), "Write request failed: %d", status);
    this->write_handle_ = 0;
    this->drain_pending_calls_();
  }
}

void ShaverCoordinator::set_throttle(uint32_t ms) {
  this->notify_throttle_ms_ = ms;
  ESP_LOGI(this->log_tag_.c_str(), "Notification throttle set to %u ms", (unsigned) ms);
}

uint16_t ShaverCoordinator::find_cccd_handle_(uint16_t char_handle) {
  // Query the ESP-IDF GATT table directly — synchronous RAM lookup,
  // bypasses ESPHome's potentially empty descriptor cache.
  uint16_t count = 1;
  esp_gattc_descr_elem_t result;
  memset(&result, 0, sizeof(result));
  esp_bt_uuid_t cccd_uuid;
  cccd_uuid.len = ESP_UUID_LEN_16;
  cccd_uuid.uuid.uuid16 = 0x2902;

  auto status = esp_ble_gattc_get_descr_by_char_handle(
      this->parent_->get_gattc_if(), this->parent_->get_conn_id(),
      char_handle, cccd_uuid, &result, &count);

  if (status == ESP_GATT_OK && count > 0) {
    ESP_LOGD(this->log_tag_.c_str(),
             "CCCD found via ESP-IDF API: handle 0x%04X for char 0x%04X",
             result.handle, char_handle);
    return result.handle;
  }

  // Fallback: handle + 1 (standard BLE layout)
  uint16_t fallback = char_handle + 1;
  ESP_LOGW(this->log_tag_.c_str(),
           "CCCD not found via API for char 0x%04X, using fallback 0x%04X",
           char_handle, fallback);
  return fallback;
}

void ShaverCoordinator::resubscribe_all_() {
  for (const auto &entry : this->desired_subscriptions_) {
    const auto &svc_uuid_str = entry.first;
    const auto &chr_uuid_str = entry.second;

    auto svc = parse_uuid(svc_uuid_str);
    auto chr_uuid = parse_uuid(chr_uuid_str);

    auto *chr = this->parent_->get_characteristic(svc, chr_uuid);
    if (chr == nullptr) {
      ESP_LOGW(this->log_tag_.c_str(),
               "Resubscribe: characteristic %s not found, skipping",
               chr_uuid_str.c_str());
      continue;
    }

    uint16_t cccd_handle = this->find_cccd_handle_(chr->handle);
    this->cccd_map_[chr->handle] = cccd_handle;
    this->char_props_map_[chr->handle] = chr->properties;
    this->notify_map_[chr->handle] = chr_uuid_str;

    auto status = esp_ble_gattc_register_for_notify(
        this->parent_->get_gattc_if(), this->parent_->get_remote_bda(),
        chr->handle);

    if (status == ESP_OK) {
      ESP_LOGI(this->log_tag_.c_str(),
               "Resubscribe: %s (handle 0x%04X, cccd 0x%04X)",
               chr_uuid_str.c_str(), chr->handle, cccd_handle);
      // Arm the ATT gate synchronously — the whole resubscribe burst
      // (REG_FOR_NOTIFY_EVTs + CCCD writes) resolves asynchronously,
      // and queued reads must stay deferred until it completes.
      this->reg_notify_pending_++;
      this->att_progress_();
    } else {
      ESP_LOGW(this->log_tag_.c_str(), "Resubscribe failed for %s: %d",
               chr_uuid_str.c_str(), status);
      this->notify_map_.erase(chr->handle);
      this->cccd_map_.erase(chr->handle);
    }
  }
}

bool ShaverCoordinator::is_already_bonded_() {
  if (this->parent_ == nullptr)
    return false;
  int bond_num = esp_ble_get_bond_device_num();
  if (bond_num <= 0)
    return false;
  auto *bond_list = new esp_ble_bond_dev_t[bond_num];
  esp_ble_get_bond_device_list(&bond_num, bond_list);
  bool found = false;
  for (int i = 0; i < bond_num; i++) {
    if (memcmp(bond_list[i].bd_addr, this->parent_->get_remote_bda(), 6) ==
        0) {
      found = true;
      break;
    }
  }
  delete[] bond_list;
  return found;
}

void ShaverCoordinator::fire_ready_event_() {
  this->emit_(EVENT_STATUS,
              {
                  {"status", "ready"},
                  {"mac", this->get_remote_mac()},
                  // "ready" also fires as a fallback on an unencrypted link.
                  {"auth_failed", this->auth_failed_on_link_ ? "true" : "false"},
                  {"version", PHILIPS_SHAVER_VERSION},
              });
}

void ShaverCoordinator::att_progress_() {
  this->att_last_progress_ms_ = millis();
}

void ShaverCoordinator::drain_pending_calls_() {
  if (this->draining_)
    return;  // re-entrant call from a synchronously-failing drained call
  this->draining_ = true;
  while (!this->pending_calls_.empty() && this->connected_ &&
         this->services_discovered_ && !this->att_busy_()) {
    auto next = std::move(this->pending_calls_.front());
    this->pending_calls_.pop_front();
    next();
    // If next() started an ATT op, att_busy_() ends the loop; if it
    // failed synchronously (not_found, gatt_err, …) the loop simply
    // continues with the following entry.
  }
  this->draining_ = false;
}

void ShaverCoordinator::start_post_auth_setup_() {
  if (this->ready_fired_) {
    ESP_LOGD(this->log_tag_.c_str(),
             "start_post_auth_setup_: ready already fired this connection");
    return;
  }
  this->ready_fired_ = true;
  this->fire_ready_event_();
  if (!this->desired_subscriptions_.empty()) {
    ESP_LOGI(this->log_tag_.c_str(),
             "Restoring %d notification subscription(s)...",
             this->desired_subscriptions_.size());
    this->resubscribe_all_();
  }
  // Drain HA service calls that arrived before service discovery
  // completed. HA's coordinator fires read/subscribe/write on
  // 'connected' (not 'ready'), so reads can land while we're still
  // probing. The drain loop stops as soon as one call occupies the ATT
  // slot — in particular, the resubscribe burst started above has
  // already armed the gate, so queued reads stay deferred until every
  // CCCD write is confirmed instead of racing the burst.
  if (!this->pending_calls_.empty()) {
    ESP_LOGI(this->log_tag_.c_str(),
             "Draining %u queued call(s) deferred until discovery",
             (unsigned) this->pending_calls_.size());
    this->drain_pending_calls_();
  }
}

// ── Mode B: pair-mode / scan / unpair / pair-mac ─────────────────────────────

void ShaverCoordinator::warn_scanner_stayed_passive_(const char *window) {
  // Home Assistant owns this setting whenever bluetooth_proxy is compiled in:
  // it pins the scanner per device and overrides the YAML scan_parameters at
  // runtime, so pointing the user at the YAML alone would be misleading.
  ESP_LOGW(this->log_tag_.c_str(),
           "%s ran its whole window with the BLE scanner PASSIVE — the "
           "shaver could not be discovered. Philips shaver handles send "
           "their service UUID only in the scan response, which a passive "
           "scan never requests. Set this device's Bluetooth scanning mode "
           "to Active in Home Assistant (Settings > Devices & Services > "
           "ESPHome > Configure); it overrides the esp32_ble_tracker "
           "scan_parameters at runtime.",
           window);
}

void ShaverCoordinator::set_pair_mode(bool enable, uint32_t timeout_s) {
  if (this->mode_ != MODE_STANDALONE) {
    ESP_LOGW(this->log_tag_.c_str(),
             "ble_pair_mode is Mode B only — ignoring (mode=%s)",
             this->mode_.c_str());
    return;
  }
  if (!enable) {
    if (!this->pair_mode_active_)
      return;
    ESP_LOGI(this->log_tag_.c_str(), "Pair-mode disarmed by user");
    this->pair_mode_active_ = false;
    this->pair_mode_until_ms_ = 0;
    this->target_mac_.clear();
    this->end_discovery_window_();
    return;
  }
  if (timeout_s == 0 || timeout_s > MAX_PAIR_MODE_TIMEOUT_S)
    timeout_s = 60;
  this->pair_mode_active_ = true;
  this->pair_mode_until_ms_ = millis() + timeout_s * 1000;
  this->scanner_ever_active_ = false;
  ESP_LOGI(this->log_tag_.c_str(), "Pair-mode armed for %us%s", (unsigned) timeout_s,
           this->target_mac_.empty()
               ? ""
               : (" (target " + this->target_mac_ + ")").c_str());
  if (this->set_enabled_cb_)
    this->set_enabled_cb_(true);
  char timeout_str[8];
  snprintf(timeout_str, sizeof(timeout_str), "%u", (unsigned) timeout_s);
  std::map<std::string, std::string> data = {
      {"status", "pair_mode_armed"},
      {"version", PHILIPS_SHAVER_VERSION},
      {"timeout_s", std::string(timeout_str)},
  };
  if (!this->target_mac_.empty())
    data["target_mac"] = this->target_mac_;
  this->emit_(EVENT_STATUS, data);
}

void ShaverCoordinator::remove_bond_by_mac(const std::string &mac) {
  uint8_t bda[6] = {0};
  if (!parse_mac_to_bda(mac, bda)) {
    ESP_LOGW(this->log_tag_.c_str(),
             "unpair_mac: cannot parse MAC '%s' — ignoring", mac.c_str());
    this->emit_(EVENT_STATUS, {
                                  {"status", "bond_removal_failed"},
                                  {"mac", mac},
                                  {"reason", "bad_mac"},
                                  {"version", PHILIPS_SHAVER_VERSION},
                              });
    return;
  }

  ESP_LOGW(this->log_tag_.c_str(),
           "unpair_mac: removing any bond for %s (slot-independent)",
           mac.c_str());

  bool removed = false;
  // Targeted removal.
  if (esp_ble_remove_bond_device(bda) == ESP_OK) {
    removed = true;
    ESP_LOGI(this->log_tag_.c_str(), "unpair_mac: bond removed for %s",
             mac.c_str());
  }

  // Safety-net sweep — only entries whose BDA matches the requested MAC, so
  // bonds for other slots / components on this same chip stay intact.
  int total = esp_ble_get_bond_device_num();
  if (total > 0) {
    auto *list = (esp_ble_bond_dev_t *) malloc(sizeof(esp_ble_bond_dev_t) * total);
    if (list != nullptr) {
      if (esp_ble_get_bond_device_list(&total, list) == ESP_OK) {
        for (int i = 0; i < total; i++) {
          if (memcmp(list[i].bd_addr, bda, 6) != 0)
            continue;  // belongs to another device — leave alone
          if (esp_ble_remove_bond_device(list[i].bd_addr) == ESP_OK) {
            removed = true;
            ESP_LOGI(this->log_tag_.c_str(),
                     "unpair_mac: swept lingering bond for %s", mac.c_str());
          }
        }
      }
      free(list);
    }
  }

  if (!removed)
    ESP_LOGI(this->log_tag_.c_str(),
             "unpair_mac: no stored bond found for %s", mac.c_str());
  // Distinct status from the slot-unpair `unpaired` event so the config
  // flow's slot-unpair listener never mistakes this manual call for its own.
  this->emit_(EVENT_STATUS, {
                                {"status",
                                 removed ? "bond_removed" : "bond_not_found"},
                                {"mac", mac},
                                {"version", PHILIPS_SHAVER_VERSION},
                            });
}

void ShaverCoordinator::unpair() {
  if (this->mode_ != MODE_STANDALONE) {
    ESP_LOGW(this->log_tag_.c_str(),
             "ble_unpair is Mode B only — ignoring (mode=%s)",
             this->mode_.c_str());
    return;
  }
  // Best-effort bond removal for the current remote (if any). Workers'
  // unpair_cb_ also clears NVS-persisted identity.
  if (this->parent_ != nullptr) {
    auto *bda = this->parent_->get_remote_bda();
    bool any_set = false;
    for (int i = 0; i < 6; i++) {
      if (bda[i] != 0) {
        any_set = true;
        break;
      }
    }
    if (any_set) {
      esp_ble_remove_bond_device(const_cast<uint8_t *>(bda));
      ESP_LOGI(this->log_tag_.c_str(), "Bond removed");
    }
  }
  if (this->unpair_cb_)
    this->unpair_cb_();
  this->identity_source_ = IDENTITY_SOURCE_NONE;
  this->identity_address_.clear();
  this->auth_failed_on_link_ = false;
  this->key_rejected_on_link_ = false;
  this->auth_ok_seen_ = false;
  this->rejected_links_ = 0;
  this->unpair_drain_until_ms_ = millis() + UNPAIR_DRAIN_MS;
  if (this->set_enabled_cb_)
    this->set_enabled_cb_(false);
  // Reset connection state explicitly. set_enabled_cb_(false) calls
  // esp_ble_gattc_close(), which on a clean Mode-B disconnect can emit
  // only CLOSE_EVT without a separate DISCONNECT_EVT. Without this reset
  // the heartbeat would keep observing connected_=true and re-firing
  // "ready" every 15 s until the next reboot. Mirrors the DISCONNECT_EVT
  // cleanup so either event (or both) leaves the coord in the same
  // post-disconnect state.
  this->connected_ = false;
  this->services_discovered_ = false;
  this->auth_completed_ = false;
  this->encryption_requested_ = false;
  this->retry_read_after_auth_ = false;
  this->probe_handle_ = 0;
  this->ready_fired_ = false;
  if (this->bridge_ != nullptr)
    this->bridge_->publish_connected(false);
  this->pending_handle_ = 0;
  this->write_handle_ = 0;
  this->pending_cccd_writes_ = 0;
  this->reg_notify_pending_ = 0;
  this->att_last_progress_ms_ = 0;
  this->last_boost_request_ms_ = 0;
  this->name_handle_ = 0;
  this->notify_map_.clear();
  this->cccd_map_.clear();
  this->char_props_map_.clear();
  this->last_notify_ms_.clear();
  if (!this->pending_calls_.empty()) {
    ESP_LOGD(this->log_tag_.c_str(),
             "Discarding %u queued call(s) on unpair",
             (unsigned) this->pending_calls_.size());
    this->pending_calls_.clear();
  }
  ESP_LOGI(this->log_tag_.c_str(),
           "Unpair initiated — drain window %ums, awaiting `unpaired` emit",
           (unsigned) UNPAIR_DRAIN_MS);
}

void ShaverCoordinator::set_scan_mode(uint32_t timeout_s) {
  if (this->mode_ != MODE_STANDALONE) {
    ESP_LOGW(this->log_tag_.c_str(),
             "ble_scan is Mode B only — ignoring (mode=%s)",
             this->mode_.c_str());
    return;
  }
  if (timeout_s == 0 || timeout_s > MAX_SCAN_TIMEOUT_S)
    timeout_s = 30;
  this->scan_mode_active_ = true;
  this->scan_mode_until_ms_ = millis() + timeout_s * 1000;
  this->scan_results_seen_.clear();
  this->scanner_ever_active_ = false;
  ESP_LOGI(this->log_tag_.c_str(), "Scan-mode armed for %us", (unsigned) timeout_s);
  if (this->set_enabled_cb_)
    this->set_enabled_cb_(true);
  char timeout_str[8];
  snprintf(timeout_str, sizeof(timeout_str), "%u", (unsigned) timeout_s);
  this->emit_(EVENT_STATUS,
              {
                  {"status", "scan_started"},
                  {"timeout_s", std::string(timeout_str)},
                  {"version", PHILIPS_SHAVER_VERSION},
              });
}

void ShaverCoordinator::set_pair_mac(const std::string &mac,
                                      uint32_t timeout_s) {
  if (this->mode_ != MODE_STANDALONE) {
    ESP_LOGW(this->log_tag_.c_str(),
             "ble_pair_mac is Mode B only — ignoring (mode=%s)",
             this->mode_.c_str());
    return;
  }
  if (mac.size() != 17) {
    ESP_LOGW(this->log_tag_.c_str(),
             "ble_pair_mac: invalid MAC '%s' (expected AA:BB:CC:DD:EE:FF)",
             mac.c_str());
    return;
  }
  std::string upper = mac;
  for (auto &c : upper)
    c = toupper(static_cast<unsigned char>(c));
  this->target_mac_ = upper;
  ESP_LOGI(this->log_tag_.c_str(), "Pair-mac armed: target=%s",
           this->target_mac_.c_str());
  this->set_pair_mode(true, timeout_s);
}

void ShaverCoordinator::emit_scan_result(const std::string &mac,
                                          const std::string &addr_type,
                                          const std::string &local_name,
                                          const std::string &mfr_data,
                                          int rssi,
                                          const std::string &service_uuid) {
  if (this->scan_results_seen_.count(mac))
    return;
  this->scan_results_seen_.insert(mac);
  char rssi_str[8];
  snprintf(rssi_str, sizeof(rssi_str), "%d", rssi);
  this->emit_(EVENT_STATUS,
              {
                  {"status", "scan_result"},
                  {"mac", mac},
                  {"addr_type", addr_type},
                  {"local_name", local_name},
                  {"mfr_data", mfr_data},
                  {"rssi", std::string(rssi_str)},
                  {"service_uuid", service_uuid},
              });
}

void ShaverCoordinator::list_services() {
  // Enumerate the connected shaver's GATT table from the controller's
  // attribute cache (filled by service discovery — no extra radio traffic).
  // One event per service keeps each payload below the API frame limit;
  // HA collects them until service_index == service_count - 1. Each entry
  // in service_chars is "<char uuid>/<props>/<handle hex>", props from
  // R(ead) W(rite) w(rite without response) N(otify) I(ndicate).
  // Every failure answers with an "error" event so HA stops waiting
  // instead of running into its timeout.
  std::string mac = this->get_remote_mac();
  auto fail = [this, &mac](const char *error) {
    this->emit_(EVENT_SERVICES, {{"mac", mac}, {"error", error}});
  };
  if (this->parent_ == nullptr || !this->services_discovered_) {
    ESP_LOGW(this->log_tag_.c_str(),
             "list_services: not connected or service discovery incomplete");
    fail("not_connected");
    return;
  }

  esp_gatt_if_t gattc_if = this->parent_->get_gattc_if();
  uint16_t conn_id = this->parent_->get_conn_id();

  uint16_t svc_count = 0;
  esp_ble_gattc_get_attr_count(gattc_if, conn_id, ESP_GATT_DB_PRIMARY_SERVICE,
                               0, 0xFFFF, ESP_GATT_ILLEGAL_HANDLE, &svc_count);
  ESP_LOGI(this->log_tag_.c_str(), "Listing %u service(s) on %s",
           (unsigned) svc_count, mac.c_str());

  char count_buf[8];
  snprintf(count_buf, sizeof(count_buf), "%u", (unsigned) svc_count);
  if (svc_count == 0) {
    this->emit_(EVENT_SERVICES, {{"mac", mac},
                                 {"service_count", count_buf},
                                 {"service_index", "0"},
                                 {"service_uuid", ""},
                                 {"service_chars", ""}});
    return;
  }

  auto *services = (esp_gattc_service_elem_t *) malloc(
      svc_count * sizeof(esp_gattc_service_elem_t));
  if (services == nullptr) {
    ESP_LOGE(this->log_tag_.c_str(), "list_services: malloc failed");
    fail("no_memory");
    return;
  }
  uint16_t actual = svc_count;
  esp_err_t err =
      esp_ble_gattc_get_service(gattc_if, conn_id, nullptr, services, &actual, 0);
  if (err != ESP_OK) {
    ESP_LOGW(this->log_tag_.c_str(), "esp_ble_gattc_get_service failed: %d", err);
    free(services);
    fail("gattc_error");
    return;
  }
  snprintf(count_buf, sizeof(count_buf), "%u", (unsigned) actual);
  if (actual == 0) {
    free(services);
    this->emit_(EVENT_SERVICES, {{"mac", mac},
                                 {"service_count", "0"},
                                 {"service_index", "0"},
                                 {"service_uuid", ""},
                                 {"service_chars", ""}});
    return;
  }

  for (uint16_t i = 0; i < actual; i++) {
    char svc_uuid_buf[esp32_ble::UUID_STR_LEN];
    std::string svc_uuid_str(
        espbt::ESPBTUUID::from_uuid(services[i].uuid).to_str(svc_uuid_buf));

    uint16_t char_count = 0;
    esp_ble_gattc_get_attr_count(gattc_if, conn_id, ESP_GATT_DB_CHARACTERISTIC,
                                 services[i].start_handle,
                                 services[i].end_handle, ESP_GATT_ILLEGAL_HANDLE,
                                 &char_count);
    std::string chars_str;
    if (char_count > 0) {
      auto *chars = (esp_gattc_char_elem_t *) malloc(
          char_count * sizeof(esp_gattc_char_elem_t));
      if (chars != nullptr) {
        uint16_t actual_chars = char_count;
        esp_err_t cerr = esp_ble_gattc_get_all_char(
            gattc_if, conn_id, services[i].start_handle, services[i].end_handle,
            chars, &actual_chars, 0);
        if (cerr == ESP_OK) {
          for (uint16_t j = 0; j < actual_chars; j++) {
            if (!chars_str.empty())
              chars_str += ",";
            char chr_uuid_buf[esp32_ble::UUID_STR_LEN];
            chars_str +=
                espbt::ESPBTUUID::from_uuid(chars[j].uuid).to_str(chr_uuid_buf);
            uint8_t props = chars[j].properties;
            std::string p;
            if (props & ESP_GATT_CHAR_PROP_BIT_READ) p += "R";
            if (props & ESP_GATT_CHAR_PROP_BIT_WRITE) p += "W";
            if (props & ESP_GATT_CHAR_PROP_BIT_WRITE_NR) p += "w";
            if (props & ESP_GATT_CHAR_PROP_BIT_NOTIFY) p += "N";
            if (props & ESP_GATT_CHAR_PROP_BIT_INDICATE) p += "I";
            char handle_buf[8];
            snprintf(handle_buf, sizeof(handle_buf), "%04x",
                     (unsigned) chars[j].char_handle);
            chars_str += "/" + p + "/" + handle_buf;
          }
        } else {
          ESP_LOGW(this->log_tag_.c_str(), "esp_ble_gattc_get_all_char failed: %d",
                   cerr);
        }
        free(chars);
      } else {
        ESP_LOGE(this->log_tag_.c_str(),
                 "list_services: malloc failed for %u characteristic(s)",
                 (unsigned) char_count);
      }
    }

    char idx_buf[8];
    snprintf(idx_buf, sizeof(idx_buf), "%u", (unsigned) i);
    ESP_LOGI(this->log_tag_.c_str(), "  [%u] %s -> %s", (unsigned) i,
             svc_uuid_str.c_str(),
             chars_str.empty() ? "(no chars)" : chars_str.c_str());
    this->emit_(EVENT_SERVICES, {{"mac", mac},
                                 {"service_count", count_buf},
                                 {"service_index", idx_buf},
                                 {"service_uuid", svc_uuid_str},
                                 {"service_chars", chars_str}});
  }
  free(services);
}

}  // namespace philips_shaver
}  // namespace esphome
