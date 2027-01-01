/* MIT — serialized protected ROM+HID service; no physical access setup. */
#include "atlas_protected_hid_session.h"
#include <stdbool.h>
#include <stddef.h>
struct run_state {
 atlas_kio_client *kio;atlas_file_admin *admin;atlas_hid_client hid;
 const atlas_hid_session_ops *ops;
 uint64_t last_observed,heartbeat_at;
 bool time_valid,broken;
};
static int fail(struct run_state *s){
 if(!s->broken){s->broken=true;atlas_kio_client_revoke(s->kio);}
 return -1;
}
static int pulse(struct run_state*s){
 if(s->broken)return -1;
 uint64_t now;
 if(s->ops->monotonic_ms(s->ops->context,&now)||
    (s->time_valid&&(now<s->last_observed||now-s->heartbeat_at>1000)))return fail(s);
 s->last_observed=now;
 if(!s->time_valid||now-s->heartbeat_at>=200){
  if(atlas_file_admin_heartbeat(s->admin)!=SUP_OK)return fail(s);
  s->heartbeat_at=now;s->time_valid=true;
 }
 return 0;
}
static int emit_key(void *p,uint16_t key){
 struct run_state*s=p;
 if(pulse(s)||atlas_hid_client_keyboard(&s->hid,key))return fail(s);
 return 0;
}
static int emit_mouse(void *p,uint16_t x,uint16_t y,uint16_t buttons){
 struct run_state*s=p;
 if(pulse(s)||atlas_hid_client_mouse(&s->hid,x,y,buttons))return fail(s);
 return 0;
}
enum atlas_hid_session_result atlas_protected_hid_session_run(atlas_kio_client *kio,
 const uint8_t *image,size_t size,const uint8_t pin[32],const atlas_hid_session_ops *ops)
{
 if(!kio||!image||!pin||size!=2u*ATLAS_ATB2_WORDS||!ops||
    !ops->monotonic_ms||!ops->wait_ms||!ops->stop_requested||!ops->open_sources||!ops->poll_sources||!ops->close_sources)
  return ATLAS_HID_SESSION_BAD_INPUT;
 struct run_state s={.kio=kio,.ops=ops};
 atlas_atb2_receipt receipt;
 enum atlas_atb2_result r=atlas_atb2_load_protected(kio,image,size,pin,true,&receipt,&s.admin);
 if(r==ATB2_BAD_INPUT)return ATLAS_HID_SESSION_BAD_INPUT;
 if(r!=ATB2_OK)return ATLAS_HID_SESSION_FAILURE_REVOKE_REQUESTED;
 bool sources_attempted=false;
 atlas_hid_io io;
 if(!receipt.running||pulse(&s)||atlas_file_admin_start_manager(s.admin)!=SUP_OK||
    atlas_kio_client_hid_io(kio,&io))goto lost;
 // Only retry a read-only not-ready observation, never a command. A
 // finite 320ms nominal readiness window; hardware watchdog independent.
 for(unsigned i=0;i<64;i++){
  if(pulse(&s))goto lost;
  int observed=atlas_hid_client_open(&s.hid,&io);
  if(!observed)break;
  if(observed!=1||ops->wait_ms(ops->context,5))goto lost;
 }
 if(!s.hid.live||pulse(&s))goto lost;
 sources_attempted=true;
 if(ops->open_sources(ops->context,emit_key,emit_mouse,&s)||s.broken)goto lost;
 for(;;){
  if(pulse(&s))goto lost;
  int stop=ops->stop_requested(ops->context);
  if(stop==1)break;
  if(stop!=0||ops->poll_sources(ops->context)||s.broken||pulse(&s)||
     ops->wait_ms(ops->context,10))goto lost;
 }
 // Close selected inputs before releasing the exclusive manager. Every
 // ambiguous operation is terminal. No storage owner is ever requested.
 sources_attempted=false;
 if(ops->close_sources(ops->context)||s.broken||pulse(&s))goto lost;
 atlas_hid_client_close(&s.hid);
 if(atlas_file_admin_stop_manager(s.admin)!=SUP_OK||
    atlas_file_admin_request_continuity_shutdown(s.admin)!=SUP_OK)goto lost;
 atlas_file_admin_destroy(s.admin);
 return ATLAS_HID_SESSION_SHUTDOWN_REQUESTED;
lost:
 (void)fail(&s);
 if(sources_attempted)(void)ops->close_sources(ops->context);
 atlas_file_admin_destroy(s.admin);
 return ATLAS_HID_SESSION_FAILURE_REVOKE_REQUESTED;
}
