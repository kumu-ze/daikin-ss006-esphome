#include "air.h"
#include "miot_crypto.h"
#include <string.h>
using namespace shuse;
extern "C" __declspec(dllexport) int test_frame(int slot, uint32_t t, uint32_t counter, uint8_t *buf, const miot_crypto_ops_t *ops){
  miot_crypto_set_ops(ops);
  miot_beacon_cfg_t cfg{};
  cfg.pid=pid;
  for(int i=0;i<6;i++) cfg.mac_air[i]=i+1;
  for(int i=0;i<16;i++) cfg.beacon_key[i]=i;
  Air a;
  float raw[]={23.5f,54.25f,115,925,2500};
  for(int i=0;i<COUNT;i++) a.update(i,raw[i],100);
  return a.frame(&cfg,slot,counter,t,buf,32);
}
#define CHECK(x) if(!(x)) return __LINE__
extern "C" __declspec(dllexport) int test_state(){
  Air a;
  miot_spec_value_t p{};
  CHECK(!a.get(3,1030,&p) && eid(1030)==0x4c1e);
  CHECK(!a.get(3,1001,&p));
  a.update(TEMP,NAN,0);
  CHECK(a.oldest(100)==-1);
  a.update(HUM,40.75f,0xfffffff0);
  CHECK(a.get(3,1008,&p) && p.val.f==40.75f);
  CHECK(a.awake(119983) && !a.awake(119984));
  a.update(TVOC,1234,1);
  CHECK(a.get(3,1031,&p) && fabsf(p.val.f-1.23f)<1e-6);
  CHECK(reserve_ok(256,0) && reserve_ok(512,512) && !reserve_ok(256,512));
  CHECK(!reserve_ok(0,0) && !reserve_ok(UINT32_MAX-255,0));
  Air b=a;
  CHECK(b.next(120000,400,120000)==HUM);
  b.transmitted(HUM,120000);
  CHECK(b.next(120400,400,120000)==TVOC);
  uint32_t now=1;
  for(int r=0;r<5;r++){
    for(int i=0;i<180;i++){
      now+=400;
      CHECK(a.next(now,399,15000)==-1);
      CHECK(a.next(now,400,1000000)==TVOC);
      a.transmitted(TVOC,now);
    }
    CHECK(a.next(now+44999,15000,15000)==HUM);
    now+=45000;
  }
  CHECK(a.rounds==0 && a.left==0);
  a.update(TVOC,1284,now);
  CHECK(a.rounds==5);
  CHECK(air_clamp_co2(9000)==8000 && air_clamp_hum(105)==100 && air_clamp_temp(-90)==-30);
  CHECK(air_tvoc_ug_to_mg(-1)==0 && air_tvoc_ug_to_mg(5000)==2);
  int bp[]={0,35,75,115,150,250,350,500,501};
  int aq[]={0,50,100,150,200,300,400,500,500};
  for(int i=0;i<9;i++) CHECK(air_pm25_to_aqi(bp[i])==aq[i]);
  return 0;
}
#include "miot_ag2.h"
extern "C" __declspec(dllexport) int test_gatt(){
  Air a;
  miot_spec_value_t props[COUNT]{};
  for(int i=0;i<COUNT;i++){
    a.update(i,50,10);
    CHECK(a.get(3,piids[i],&props[i]));
  }
  uint8_t buf[256]{};
  int len=miot_spec_build_props_changed(12,props,COUNT,buf,sizeof(buf));
  CHECK(len>0 && buf[4]==4 && buf[5]==5);
  struct Stats {int frames,bytes,max;} st{};
  miot_ag2_t ag{};
  miot_ag2_init(&ag);
  ag.user=&st;
  ag.send=[](void* p,const uint8_t *frame,size_t n){
    Stats &s=*(Stats*)p;
    if(s.frames++) s.bytes+=n-2;
    if((int)n>s.max)s.max=n;
  };
  CHECK(miot_ag2_send(&ag,buf,len+6)==0);
  CHECK(st.max<=20 && st.bytes==len+6 && st.frames==1+(len+6+17)/18);
  return 0;
}
