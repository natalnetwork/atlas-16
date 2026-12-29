#include "atlas_ne2000_bus_guard.h"

static bool id_equal(atlas_ne_lease_id a,atlas_ne_lease_id b){
    return a.lifetime==b.lifetime&&a.lease==b.lease&&a.session==b.session;
}
static void stop(atlas_ne_bus_guard*g,atlas_ne_guard_reason reason){
    g->active=false;if(g->reason==ATLAS_NE_GUARD_NONE)g->reason=reason;
}
static bool matches(atlas_ne_bus_guard*g){
    atlas_ne_lease_observation o={0};
    return g->provider.observe(g->provider.context,&o)&&o.authorized&&id_equal(o.id,g->id);
}
bool atlas_ne_bus_guard_bind(atlas_ne_bus_guard*g,const atlas_ne_bus_provider*p,atlas_ne_lease_id id){
    if(!g||!p||g->initialized||!p->observe||!p->transfer||!id.lifetime||!id.lease||!id.session)return false;
    atlas_ne_bus_provider provider=*p;
    *g=(atlas_ne_bus_guard){.provider=provider,.id=id,.initialized=true,.active=true,.busy=true};
    if(!matches(g)&&g->active)stop(g,ATLAS_NE_GUARD_AUTHORITY);
    g->busy=false;return g->active;
}
static atlas_ne_bus_result exchange_guarded(void*context,bool write,uint8_t offset,uint32_t write_data,uint32_t*read_data){
    atlas_ne_bus_guard*g=context;
    if(!g||!g->initialized||!g->active)return ATLAS_NE_BUS_REFUSED;
    if(g->busy){stop(g,ATLAS_NE_GUARD_REENTRANT);return ATLAS_NE_BUS_REFUSED;}
    if(offset>=64||(!write&&!read_data))return ATLAS_NE_BUS_REFUSED;
    g->busy=true;
    // Lost authority before the underlying call: no word was offered.
    if(!matches(g)&&g->active)stop(g,ATLAS_NE_GUARD_AUTHORITY);
    if(!g->active){g->busy=false;return ATLAS_NE_BUS_REFUSED;}
    uint32_t word=0;
    atlas_ne_bus_result result=g->provider.transfer(g->provider.context,&g->id,write,offset,write_data,&word);
    // Provider must have independently enforced the exact tag at the real
    // transfer edge. Even a successful reply is not disclosed if authority
    // was lost before observation. No replay or fabricated success.
    if(result!=ATLAS_NE_BUS_OK&&result!=ATLAS_NE_BUS_REFUSED&&result!=ATLAS_NE_BUS_UNCERTAIN){
        stop(g,ATLAS_NE_GUARD_PROVIDER);result=ATLAS_NE_BUS_UNCERTAIN;
    }
    if(g->active&&!matches(g)&&g->active)stop(g,ATLAS_NE_GUARD_AUTHORITY);
    g->busy=false;
    if(!g->active)return result==ATLAS_NE_BUS_REFUSED?ATLAS_NE_BUS_REFUSED:ATLAS_NE_BUS_UNCERTAIN;
    if(result==ATLAS_NE_BUS_OK&&!write)*read_data=word;
    // A provider-reported uncertain bus outcome under known continuous
    // authority can be explicitly reconciled by the higher packet runner.
    // This guard itself never retries an operation.
    return result;
}
atlas_ne_bus atlas_ne_bus_guard_view(atlas_ne_bus_guard*g){return (atlas_ne_bus){.context=g,.exchange=exchange_guarded};}
void atlas_ne_bus_guard_close(atlas_ne_bus_guard*g){if(g&&g->initialized)stop(g,ATLAS_NE_GUARD_CLOSED);}
