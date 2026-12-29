#ifndef NE2000_LANE_TEST_FIXTURE_H
#define NE2000_LANE_TEST_FIXTURE_H
/* Scripted independent register fixture; exact command and view operations.
 * No physical access. The production packet codec/runner is exercised. */
#include "atlas_ne2000_lane_service.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define EQ(a,b) do { assert((a)==(b)); checks++; } while(0)
static unsigned checks;
static const uint64_t gen=UINT64_C(0x100000005),session=UINT64_C(0xdecafbadabcd0001),key=UINT64_C(0x1234567800000042);
typedef struct {unsigned lane,op,ix;uint64_t token;uint32_t data,out;bool accepted;uint8_t result;} expected;
typedef struct {
 expected script[25000];unsigned n,p,acks,busops,stage,mask;
 uint32_t staged[6],retained[6],response[6];uint8_t state;
 bool has,response_valid;unsigned uncertain_control;
} fixture;
static void add(fixture*f,unsigned lane,uint64_t tok,unsigned op,unsigned ix,uint32_t data,bool ok,uint32_t out,uint8_t result){
 assert(f->n<25000);f->script[f->n++]=(expected){lane,op,ix,tok,data,out,ok,result};
}
static void put(uint32_t*w,unsigned at,unsigned n,uint64_t v){for(unsigned i=0;i<n;i++)if((v>>i)&1)w[(at+i)/32]|=1u<<((at+i)%32);}
static void encode_reply(const expected*e,uint32_t*w){
 memset(w,0,24);put(w,0,2,e->result);put(w,2,32,e->out);put(w,34,1,e->accepted);
 put(w,35,16,e->ix);put(w,51,4,e->op);put(w,55,64,e->token);put(w,119,64,session);put(w,183,3,e->lane);
}
static atlas_ne_bus_result exchange(void*ctx,bool write,uint8_t offset,uint32_t data,uint32_t*out){
 fixture*f=ctx;f->busops++;
 if(!write){
  if(offset==0x20)*out=f->state|(f->response_valid?8:0)|(f->has?16:0);
  else if(offset>=0x21&&offset<=0x26)*out=f->retained[offset-0x21];
  else if(offset>=0x27&&offset<=0x2c)*out=f->response[offset-0x27];
  else assert(0);
  return ATLAS_NE_BUS_OK;
 }
 if(offset>=0x10&&offset<=0x15){EQ(f->stage!=0,true);unsigned i=offset-0x10;EQ((f->mask>>i)&1,0);f->staged[i]=data;f->mask|=1u<<i;return ATLAS_NE_BUS_OK;}
 EQ(offset,0);
 if(data==1||data==4){EQ(f->stage,0);f->stage=data;f->mask=0;return ATLAS_NE_BUS_OK;}
 if(data==3)return ATLAS_NE_BUS_OK;
 if(data==2){
  EQ(f->stage,1);EQ(f->mask,63);EQ(f->state,0);assert(f->p<f->n);
  expected*e=&f->script[f->p++];atlas_ne_packet_request q;EQ(atlas_ne_packet_decode(f->staged,&q),ATLAS_NE_OK);
  EQ(q.lane,e->lane);EQ(q.token,e->token);EQ(q.op,e->op);EQ(q.index,e->ix);EQ(q.data,e->data);EQ(q.session,session);
  memcpy(f->retained,f->staged,24);encode_reply(e,f->response);f->state=2;f->has=f->response_valid=true;f->stage=0;
 }else if(data==5){
  EQ(f->stage,4);EQ(f->mask,63);EQ(f->state,2);EQ(memcmp(f->retained,f->staged,24),0);f->state=0;f->stage=0;f->acks++;
 }else assert(0);
 if(f->uncertain_control==data){f->uncertain_control=0;return ATLAS_NE_BUS_UNCERTAIN;}
 return ATLAS_NE_BUS_OK;
}
static void command(fixture*f,unsigned lane,uint64_t token,const uint32_t*w,unsigned count,unsigned verdict,bool poll){
 add(f,lane,token,0,0,0,true,0,0);
 for(unsigned i=0;i<count;i++)add(f,lane,token,1,i,w[i],true,0,0);
 add(f,lane,token,2,0,0,true,0,0);
 if(poll)add(f,lane,token,8,0,0,false,0,0);
 add(f,lane,token,8,0,0,true,0,(uint8_t)verdict);
 if(verdict<3)add(f,lane,token,3,0,0,true,0,0);
}
static void view(fixture*f,unsigned lane,uint64_t token,const uint32_t*w,bool accept,bool release){
 add(f,lane,token,0,0,0,accept,0,0);
 if(accept){for(unsigned i=0;i<3;i++)add(f,lane,token,1,i,0,true,w[i],0);if(release)add(f,lane,token,2,0,0,true,0,0);}
}
#endif
