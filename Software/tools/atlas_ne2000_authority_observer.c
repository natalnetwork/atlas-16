// MIT — bounded observation of protected snapshot; never packet or device I/O directly.
#include "atlas_ne2000_authority_observer.h"
#include <stddef.h>

enum { CONTROL=0, STATUS=1, FIRST_WORD=2, CAPTURE=1, RELEASE=2,
       PRESENT=1, AUTHORIZED=3, INVALIDATED=5 };
static bool fail(atlas_ne_authority_observer*o,atlas_ne_observer_fault fault){
    if(o->active){o->active=false;o->fault=fault;}
    return false;
}
static bool word(atlas_ne_authority_observer*o,bool write,uint8_t off,uint32_t value,uint32_t*out){
    if(!o->active)return false;
    uint32_t v=0;
    atlas_ne_bus_result r=o->bus.exchange(o->bus.context,write,off,value,&v);
    if(!o->active)return false; /* reentry/close during callback */
    if(r!=ATLAS_NE_BUS_OK)return fail(o,ATLAS_NE_OBSERVER_TRANSPORT);
    *out=v;return true;
}
static bool status_valid(uint32_t s){return s==PRESENT||s==AUTHORIZED||s==INVALIDATED;}
static bool transition_valid(uint32_t old,uint32_t now){
    return status_valid(now)&&(now==old||now==INVALIDATED);
}
bool atlas_ne_authority_observer_init(atlas_ne_authority_observer*o,const atlas_ne_bus*bus){
    if(!o||!bus||!bus->exchange||o->initialized)return false;
    o->bus=*bus;o->initialized=true;o->active=true;o->busy=true;o->fault=ATLAS_NE_OBSERVER_NONE;
    uint32_t signature=0;
    bool ok=word(o,false,CONTROL,0,&signature);
    if(ok&&signature!=UINT32_C(0x4e413031))ok=fail(o,ATLAS_NE_OBSERVER_PROTOCOL);
    o->busy=false;return ok;
}
void atlas_ne_authority_observer_close(atlas_ne_authority_observer*o){
    if(!o)return;
    if(!o->initialized){o->initialized=true;o->fault=ATLAS_NE_OBSERVER_CLOSED;}
    else (void)fail(o,ATLAS_NE_OBSERVER_CLOSED);
}
bool atlas_ne_authority_observer_read(atlas_ne_authority_observer*o,atlas_ne_lease_observation*out){
    if(!out)return false;
    *out=(atlas_ne_lease_observation){0};
    if(!o||!o->initialized||!o->active)return false;
    if(o->busy)return fail(o,ATLAS_NE_OBSERVER_REENTRANT);
    o->busy=true;
    bool ok=false;
    uint32_t captured=0,status=0,released=0,w[6]={0};
    if(!word(o,true,CONTROL,CAPTURE,&captured))goto done;
    if(!status_valid(captured)){fail(o,ATLAS_NE_OBSERVER_PROTOCOL);goto done;}
    if(!word(o,false,STATUS,0,&status))goto done;
    if(!transition_valid(captured,status)){fail(o,ATLAS_NE_OBSERVER_PROTOCOL);goto done;}
    if(status==AUTHORIZED){
        for(unsigned i=0;i<6;i++)if(!word(o,false,(uint8_t)(FIRST_WORD+i),0,&w[i]))goto done;
    }
    // Final status is the one returned by actual release acceptance, not
    // a separate live read; a changed view cannot publish partial words.
    if(!word(o,true,CONTROL,RELEASE,&released))goto done;
    if(!transition_valid(status,released)){fail(o,ATLAS_NE_OBSERVER_PROTOCOL);goto done;}
    if(released==INVALIDATED)goto done; /* released safely; no observation */
    if(released==PRESENT){ok=true;goto done;}
    atlas_ne_lease_id id={
        (uint64_t)w[1]<<32|w[0],(uint64_t)w[3]<<32|w[2],(uint64_t)w[5]<<32|w[4]};
    if(!id.lifetime||!id.lease||!id.session){fail(o,ATLAS_NE_OBSERVER_PROTOCOL);goto done;}
    *out=(atlas_ne_lease_observation){id,true};ok=true;
done:
    o->busy=false;return ok;
}
