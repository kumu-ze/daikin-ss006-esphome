#pragma once
#include <stdint.h>
#include <math.h>
#include "air_convert.h"
#include "miot_beacon.h"
#include "miot_spec.h"

namespace shuse {
// SS006 SIID 3. PIID 1030 (HCHO, 0x4c1e) is deliberately unavailable.
enum Slot { TEMP, HUM, AQI, CO2, TVOC, COUNT };
constexpr uint16_t pid = 0x6651;
constexpr uint16_t piids[COUNT] = {1001,1008,1028,1029,1031};
constexpr uint16_t eid(uint16_t piid) { return 0x4c00 | (piid - 1000); }
constexpr uint32_t block_size=256;
inline bool reserve_ok(uint32_t start, uint32_t previous) {
  return start>=256 && start>=previous && start<=UINT32_MAX-block_size;
}
struct Air {
  float value[COUNT]{};
  bool valid[COUNT]{};
  uint32_t sent[COUNT]{};
  uint32_t changed_at{}, fired_at{}, ended_at{};
  bool wake{}, fired{};
  uint32_t last_basic{};
  unsigned rounds{}, left{};

  bool awake(uint32_t now) {
    if (now - changed_at >= 120000) wake = false;
    return wake;
  }
  void update(int i, float raw, uint32_t now) {
    if (!isfinite(raw)) return;
    float x;
    switch(i) {
      case TEMP: x=air_clamp_temp(raw); break;
      case HUM: x=air_clamp_hum(raw); break;
      case AQI: x=air_pm25_to_aqi(raw); break;
      case CO2: if(raw<0) return; x=air_clamp_co2((uint16_t)fminf(raw,8000)); break;
      case TVOC: x=air_tvoc_ug_to_mg(raw); break;
      default: return;
    }
    if (!valid[i] || x != value[i]) { changed_at=now; wake=true; }
    if (i==TVOC && (!fired || fabsf(x-value[i])>=0.04999f || now-fired_at>=600000)) {
      fired=true; fired_at=now;
      if (!rounds) { rounds=5; left=180; }
    }
    value[i]=x;
    valid[i]=true;
  }
  int oldest(uint32_t now) const {
    int s=-1;
    for(int i=0;i<COUNT;i++)
      if(valid[i] && (s<0 || now-sent[i]>now-sent[s])) s=i;
    return s;
  }
  int next(uint32_t now, uint32_t elapsed, uint32_t gap) {
    if(rounds && !left && now-ended_at>=45000) left=180;
    if (elapsed<400) return -1;
    // A long burst must not starve T/H/AQI/CO2, even at a 120 s slider setting.
    if (rounds && now-last_basic>=gap) {
      const int slot=oldest(now);
      if (slot>=0 && slot!=TVOC) return slot;
    }
    if(left) return TVOC;
    return elapsed>=gap ? oldest(now) : -1;
  }
  void transmitted(int i,uint32_t now) {
    sent[i]=now;
    if(i!=TVOC) last_basic=now;
    if(i==TVOC && left && !--left) { --rounds; ended_at=now; }
  }
  bool get(uint8_t siid,uint16_t piid,miot_spec_value_t *out) const {
    for(int i=0;i<COUNT;i++) {
      if(siid!=3 || piids[i]!=piid || !valid[i]) continue;
      *out={}; out->siid=3; out->piid=piid;
      if(i==AQI || i==CO2) { out->type=MIOT_TYPE_U16; out->val.u16=(uint16_t)value[i]; }
      else { out->type=MIOT_TYPE_FLOAT; out->val.f=value[i]; }
      return true;
    }
    return false;
  }
  int frame(const miot_beacon_cfg_t *cfg,int slot,uint32_t counter,uint32_t now,uint8_t *out,size_t cap) {
    miot_spec_value_t p{};
    if(slot<0 || slot>=COUNT || !get(3,piids[slot],&p)) return -1;
    uint8_t obj[7];
    size_t n=p.type==MIOT_TYPE_FLOAT ? miot_beacon_obj_f32(obj,eid(p.piid),p.val.f)
                                   : miot_beacon_obj_u16(obj,eid(p.piid),p.val.u16);
    int len=miot_beacon_frame_v5_nomac(cfg,counter,obj,n,out,cap);
    if(len>0 && awake(now)) out[1]=0x5b;
    return len;
  }
};
}
