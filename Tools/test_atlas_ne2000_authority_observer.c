/* Independent portable observation fixture. No device or network access. */
#include "atlas_ne2000_authority_observer.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define EQ(a,b) do { assert((a)==(b)); checks++; } while(0)
static unsigned checks;
typedef struct {
    unsigned calls,captures,releases,fail_at,reenter_at,invalidate_at;
    unsigned fault_at;uint32_t fault_status;
    atlas_ne_bus_result fail;
    atlas_ne_lease_observation live,snap;
    bool held,invalid;
    atlas_ne_authority_observer *object;
} fixture;
static atlas_ne_lease_observation identity(uint64_t lease){
    return (atlas_ne_lease_observation){{UINT64_C(0x1234567890abcdef),lease,UINT64_C(0x200000009)},true};
}
static uint32_t status(fixture*f){return f->held?(f->invalid?5:f->snap.authorized?3:1):0;}
static atlas_ne_bus_result bus(void *ctx,bool wr,uint8_t off,uint32_t value,uint32_t*out){
    fixture*f=ctx;f->calls++;*out=0;
    if(f->calls==f->fail_at)return f->fail;
    if(f->calls==f->reenter_at){
        atlas_ne_lease_observation blank=identity(99);
        EQ(atlas_ne_authority_observer_read(f->object,&blank),false);
        EQ(blank.authorized,false);EQ(blank.id.lease,0);
    }
    if(f->calls==f->invalidate_at&&f->held){f->invalid=true;f->live.id.lease++;}
    if(wr){
        EQ(off,0);if(value==1&&!f->held){f->snap=f->live;f->held=true;f->invalid=false;f->captures++;*out=status(f);}
        else if(value==2&&f->held){*out=status(f);f->held=false;f->invalid=false;f->releases++;}
        else return ATLAS_NE_BUS_REFUSED;
    }else if(off==0)*out=UINT32_C(0x4e413031);
    else if(off==1)*out=status(f);
    else if(off>=2&&off<8&&f->held){
        uint64_t ids[3]={f->snap.id.lifetime,f->snap.id.lease,f->snap.id.session};
        *out=f->invalid?0:(uint32_t)(ids[(off-2)/2]>>((off&1)*32));
    }else return ATLAS_NE_BUS_REFUSED;
    if(f->calls==f->fault_at)*out=f->fault_status;
    return ATLAS_NE_BUS_OK;
}
static atlas_ne_bus link(fixture*f){return (atlas_ne_bus){.context=f,.exchange=bus};}
static void blank(atlas_ne_lease_observation*o){
    EQ(o->authorized,false);EQ(o->id.lifetime,0);EQ(o->id.lease,0);EQ(o->id.session,0);
}
static void setup(fixture*f,atlas_ne_authority_observer*o){
    memset(f,0,sizeof(*f));memset(o,0,sizeof(*o));f->object=o;f->live=identity(UINT64_C(0x100000005));
    atlas_ne_bus b=link(f);EQ(atlas_ne_authority_observer_init(o,&b),true);EQ(f->calls,1);
}
int main(void){
    fixture f;atlas_ne_authority_observer o;atlas_ne_lease_observation obs;
    setup(&f,&o);EQ(atlas_ne_authority_observer_read(&o,&obs),true);
    EQ(obs.authorized,true);EQ(obs.id.lifetime,f.live.id.lifetime);EQ(obs.id.lease,f.live.id.lease);EQ(obs.id.session,f.live.id.session);
    EQ(f.calls,10);EQ(f.captures,1);EQ(f.releases,1);EQ(f.held,false);
    // Coherent inactive view deliberately does not publish retained IDs.
    f.live.authorized=false;obs=identity(99);EQ(atlas_ne_authority_observer_read(&o,&obs),true);blank(&obs);EQ(f.calls,13);
    f.live=identity(UINT64_C(0x100000007));EQ(atlas_ne_authority_observer_read(&o,&obs),true);EQ(obs.id.lease,f.live.id.lease);
    EQ(f.calls,22);
    // Invalidated snapshot at each intermediate transfer, including
    // release, must produce no authority. The released observer can
    // subsequently observe a genuinely new lease.
    for(unsigned at=3;at<=10;at++){
        setup(&f,&o);f.invalidate_at=at;obs=identity(99);
        EQ(atlas_ne_authority_observer_read(&o,&obs),false);blank(&obs);
        EQ(o.active,true);EQ(f.held,false);EQ(f.releases,1);f.invalidate_at=0;
        EQ(atlas_ne_authority_observer_read(&o,&obs),true);EQ(obs.id.lease,f.live.id.lease);
    }
    // Bad protocol signature is never accepted as observer aperture.
    memset(&f,0,sizeof f);memset(&o,0,sizeof o);f.object=&o;f.live=identity(5);
    f.fault_at=1;f.fault_status=UINT32_C(0x4e4f3031);atlas_ne_bus wrong=link(&f);
    EQ(atlas_ne_authority_observer_init(&o,&wrong),false);EQ(o.active,false);EQ(f.calls,1);
    // Every exchange failure including probe and final release is sticky.
    for(unsigned k=1;k<=10;k++)for(unsigned result=1;result<=2;result++){
        memset(&f,0,sizeof f);memset(&o,0,sizeof o);f.object=&o;f.live=identity(5);
        f.fail_at=k;f.fail=(atlas_ne_bus_result)result;atlas_ne_bus b=link(&f);
        EQ(atlas_ne_authority_observer_init(&o,&b),k!=1);
        if(k!=1){obs=identity(99);EQ(atlas_ne_authority_observer_read(&o,&obs),false);blank(&obs);}
        EQ(o.active,false);EQ(f.calls,k);
        obs=identity(99);EQ(atlas_ne_authority_observer_read(&o,&obs),false);blank(&obs);EQ(f.calls,k);
        EQ(atlas_ne_authority_observer_init(&o,&b),false);EQ(f.calls,k);
    }
    // Malformed status reserved bits / impossible transition / absent.
    const uint32_t bad[]={0,2,4,7,9,UINT32_MAX};
    for(unsigned at=2;at<=3;at++)for(unsigned i=0;i<sizeof bad/sizeof bad[0];i++){
        setup(&f,&o);f.fault_at=at;f.fault_status=bad[i];obs=identity(99);
        EQ(atlas_ne_authority_observer_read(&o,&obs),false);blank(&obs);EQ(o.active,false);EQ(f.calls,at);
    }
    setup(&f,&o);f.fault_at=3;f.fault_status=1;obs=identity(99); /* 3 -> 1 impossible */
    EQ(atlas_ne_authority_observer_read(&o,&obs),false);blank(&obs);EQ(o.active,false);
    setup(&f,&o);f.live.authorized=false;f.fault_at=3;f.fault_status=3;obs=identity(99);
    EQ(atlas_ne_authority_observer_read(&o,&obs),false);blank(&obs);EQ(o.active,false);
    setup(&f,&o);f.fault_at=10;f.fault_status=1;obs=identity(99);
    EQ(atlas_ne_authority_observer_read(&o,&obs),false);blank(&obs);EQ(o.active,false);EQ(f.calls,10);
    setup(&f,&o);f.live.id.lifetime=0;obs=identity(99);
    EQ(atlas_ne_authority_observer_read(&o,&obs),false);blank(&obs);EQ(o.active,false);
    // Reentrant callback cannot let outer call publish anything.
    for(unsigned at=2;at<=10;at++){
        setup(&f,&o);f.reenter_at=at;obs=identity(99);
        EQ(atlas_ne_authority_observer_read(&o,&obs),false);blank(&obs);
        EQ(o.active,false);EQ(f.calls,at);
    }
    setup(&f,&o);EQ(atlas_ne_authority_observer_read(&o,NULL),false);EQ(f.calls,1);
    atlas_ne_authority_observer_close(&o);obs=identity(99);
    EQ(atlas_ne_authority_observer_read(&o,&obs),false);blank(&obs);EQ(f.calls,1);
    printf("PASS portable authority observation %u checks, all failures fail closed\n",checks);
    return 0;
}
