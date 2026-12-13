from pathlib import Path
from shutil import copyfile
base=Path("base/miot-t3pro/esphome")
dest=Path("fw")
old=base/"components/miot_t3pro"
new=dest/"components/miot_ss006"
new.mkdir(exist_ok=True)
def write(path,s):
    path.write_text(s.replace("miot_t3pro","miot_ss006").replace("MiotT3Pro","MiotSS006").replace("MJWSD07MMC","SS006").replace("3 Pro","SS006").replace("T3PRO-v19.2-en","SS006-v19.2-r1"),encoding='utf8')
def cut(a,b,sub=''):
    global s
    i=s.index(a)
    s=s[:i]+sub+s[s.index(b,i):]
for p in old.glob('*'):
    if p.name.startswith(('miot_profiles','miot_t3pro')): continue
    copyfile(p,new/p.name)
write(new/'__init__.py',(old/'__init__.py').read_text(encoding='utf8'))
y='daikin-air-sensor.yaml'
s=(base/y).read_text(encoding='utf8')
s=s.replace('  - platform: sgp30','''      on_value:
        - lambda: id(miot)->set_pm25(x);

  - platform: sgp30''').replace('  - platform: hdc1080','''      on_value:
        - lambda: id(miot)->set_tvoc(x);

  - platform: hdc1080''')
s=s.replace('\nota:\n','\nota:\n'+Path('recovery.yaml').read_text(encoding="utf8"))
write(dest/y,s.replace('CONFIG_LWIP_MAX_SOCKETS: "16"', 'CONFIG_LWIP_MAX_SOCKETS: "18"').replace('    type: esp-idf','    type: esp-idf\n    version: 5.5.6'))
s=(old/'miot_t3pro.h').read_text(encoding='utf8').replace('#pragma once','#pragma once\n#include "esphome/core/hal.h"').replace('miot_profiles.h','air.h')
cut('  void set_temperature','  void unbind_live',''.join(f'  void set_{n}(float x) {{ air_.update(shuse::{k}, x, millis()); }}\n' for n,k in zip(['temperature','humidity','pm25','co2','tvoc'],['TEMP','HUM','AQI','CO2','TVOC'])))
cut('  int pick_adv_slot_', '  bool reserve_fcnt_')
cut('  uint8_t v_hum_', '  miot_auth_t','  shuse::Air air_{};\n')
cut('  // 按属性分槽','  uint32_t last_props')
write(new/'miot_ss006.h',s)
s=(old/'miot_t3pro.cpp').read_text(encoding='utf8').replace('0x9AB9','shuse::pid').replace('"t3pro"','"ss006_v1"').replace('#include "esp_bt.h"','#include "esp_bt.h"\n#include "esp_heap_caps.h"')
cut('static constexpr uint32_t ADV_BATT','// ---')
cut('  this->v_batt_', '  this->port_.send')
cut('  miot_prop_t *tbl','  miot_port_esp32_crypto_init','''  miot_device_init(&dev_, &port_);
  miot_device_attach(&dev_, nullptr, 0,
    [](void *user, uint8_t s, uint16_t p, miot_spec_value_t *v) {
      return static_cast<shuse::Air *>(user)->get(s,p,v);
    }, nullptr, &air_);

''')
cut('  this->adv_idx_ = this->auth_', '  this->was_bound_', '''  if (!auth_.bound && build_frame_(0)>0) apply_adv_();
  last_adv_ms_ = last_props_ms_ = millis();
''')
cut('  uint8_t objs[16]', '  if (this->next_fcnt_', '''  frame_len_=0;
  if (slot>=shuse::COUNT || !air_.valid[slot]) {
    int ready=air_.oldest(millis());
    if (ready<0) return -1;
    slot=(uint8_t)ready;
  }
''')
cut('  int fl = miot_beacon_frame_v5_nomac','  if (fl < 0)', '''  int fl = air_.frame(&cfg,slot,counter,millis(),frame_,sizeof(frame_));
''')
cut('bool MiotT3Pro::adv_slot_valid_', 'void MiotT3Pro::apply_adv_')
cut('    if (this->was_bound_)','    this->build_frame_', '''    adv_idx_=0;
''')
s=s.replace('    this->last_status_ms_ = now;', '''    this->last_status_ms_ = now;
    constexpr uint32_t caps = MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT;
    ESP_LOGI(TAG,"Internal heap bytes free=%u min=%u largest=%u",
             (unsigned)heap_caps_get_free_size(caps),(unsigned)heap_caps_get_minimum_free_size(caps),
             (unsigned)heap_caps_get_largest_free_block(caps));''')
cut('  } else if (!this->connected_ && now', '// ---','''  } else if (!connected_) {
    int slot=air_.next(now, now-last_adv_ms_, frame_len_ ? adv_min_gap_ms_ : 400);
    if (slot<0 || now-last_adv_ms_<400) return;
    last_adv_ms_=now;
    if (build_frame_(slot)>0) {
      adv_idx_=slot;
      air_.transmitted(slot,now);
      apply_adv_();
    }
  }
}

''')
cut('  miot_spec_value_t pc[4]', 'int MiotT3Pro::notify_char_', '''  miot_spec_value_t props[shuse::COUNT]{};
  size_t n=0;
  for (auto piid : shuse::piids)
    if (air_.get(3,piid,&props[n])) ++n;
  // miot_ag2_send fragments encrypted payloads for the default ATT MTU.
  if (n) miot_device_send_props_changed(&dev_,props,n);
}

''')
cut('// 传感器值','// 重新配对')
s=s.replace('  if (err != ESP_OK || len != sizeof(*id))','  if (err != ESP_OK || len != sizeof(*id) || id->pid != MIOT_PID)')
cut('  if (err == ESP_ERR_NVS_NOT_FOUND && this->fcnt_reserved_until_', '  if (err == ESP_OK && (start', '''  if (err == ESP_ERR_NVS_NOT_FOUND && fcnt_reserved_until_ == 0 && !loaded_identity_) {
    start = 256;
    err = ESP_OK;
  }
''')
s=s.replace('  ESP_LOGI(TAG, "Binding identity loaded','  static_cast<MiotT3Pro *>(user)->loaded_identity_=true;\n  ESP_LOGI(TAG, "Binding identity loaded')
s=s.replace('  this->auth_.bound = 0;', '  loaded_identity_=false;\n  this->auth_.bound = 0;')
cut('  if (err == ESP_OK && (start','    err = ESP_ERR_INVALID_STATE;', '  if (err == ESP_OK && !shuse::reserve_ok(start,fcnt_reserved_until_))\n')
s=s.replace('FCNT_BLOCK_SIZE = 256;', 'FCNT_BLOCK_SIZE = shuse::block_size;')
s=s.replace('  if (this->connected_)\n    miot_auth_on_disconnect(&this->auth_);', '''  if (connected_ && conn_id_!=0xffff && esp32_ble_server::global_ble_server)
    esp_ble_gatts_close(esp32_ble_server::global_ble_server->get_gatts_if(), conn_id_);
  miot_auth_on_disconnect(&auth_);''')
s=s.replace('this->port_.log = &MiotT3Pro::port_log_;','this->port_.log = nullptr;  // Keep decrypted spec traces out of the web log.')
cut('  ESP_LOGI(TAG, "Binding identity saved', '\n}', '  if (err!=ESP_OK) ESP_LOGE(TAG,"SS006 binding save failed (%d)",(int)err);')
cut('  ESP_LOGI(TAG, "Binding identity loaded', '  return true;', '')
write(new/'miot_ss006.cpp',s)
p=new/'miot_ss006.h'
write(p,p.read_text(encoding='utf8').replace('  bool was_bound_', '  bool loaded_identity_{};\n  bool was_bound_'))
