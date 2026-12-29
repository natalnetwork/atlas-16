/* Exact portable provider fixture, never opens a device. */
#include "atlas_ne2000_bus_guard.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define EQ(a,b) do { assert((a)==(b)); checks++; } while(0)
static unsigned checks;
static const atlas_ne_lease_id id={UINT64_C(0x1234567812345678),UINT64_C(0x1122334455667788),UINT64_C(0x2233445566778899)};
typedef struct {
 atlas_ne_lease_observation obs;bool known,lose_on_transfer,unknown_after,recursive_observe,recursive_transfer,close_during;
 atlas_ne_bus_result result;unsigned observe_count,transfer_count;atlas_ne_bus_guard *guard;
} fixture;
static bool observe(void*ctx,atlas_ne_lease_observation*out){fixture*f=ctx;f->observe_count++;
 if(f->recursive_observe){f->recursive_observe=false;atlas_ne_bus b=atlas_ne_bus_guard_view(f->guard);uint32_t value=0;EQ(b.exchange(b.context,false,0,0,&value),ATLAS_NE_BUS_REFUSED);}
 if(!f->known)return false;
 *out=f->obs;return true;
}
static atlas_ne_bus_result transfer(void*ctx,const atlas_ne_lease_id*expected,bool wr,uint8_t offset,uint32_t data,uint32_t*read){
 fixture*f=ctx;f->transfer_count++;EQ(expected->lifetime,id.lifetime);EQ(expected->lease,id.lease);EQ(expected->session,id.session);EQ(offset<64,true);
 if(wr)EQ(data,0xdeadbeef);else *read=0x4e4f3031;
 if(f->recursive_transfer){atlas_ne_bus b=atlas_ne_bus_guard_view(f->guard);uint32_t v=0;EQ(b.exchange(b.context,false,0,0,&v),ATLAS_NE_BUS_REFUSED);}
 if(f->lose_on_transfer)f->obs.id.lease++;
 if(f->unknown_after)f->known=false;
 if(f->close_during)atlas_ne_bus_guard_close(f->guard);
 return f->result;
}
static atlas_ne_bus_provider setup(fixture*f,atlas_ne_bus_guard*g){*g=(atlas_ne_bus_guard){0};*f=(fixture){.obs={.id=id,.authorized=true},.known=true,.result=ATLAS_NE_BUS_OK,.guard=g};return (atlas_ne_bus_provider){.context=f,.observe=observe,.transfer=transfer};}
static atlas_ne_bus fresh(fixture*f,atlas_ne_bus_guard*g){atlas_ne_bus_provider p=setup(f,g);EQ(atlas_ne_bus_guard_bind(g,&p,id),true);EQ(f->observe_count,1);EQ(atlas_ne_bus_guard_bind(g,&p,id),false);return atlas_ne_bus_guard_view(g);}
int main(void){
 fixture f;atlas_ne_bus_guard g;atlas_ne_bus b=fresh(&f,&g);uint32_t v=0xaaaaaaaa;
 EQ(atlas_ne_probe(&b,false),ATLAS_NE_OK);EQ(f.observe_count,3);EQ(f.transfer_count,1);
 EQ(b.exchange(b.context,true,0x10,0xdeadbeef,&v),ATLAS_NE_BUS_OK);EQ(v,0xaaaaaaaa);EQ(f.transfer_count,2);EQ(f.observe_count,5);
 EQ(b.exchange(b.context,false,64,0,&v),ATLAS_NE_BUS_REFUSED);EQ(f.transfer_count,2);EQ(g.active,true);
 EQ(b.exchange(b.context,false,0,0,NULL),ATLAS_NE_BUS_REFUSED);EQ(f.transfer_count,2);
 f.result=ATLAS_NE_BUS_REFUSED;EQ(b.exchange(b.context,false,1,0,&v),ATLAS_NE_BUS_REFUSED);EQ(v,0xaaaaaaaa);EQ(g.active,true);
 f.result=ATLAS_NE_BUS_UNCERTAIN;EQ(b.exchange(b.context,false,1,0,&v),ATLAS_NE_BUS_UNCERTAIN);EQ(v,0xaaaaaaaa);EQ(g.active,true);
 f.result=ATLAS_NE_BUS_OK;EQ(b.exchange(b.context,false,1,0,&v),ATLAS_NE_BUS_OK);EQ(v,0x4e4f3031);EQ(f.transfer_count,5);
 // Wrong prior lifetime, generation, session or withdrawn/unknown authority: no transfer.
 for(unsigned i=0;i<5;i++){
  b=fresh(&f,&g);v=0xaaaaaaaa;
  if(i==0)f.obs.id.lifetime++;
  if(i==1)f.obs.id.lease++;
  if(i==2)f.obs.id.session++;
  if(i==3)f.obs.authorized=false;
  if(i==4)f.known=false;
  EQ(b.exchange(b.context,false,0,0,&v),ATLAS_NE_BUS_REFUSED);EQ(v,0xaaaaaaaa);EQ(f.transfer_count,0);EQ(g.active,false);EQ(g.reason,ATLAS_NE_GUARD_AUTHORITY);
  f.obs.id=id;f.obs.authorized=true;f.known=true;EQ(b.exchange(b.context,false,0,0,&v),ATLAS_NE_BUS_REFUSED);EQ(f.transfer_count,0);
 }
 // Authority lost after potentially accepted transfer: hide even successful read and stop.
 b=fresh(&f,&g);v=0xaaaaaaaa;f.lose_on_transfer=true;EQ(b.exchange(b.context,false,0,0,&v),ATLAS_NE_BUS_UNCERTAIN);EQ(v,0xaaaaaaaa);EQ(f.transfer_count,1);EQ(g.reason,ATLAS_NE_GUARD_AUTHORITY);EQ(g.active,false);
 EQ(b.exchange(b.context,false,0,0,&v),ATLAS_NE_BUS_REFUSED);EQ(f.transfer_count,1);
 b=fresh(&f,&g);v=0xaaaaaaaa;f.unknown_after=true;EQ(b.exchange(b.context,true,0,0xdeadbeef,&v),ATLAS_NE_BUS_UNCERTAIN);EQ(v,0xaaaaaaaa);EQ(g.active,false);
 b=fresh(&f,&g);f.lose_on_transfer=true;f.result=ATLAS_NE_BUS_REFUSED;EQ(b.exchange(b.context,false,0,0,&v),ATLAS_NE_BUS_REFUSED);EQ(g.active,false);
 b=fresh(&f,&g);f.result=(atlas_ne_bus_result)99;EQ(b.exchange(b.context,false,0,0,&v),ATLAS_NE_BUS_UNCERTAIN);EQ(g.reason,ATLAS_NE_GUARD_PROVIDER);EQ(g.active,false);EQ(v,0xaaaaaaaa);
 b=fresh(&f,&g);f.recursive_observe=true;EQ(b.exchange(b.context,false,0,0,&v),ATLAS_NE_BUS_REFUSED);EQ(f.transfer_count,0);EQ(g.reason,ATLAS_NE_GUARD_REENTRANT);
 b=fresh(&f,&g);f.recursive_transfer=true;EQ(b.exchange(b.context,false,0,0,&v),ATLAS_NE_BUS_UNCERTAIN);EQ(f.transfer_count,1);EQ(g.reason,ATLAS_NE_GUARD_REENTRANT);EQ(v,0xaaaaaaaa);
 b=fresh(&f,&g);f.close_during=true;EQ(b.exchange(b.context,false,0,0,&v),ATLAS_NE_BUS_UNCERTAIN);EQ(g.reason,ATLAS_NE_GUARD_CLOSED);
 b=fresh(&f,&g);atlas_ne_bus_guard_close(&g);EQ(b.exchange(b.context,false,0,0,&v),ATLAS_NE_BUS_REFUSED);EQ(f.transfer_count,0);EQ(g.reason,ATLAS_NE_GUARD_CLOSED);
 atlas_ne_bus_provider p=setup(&f,&g);f.known=false;EQ(atlas_ne_bus_guard_bind(&g,&p,id),false);EQ(g.active,false);f.known=true;EQ(atlas_ne_bus_guard_bind(&g,&p,id),false);EQ(f.transfer_count,0);
 p=setup(&f,&g);atlas_ne_lease_id bad=id;bad.lease=0;EQ(atlas_ne_bus_guard_bind(&g,&p,bad),false);EQ(f.observe_count,0);
 p=setup(&f,&g);f.recursive_observe=true;EQ(atlas_ne_bus_guard_bind(&g,&p,id),false);EQ(g.reason,ATLAS_NE_GUARD_REENTRANT);EQ(f.transfer_count,0);
 b=atlas_ne_bus_guard_view(NULL);EQ(b.exchange(b.context,false,0,0,&v),ATLAS_NE_BUS_REFUSED);
 // No known read-data publication for invalid provider outcome or post-loss.
 b=fresh(&f,&g);v=0xaaaaaaaa;f.unknown_after=true;f.result=ATLAS_NE_BUS_UNCERTAIN;EQ(b.exchange(b.context,false,0,0,&v),ATLAS_NE_BUS_UNCERTAIN);EQ(v,0xaaaaaaaa);EQ(g.active,false);
 printf("PASS NE2000 C per-word lease guard %u exact provider checks\n",checks);return 0;
}
