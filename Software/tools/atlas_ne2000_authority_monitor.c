// MIT — use a held coherent authority snapshot; one status word per observation.
#include "atlas_ne2000_authority_monitor.h"
#include <stddef.h>

enum { CONTROL=0, STATUS=1, FIRST_WORD=2, CAPTURE=1, RELEASE=2,
       PRESENT=1, AUTHORIZED=3, INVALIDATED=5 };
static bool fail(atlas_ne_authority_monitor*m,atlas_ne_observer_fault fault){
    if(m->fault==ATLAS_NE_OBSERVER_NONE)m->fault=fault;
    m->active=false;m->id=(atlas_ne_lease_id){0};return false;
}
static bool word(atlas_ne_authority_monitor*m,bool write,uint8_t off,uint32_t value,uint32_t*out){
    if(m->fault!=ATLAS_NE_OBSERVER_NONE)return false;
    uint32_t v=0;
    atlas_ne_bus_result r=m->bus.exchange(m->bus.context,write,off,value,&v);
    if(m->fault!=ATLAS_NE_OBSERVER_NONE)return false;
    if(r!=ATLAS_NE_BUS_OK)return fail(m,ATLAS_NE_OBSERVER_TRANSPORT);
    *out=v;return true;
}
static bool status_valid(uint32_t s){return s==PRESENT||s==AUTHORIZED||s==INVALIDATED;}
bool atlas_ne_authority_monitor_bind(atlas_ne_authority_monitor*m,const atlas_ne_bus*b){
    if(!m||!b||!b->exchange||m->initialized)return false;
    m->bus=*b;m->initialized=true;m->busy=true;m->fault=ATLAS_NE_OBSERVER_NONE;
    bool ok=false;uint32_t magic=0,status=0,w[6]={0};
    if(!word(m,false,CONTROL,0,&magic))goto done;
    if(magic!=UINT32_C(0x4e413031)){fail(m,ATLAS_NE_OBSERVER_PROTOCOL);goto done;}
    if(!word(m,true,CONTROL,CAPTURE,&status))goto done;
    if(!status_valid(status)){fail(m,ATLAS_NE_OBSERVER_PROTOCOL);goto done;}
    m->held=true;m->held_status=(uint8_t)status;
    if(status!=AUTHORIZED)goto done;
    for(unsigned i=0;i<6;i++)if(!word(m,false,(uint8_t)(FIRST_WORD+i),0,&w[i]))goto done;
    // Do not publish cached words until actual held-status confirms them.
    if(!word(m,false,STATUS,0,&status))goto done;
    if(status==INVALIDATED){m->held_status=INVALIDATED;goto done;}
    if(status!=AUTHORIZED){fail(m,ATLAS_NE_OBSERVER_PROTOCOL);goto done;}
    atlas_ne_lease_id id={
        (uint64_t)w[1]<<32|w[0],(uint64_t)w[3]<<32|w[2],(uint64_t)w[5]<<32|w[4]};
    if(!id.lifetime||!id.lease||!id.session){fail(m,ATLAS_NE_OBSERVER_PROTOCOL);goto done;}
    m->id=id;m->active=true;ok=true;
done:
    m->busy=false;return ok;
}
bool atlas_ne_authority_monitor_observe(atlas_ne_authority_monitor*m,atlas_ne_lease_observation*out){
    if(!out)return false;
    *out=(atlas_ne_lease_observation){0};
    if(!m||!m->initialized)return false;
    if(m->busy)return fail(m,ATLAS_NE_OBSERVER_REENTRANT);
    if(!m->active||!m->held||m->fault!=ATLAS_NE_OBSERVER_NONE)return false;
    m->busy=true;bool ok=false;uint32_t status=0;
    if(!word(m,false,STATUS,0,&status))goto done;
    if(status==INVALIDATED){
        m->active=false;m->held_status=INVALIDATED;m->id=(atlas_ne_lease_id){0};ok=true;goto done;
    }
    if(status!=AUTHORIZED){fail(m,ATLAS_NE_OBSERVER_PROTOCOL);goto done;}
    *out=(atlas_ne_lease_observation){m->id,true};ok=true;
done:
    m->busy=false;return ok;
}
bool atlas_ne_authority_monitor_release(atlas_ne_authority_monitor*m){
    if(!m||!m->initialized)return false;
    if(m->busy)return fail(m,ATLAS_NE_OBSERVER_REENTRANT);
    if(!m->held||m->fault!=ATLAS_NE_OBSERVER_NONE)return false;
    m->busy=true;m->active=false;m->id=(atlas_ne_lease_id){0};
    uint32_t status=0;bool ok=false;
    if(!word(m,true,CONTROL,RELEASE,&status))goto done;
    if(!status_valid(status)||(status!=m->held_status&&status!=INVALIDATED)){
        fail(m,ATLAS_NE_OBSERVER_PROTOCOL);goto done;
    }
    m->held=false;m->held_status=0;ok=true;
done:
    m->busy=false;return ok;
}
void atlas_ne_authority_monitor_abandon(atlas_ne_authority_monitor*m){
    if(!m)return;
    m->initialized=true;(void)fail(m,ATLAS_NE_OBSERVER_CLOSED);
}
