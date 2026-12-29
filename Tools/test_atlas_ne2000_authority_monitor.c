#include "atlas_ne2000_authority_monitor.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define EQ(a,b) do { assert((a)==(b)); checks++; } while(0)
static unsigned checks;
typedef struct{
    unsigned calls,captures,releases,fail_at,reenter_at,invalid_at,bad_at;
    uint32_t bad;atlas_ne_bus_result fail;
    bool held,invalid,authorized;atlas_ne_lease_id id;
    atlas_ne_authority_monitor *monitor;
} fixture;
static uint32_t status(fixture*f){return f->held?(f->invalid?5:f->authorized?3:1):0;}
static atlas_ne_bus_result bus(void*ctx,bool wr,uint8_t off,uint32_t value,uint32_t*out){
    fixture*f=ctx;f->calls++;*out=0;
    if(f->calls==f->fail_at)return f->fail;
    if(f->calls==f->reenter_at){
        atlas_ne_lease_observation o={.authorized=true,.id={1,2,3}};
        EQ(atlas_ne_authority_monitor_observe(f->monitor,&o),false);EQ(o.authorized,false);EQ(o.id.lease,0);
    }
    if(f->calls==f->invalid_at&&f->held)f->invalid=true;
    if(wr){
        EQ(off,0);if(value==1&&!f->held){f->held=true;f->captures++;*out=status(f);}
        else if(value==2&&f->held){*out=status(f);f->held=false;f->releases++;}
        else return ATLAS_NE_BUS_REFUSED;
    }else if(off==0)*out=UINT32_C(0x4e413031);
    else if(off==1)*out=status(f);
    else if(off>=2&&off<8&&f->held){
        uint64_t ids[3]={f->id.lifetime,f->id.lease,f->id.session};
        *out=f->invalid?0:(uint32_t)(ids[(off-2)/2]>>((off&1)*32));
    }else return ATLAS_NE_BUS_REFUSED;
    if(f->calls==f->bad_at)*out=f->bad;
    return ATLAS_NE_BUS_OK;
}
static atlas_ne_bus link(fixture*f){return (atlas_ne_bus){.context=f,.exchange=bus};}
static void setup(fixture*f,atlas_ne_authority_monitor*m){
    memset(f,0,sizeof *f);memset(m,0,sizeof *m);
    f->monitor=m;f->authorized=true;f->id=(atlas_ne_lease_id){UINT64_C(0x1234567890abcdef),UINT64_C(0x100000005),UINT64_C(0x200000009)};
}
static void blank(atlas_ne_lease_observation*o){EQ(o->authorized,false);EQ(o->id.lifetime,0);EQ(o->id.lease,0);EQ(o->id.session,0);}
static void bind_ok(fixture*f,atlas_ne_authority_monitor*m){
    setup(f,m);atlas_ne_bus b=link(f);EQ(atlas_ne_authority_monitor_bind(m,&b),true);EQ(f->calls,9);EQ(f->held,true);
}
int main(void){
    fixture f;atlas_ne_authority_monitor m;atlas_ne_lease_observation o;
    bind_ok(&f,&m);
    for(unsigned i=0;i<100;i++){
        EQ(atlas_ne_authority_monitor_observe(&m,&o),true);EQ(o.authorized,true);
        EQ(o.id.lifetime,f.id.lifetime);EQ(o.id.lease,f.id.lease);EQ(o.id.session,f.id.session);EQ(f.calls,10+i);
    }
    EQ(f.captures,1);EQ(f.releases,0);
    // Actual sticky INVALID status: no cached ID and no resurrection.
    f.invalid=true;EQ(atlas_ne_authority_monitor_observe(&m,&o),true);blank(&o);
    f.invalid=false;unsigned n=f.calls;EQ(atlas_ne_authority_monitor_observe(&m,&o),false);blank(&o);EQ(f.calls,n);
    f.invalid=true;EQ(atlas_ne_authority_monitor_release(&m),true);EQ(f.held,false);EQ(f.releases,1);
    EQ(atlas_ne_authority_monitor_release(&m),false);EQ(f.calls,n+1);
    bind_ok(&f,&m);EQ(atlas_ne_authority_monitor_release(&m),true);EQ(f.held,false);
    EQ(atlas_ne_authority_monitor_observe(&m,&o),false);blank(&o);
    // Every bind exchange failure is sticky, no release guessed.
    for(unsigned at=1;at<=9;at++)for(unsigned result=1;result<=2;result++){
        setup(&f,&m);f.fail_at=at;f.fail=(atlas_ne_bus_result)result;atlas_ne_bus b=link(&f);
        EQ(atlas_ne_authority_monitor_bind(&m,&b),false);EQ(f.calls,at);
        EQ(atlas_ne_authority_monitor_observe(&m,&o),false);blank(&o);
        EQ(atlas_ne_authority_monitor_release(&m),false);EQ(f.calls,at);
    }
    // A definitive invalidation during identity read can be explicitly released.
    for(unsigned at=3;at<=9;at++){
        setup(&f,&m);f.invalid_at=at;atlas_ne_bus b=link(&f);
        EQ(atlas_ne_authority_monitor_bind(&m,&b),false);
        EQ(atlas_ne_authority_monitor_observe(&m,&o),false);blank(&o);
        EQ(atlas_ne_authority_monitor_release(&m),true);EQ(f.held,false);
    }
    setup(&f,&m);f.authorized=false;atlas_ne_bus b=link(&f);
    EQ(atlas_ne_authority_monitor_bind(&m,&b),false);EQ(f.calls,2);
    EQ(atlas_ne_authority_monitor_release(&m),true);
    // Bad signature, impossible status, zero identity, release loss.
    setup(&f,&m);f.bad_at=1;f.bad=0;b=link(&f);EQ(atlas_ne_authority_monitor_bind(&m,&b),false);EQ(f.calls,1);
    setup(&f,&m);f.bad_at=9;f.bad=1;b=link(&f);EQ(atlas_ne_authority_monitor_bind(&m,&b),false);EQ(atlas_ne_authority_monitor_release(&m),false);
    setup(&f,&m);f.id.lease=0;b=link(&f);EQ(atlas_ne_authority_monitor_bind(&m,&b),false);EQ(atlas_ne_authority_monitor_release(&m),false);
    bind_ok(&f,&m);f.bad_at=10;f.bad=0;EQ(atlas_ne_authority_monitor_observe(&m,&o),false);blank(&o);EQ(atlas_ne_authority_monitor_release(&m),false);
    bind_ok(&f,&m);f.bad_at=10;f.bad=1;EQ(atlas_ne_authority_monitor_release(&m),false);EQ(atlas_ne_authority_monitor_release(&m),false);
    bind_ok(&f,&m);f.invalid=true;EQ(atlas_ne_authority_monitor_observe(&m,&o),true);blank(&o);
    f.bad_at=11;f.bad=3;EQ(atlas_ne_authority_monitor_release(&m),false);EQ(atlas_ne_authority_monitor_release(&m),false);
    bind_ok(&f,&m);EQ(atlas_ne_authority_monitor_release(&m),true);b=link(&f);
    EQ(atlas_ne_authority_monitor_bind(&m,&b),false);EQ(f.calls,10);
    bind_ok(&f,&m);f.fail_at=10;f.fail=ATLAS_NE_BUS_UNCERTAIN;EQ(atlas_ne_authority_monitor_release(&m),false);EQ(f.calls,10);EQ(atlas_ne_authority_monitor_release(&m),false);EQ(f.calls,10);
    bind_ok(&f,&m);f.fail_at=10;f.fail=ATLAS_NE_BUS_REFUSED;EQ(atlas_ne_authority_monitor_observe(&m,&o),false);blank(&o);EQ(atlas_ne_authority_monitor_release(&m),false);
    bind_ok(&f,&m);f.reenter_at=10;EQ(atlas_ne_authority_monitor_observe(&m,&o),false);blank(&o);EQ(f.calls,10);EQ(atlas_ne_authority_monitor_release(&m),false);
    bind_ok(&f,&m);atlas_ne_authority_monitor_abandon(&m);EQ(atlas_ne_authority_monitor_release(&m),false);EQ(f.calls,9);
    printf("PASS retained authority monitor %u checks, one status word per observation\n",checks);return 0;
}
