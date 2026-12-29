/* Explicit local diagnostic queue across actual production frame/lanes/packet runner. */
#include "ne2000_lane_test_fixture.h"
#include "atlas_ne2000_frame_service.h"
#include "atlas_ne2000_offline_loop.h"
static uint8_t sample(unsigned i){return (uint8_t)((i*13)^0xb7);}
static void tx_cmd(fixture*f,uint64_t token,uint64_t ticket,unsigned op,unsigned ix,bool success){uint32_t w[3]={(uint32_t)ticket,(uint32_t)(ticket>>32),ix|((unsigned)success<<16)|(op<<17)};command(f,1,token,w,3,1,false);}
static void rx_cmd(fixture*f,uint64_t token,uint64_t seq,unsigned op,unsigned len,unsigned ix,unsigned data,bool final,unsigned result){uint32_t w[4]={(uint32_t)seq,(uint32_t)(seq>>32),len|(ix<<16),data|((unsigned)final<<8)|(op<<9)};command(f,0,token,w,4,result,false);}
static void tx_script(fixture*f,uint64_t ticket,unsigned len){uint32_t w[3]={(uint32_t)ticket,(uint32_t)(ticket>>32),len};view(f,3,1,w,true,true);for(unsigned i=0;i<len;i++){tx_cmd(f,i+1,ticket,0,i,false);w[2]=i|((uint32_t)sample(i)<<16);view(f,4,i+1,w,true,true);}tx_cmd(f,len+1,ticket,1,0,false);}
static void rx_script(fixture*f,unsigned len){rx_cmd(f,1,1,0,len,0,0,false,1);for(unsigned i=0;i<len;i++)rx_cmd(f,i+2,1,1,len,i,sample(i),i==len-1,1);rx_cmd(f,len+2,1,2,len,0,0,false,1);uint32_t w[3]={1,0,7};view(f,2,1,w,true,true);rx_cmd(f,len+3,1,4,0,0,0,false,1);}
static atlas_ne_frame_state drive(atlas_ne_frame_service*s,fixture*f){atlas_ne_bus b={.context=f,.exchange=exchange};unsigned n=0;while((s->state>=ATLAS_NE_FRAME_TX_DESCRIPTOR&&s->state<=ATLAS_NE_FRAME_TX_RELEASE)||s->state==ATLAS_NE_FRAME_TX_COMPLETE||(s->state>=ATLAS_NE_FRAME_RX_BEGIN&&s->state<=ATLAS_NE_FRAME_RX_ACK)){assert(n++<150000);atlas_ne_frame_step(s,&b,gen,session);}EQ(f->p,f->n);EQ(f->acks,f->n);return s->state;}
static void init(atlas_ne_offline_loop*l,atlas_ne_frame_service*s,fixture*f){memset(l,0,sizeof(*l));memset(s,0,sizeof(*s));memset(f,0,sizeof(*f));EQ(atlas_ne_loop_init(l,gen,session),true);EQ(atlas_ne_loop_init(l,gen,session),false);EQ(atlas_ne_frame_init(s,gen,session),true);}
int main(void){
 static fixture f;atlas_ne_offline_loop l;atlas_ne_frame_service s;atlas_ne_tx_result tx;atlas_ne_rx_result rx;
 init(&l,&s,&f);EQ(atlas_ne_loop_to_rx(&l,&s,gen,session,1000),ATLAS_NE_LOOP_EMPTY);EQ(atlas_ne_loop_from_tx(&l,&s,gen,session),ATLAS_NE_LOOP_REFUSED);
 tx_script(&f,key,60);EQ(atlas_ne_loop_start_tx(&l,&s,gen,session,10000),true);EQ(drive(&s,&f),ATLAS_NE_FRAME_TX_HANDOFF);
 EQ(atlas_ne_loop_from_tx(&l,&s,gen,session),ATLAS_NE_LOOP_QUEUED);EQ(l.occupied,true);EQ(l.ticket,key);EQ(l.length,60);for(unsigned i=0;i<60;i++)EQ(l.bytes[i],sample(i));EQ(s.state,ATLAS_NE_FRAME_TX_COMPLETE);
 EQ(atlas_ne_loop_start_tx(&l,&s,gen,session,10000),false);EQ(atlas_ne_loop_from_tx(&l,&s,gen,session),ATLAS_NE_LOOP_BUSY);EQ(atlas_ne_loop_to_rx(&l,&s,gen,session,10000),ATLAS_NE_LOOP_BUSY);
 f.n=f.p=f.acks=0;tx_cmd(&f,62,key,2,0,true);EQ(drive(&s,&f),ATLAS_NE_FRAME_TX_DONE);EQ(atlas_ne_frame_get_tx(&s,&tx),true);EQ(tx.disposition,ATLAS_NE_TX_LOCAL_SUCCESS);EQ(l.occupied,true);
 f.n=f.p=f.acks=0;rx_script(&f,60);EQ(atlas_ne_loop_to_rx(&l,&s,gen,session,10000),ATLAS_NE_LOOP_TRANSFERRED);EQ(l.occupied,false);EQ(atlas_ne_loop_to_rx(&l,&s,gen,session,10000),ATLAS_NE_LOOP_EMPTY);EQ(drive(&s,&f),ATLAS_NE_FRAME_RX_DONE);EQ(atlas_ne_frame_get_rx(&s,&rx),true);EQ(rx.code,7);EQ(rx.sequence,1);
 // Repeated or lower ticket cannot publish a second local queue event.
 init(&l,&s,&f);l.high_ticket=key;tx_script(&f,key,60);EQ(atlas_ne_loop_start_tx(&l,&s,gen,session,10000),true);EQ(drive(&s,&f),ATLAS_NE_FRAME_TX_HANDOFF);EQ(atlas_ne_loop_from_tx(&l,&s,gen,session),ATLAS_NE_LOOP_FAULT);EQ(l.occupied,false);EQ(s.state,ATLAS_NE_FRAME_TX_HANDOFF);
 // Changed owner faults link without fabricating a completion or replay.
 init(&l,&s,&f);tx_script(&f,key,60);EQ(atlas_ne_loop_start_tx(&l,&s,gen,session,10000),true);EQ(drive(&s,&f),ATLAS_NE_FRAME_TX_HANDOFF);EQ(atlas_ne_loop_from_tx(&l,&s,gen+1,session),ATLAS_NE_LOOP_FAULT);EQ(l.faulted,true);EQ(atlas_ne_loop_from_tx(&l,&s,gen,session),ATLAS_NE_LOOP_FAULT);EQ(s.state,ATLAS_NE_FRAME_TX_HANDOFF);
 // Accepted queue cannot be implicitly replayed or discarded after lease loss.
 init(&l,&s,&f);tx_script(&f,key,60);EQ(atlas_ne_loop_start_tx(&l,&s,gen,session,10000),true);EQ(drive(&s,&f),ATLAS_NE_FRAME_TX_HANDOFF);EQ(atlas_ne_loop_from_tx(&l,&s,gen,session),ATLAS_NE_LOOP_QUEUED);EQ(atlas_ne_loop_to_rx(&l,&s,gen+1,session,1000),ATLAS_NE_LOOP_FAULT);EQ(l.occupied,true);EQ(l.ticket,key);EQ(atlas_ne_loop_to_rx(&l,&s,gen,session,1000),ATLAS_NE_LOOP_FAULT);
 // No known fresh sequence remains; queue quarantined, not replayed.
 init(&l,&s,&f);tx_script(&f,key,60);EQ(atlas_ne_loop_start_tx(&l,&s,gen,session,10000),true);EQ(drive(&s,&f),ATLAS_NE_FRAME_TX_HANDOFF);EQ(atlas_ne_loop_from_tx(&l,&s,gen,session),ATLAS_NE_LOOP_QUEUED);s.rx_sequence=UINT64_MAX;EQ(atlas_ne_loop_to_rx(&l,&s,gen,session,1000),ATLAS_NE_LOOP_FAULT);EQ(l.occupied,true);
 printf("PASS NE2000 offline in-memory TX/RX loopback %u exact bus/state checks\n",checks);return 0;
}
