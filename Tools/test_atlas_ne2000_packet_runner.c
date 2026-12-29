/* Exact bus fixture. No live I/O or fake authorization. */
#include "atlas_ne2000_packet_runner.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define EQ(a,b) do { assert((a)==(b)); checks++; } while(0)
static unsigned checks;
static const uint32_t reqgold[6]={0x12345678u,0xdefd9abcu,0x56789abcu,0x21001234u,0xa9876543u,0x005fedcbu};
static const uint32_t rspgold[6]={0x7ab6fbbeu,0xf7ecd5e7u,0xb3c4d5e6u,0x080091a2u,0x4c3b2a19u,0x02ff6e5du};
static const uint32_t zeros[6]={0};
static const atlas_ne_packet_request req={.data=0x12345678,.index=0x9abc,.op=13,.token=UINT64_C(0x0123456789abcdef),.session=UINT64_C(0xfedcba9876543210),.lane=5};
#define SESSION UINT64_C(0xfedcba9876543210)
#define GEN UINT64_C(0x100000005)
typedef struct{bool write;uint8_t offset;uint32_t data;atlas_ne_bus_result result;} operation;
typedef struct{operation ops[128];unsigned n,p;} fixture;
static void add(fixture*f,bool w,uint8_t o,uint32_t d,atlas_ne_bus_result r){assert(f->n<128);f->ops[f->n++]=(operation){w,o,d,r};}
static void wr(fixture*f,uint8_t o,uint32_t d){add(f,true,o,d,ATLAS_NE_BUS_OK);}
static void rd(fixture*f,uint8_t o,uint32_t d){add(f,false,o,d,ATLAS_NE_BUS_OK);}
static atlas_ne_bus_result exchange(void*ctx,bool w,uint8_t offset,uint32_t d,uint32_t*out){fixture*f=ctx;assert(f->p<f->n);operation*a=&f->ops[f->p++];EQ(w,a->write);EQ(offset,a->offset);if(w)EQ(d,a->data);else if(a->result==ATLAS_NE_BUS_OK)*out=a->data;return a->result;}
static void end(fixture*f){EQ(f->n,f->p);memset(f,0,sizeof(*f));}
static void capture(fixture*f,unsigned status,const uint32_t*q,const uint32_t*r){wr(f,0,3);rd(f,0x20,status);for(unsigned i=0;i<6;i++)rd(f,0x21+i,q[i]);for(unsigned i=0;i<6;i++)rd(f,0x27+i,r[i]);}
static void stage(fixture*f,unsigned begin,unsigned commit,atlas_ne_bus_result result){wr(f,0,begin);for(unsigned i=0;i<6;i++)wr(f,0x10+i,reqgold[i]);add(f,true,0,commit,result);}
static void begin(atlas_ne_packet_runner*r,unsigned budget){*r=(atlas_ne_packet_runner){0};EQ(atlas_ne_runner_begin(r,GEN,SESSION,&req,budget),true);EQ(r->state,ATLAS_NE_RUN_BEGIN);}
static atlas_ne_run_state step(atlas_ne_packet_runner*r,atlas_ne_bus*b){return atlas_ne_runner_step(r,b,GEN,SESSION);}
int main(void){
 fixture f={0};atlas_ne_bus b={.context=&f,.exchange=exchange};atlas_ne_packet_runner r={0};atlas_ne_packet_response p={0};
 EQ(atlas_ne_runner_begin(&r,0,SESSION,&req,10),false);EQ(atlas_ne_runner_begin(&r,GEN,SESSION+1,&req,10),false);EQ(atlas_ne_runner_begin(&r,GEN,SESSION,&req,0),false);
 begin(&r,8);EQ(atlas_ne_runner_begin(&r,GEN,SESSION,&req,8),false);EQ(atlas_ne_runner_result(&r,&p),false);
 capture(&f,0,zeros,zeros);stage(&f,1,2,ATLAS_NE_BUS_OK);EQ(step(&r,&b),ATLAS_NE_RUN_WAIT);end(&f);
 capture(&f,17,reqgold,zeros);EQ(step(&r,&b),ATLAS_NE_RUN_WAIT);end(&f);
 capture(&f,26,reqgold,rspgold);EQ(step(&r,&b),ATLAS_NE_RUN_ACK);end(&f);EQ(atlas_ne_runner_result(&r,&p),false);
 capture(&f,26,reqgold,rspgold);stage(&f,4,5,ATLAS_NE_BUS_OK);EQ(step(&r,&b),ATLAS_NE_RUN_DONE);end(&f);EQ(atlas_ne_runner_result(&r,&p),true);EQ(p.data,0xdeadbeef);EQ(p.token,req.token);EQ(p.result,2);
 EQ(atlas_ne_runner_begin(&r,GEN+1,SESSION,&req,8),false);EQ(atlas_ne_runner_begin(&r,GEN,SESSION,&req,8),true);capture(&f,24,reqgold,rspgold);stage(&f,1,2,ATLAS_NE_BUS_UNCERTAIN);EQ(step(&r,&b),ATLAS_NE_RUN_WAIT);end(&f);
 capture(&f,26,reqgold,rspgold);EQ(step(&r,&b),ATLAS_NE_RUN_ACK);end(&f);
 capture(&f,26,reqgold,rspgold);stage(&f,4,5,ATLAS_NE_BUS_UNCERTAIN);EQ(step(&r,&b),ATLAS_NE_RUN_ACK_CHECK);end(&f);
 capture(&f,24,reqgold,rspgold);EQ(step(&r,&b),ATLAS_NE_RUN_DONE);end(&f);EQ(atlas_ne_runner_result(&r,&p),true);
 // If uncertain submission sees only old idle history it is NOT evidence of a new operation.
 begin(&r,8);capture(&f,24,reqgold,rspgold);stage(&f,1,2,ATLAS_NE_BUS_UNCERTAIN);EQ(step(&r,&b),ATLAS_NE_RUN_WAIT);end(&f);
 capture(&f,24,reqgold,rspgold);EQ(step(&r,&b),ATLAS_NE_RUN_FAULT);end(&f);EQ(atlas_ne_runner_result(&r,&p),false);EQ(atlas_ne_runner_begin(&r,GEN,SESSION,&req,10),false);EQ(step(&r,&b),ATLAS_NE_RUN_FAULT);end(&f);
 // Generation changed, no bus activity; even after a retained reply cannot acknowledge.
 begin(&r,8);capture(&f,0,zeros,zeros);stage(&f,1,2,ATLAS_NE_BUS_OK);EQ(step(&r,&b),ATLAS_NE_RUN_WAIT);end(&f);
 capture(&f,26,reqgold,rspgold);EQ(step(&r,&b),ATLAS_NE_RUN_ACK);end(&f);
 EQ(atlas_ne_runner_step(&r,&b,GEN+1,SESSION),ATLAS_NE_RUN_FAULT);end(&f);
 // Refuse to intervene in a pre-existing owner, even if its key matches.
 begin(&r,8);capture(&f,26,reqgold,rspgold);EQ(step(&r,&b),ATLAS_NE_RUN_FAULT);end(&f);
 // Wrong request data despite same full identity; no ACK.
 begin(&r,8);capture(&f,0,zeros,zeros);stage(&f,1,2,ATLAS_NE_BUS_OK);EQ(step(&r,&b),ATLAS_NE_RUN_WAIT);end(&f);
 uint32_t bad[6];memcpy(bad,reqgold,sizeof(bad));bad[0]^=1;capture(&f,26,bad,rspgold);EQ(step(&r,&b),ATLAS_NE_RUN_FAULT);end(&f);
 // Lost reply is not a successful retirement.
 begin(&r,8);capture(&f,0,zeros,zeros);stage(&f,1,2,ATLAS_NE_BUS_OK);EQ(step(&r,&b),ATLAS_NE_RUN_WAIT);end(&f);
 capture(&f,28,reqgold,rspgold);EQ(step(&r,&b),ATLAS_NE_RUN_FAULT);end(&f);
 // Uncertain ACK with still-live exact reply must never repeat ACK.
 begin(&r,8);capture(&f,0,zeros,zeros);stage(&f,1,2,ATLAS_NE_BUS_OK);EQ(step(&r,&b),ATLAS_NE_RUN_WAIT);end(&f);
 capture(&f,26,reqgold,rspgold);EQ(step(&r,&b),ATLAS_NE_RUN_ACK);end(&f);
 capture(&f,26,reqgold,rspgold);stage(&f,4,5,ATLAS_NE_BUS_UNCERTAIN);EQ(step(&r,&b),ATLAS_NE_RUN_ACK_CHECK);end(&f);
 capture(&f,26,reqgold,rspgold);EQ(step(&r,&b),ATLAS_NE_RUN_FAULT);end(&f);EQ(step(&r,&b),ATLAS_NE_RUN_FAULT);end(&f);
 // Partial stage ambiguity is observed but never replayed.
 begin(&r,8);capture(&f,0,zeros,zeros);wr(&f,0,1);wr(&f,0x10,reqgold[0]);add(&f,true,0x11,reqgold[1],ATLAS_NE_BUS_UNCERTAIN);
 EQ(step(&r,&b),ATLAS_NE_RUN_WAIT);end(&f);capture(&f,0,zeros,zeros);EQ(step(&r,&b),ATLAS_NE_RUN_FAULT);end(&f);
 // Known submit refusal no retry, invalid capture no transition to ACK.
 begin(&r,8);capture(&f,0,zeros,zeros);stage(&f,1,2,ATLAS_NE_BUS_REFUSED);EQ(step(&r,&b),ATLAS_NE_RUN_FAULT);end(&f);EQ(r.error,ATLAS_NE_REFUSED);
 begin(&r,8);capture(&f,0,zeros,zeros);stage(&f,1,2,ATLAS_NE_BUS_OK);EQ(step(&r,&b),ATLAS_NE_RUN_WAIT);end(&f);
 memcpy(bad,rspgold,sizeof(bad));bad[4]^=1;capture(&f,26,reqgold,bad);EQ(step(&r,&b),ATLAS_NE_RUN_FAULT);end(&f);EQ(r.error,ATLAS_NE_INVALID);
 // ACK pre-capture wrong echoes; absence/changed history after uncertain ACK.
 begin(&r,8);capture(&f,0,zeros,zeros);stage(&f,1,2,ATLAS_NE_BUS_OK);EQ(step(&r,&b),ATLAS_NE_RUN_WAIT);end(&f);
 capture(&f,26,reqgold,rspgold);EQ(step(&r,&b),ATLAS_NE_RUN_ACK);end(&f);
 memcpy(bad,rspgold,sizeof(bad));bad[0]^=4;capture(&f,26,reqgold,bad);EQ(step(&r,&b),ATLAS_NE_RUN_FAULT);end(&f);
 begin(&r,8);capture(&f,0,zeros,zeros);stage(&f,1,2,ATLAS_NE_BUS_OK);EQ(step(&r,&b),ATLAS_NE_RUN_WAIT);end(&f);
 capture(&f,26,reqgold,rspgold);EQ(step(&r,&b),ATLAS_NE_RUN_ACK);end(&f);
 capture(&f,26,reqgold,rspgold);stage(&f,4,5,ATLAS_NE_BUS_UNCERTAIN);EQ(step(&r,&b),ATLAS_NE_RUN_ACK_CHECK);end(&f);
 capture(&f,24,reqgold,bad);EQ(step(&r,&b),ATLAS_NE_RUN_FAULT);end(&f);
 // Exact history gone due reset: never treat as retired even if generation caller forgot to change.
 begin(&r,8);capture(&f,0,zeros,zeros);stage(&f,1,2,ATLAS_NE_BUS_OK);EQ(step(&r,&b),ATLAS_NE_RUN_WAIT);end(&f);
 capture(&f,26,reqgold,rspgold);EQ(step(&r,&b),ATLAS_NE_RUN_ACK);end(&f);
 capture(&f,26,reqgold,rspgold);stage(&f,4,5,ATLAS_NE_BUS_UNCERTAIN);EQ(step(&r,&b),ATLAS_NE_RUN_ACK_CHECK);end(&f);
 capture(&f,0,zeros,zeros);EQ(step(&r,&b),ATLAS_NE_RUN_FAULT);end(&f);
 begin(&r,8);EQ(atlas_ne_runner_step(&r,&b,GEN,SESSION+1),ATLAS_NE_RUN_FAULT);end(&f);
 // Budget exhaustion no new bus call or recovery.
 begin(&r,1);capture(&f,0,zeros,zeros);stage(&f,1,2,ATLAS_NE_BUS_OK);EQ(step(&r,&b),ATLAS_NE_RUN_WAIT);end(&f);EQ(step(&r,&b),ATLAS_NE_RUN_FAULT);end(&f);
 printf("PASS bounded NE2000 C packet runner %u exact bus/state checks\n",checks);return 0;
}
