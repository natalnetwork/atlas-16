/* One complete TX frame capture, explicit handoff and exact decision. */
#include "ne2000_lane_test_fixture.h"
#include "atlas_ne2000_frame_service.h"
static void init_frame(atlas_ne_frame_service*s,fixture*f){memset(s,0,sizeof(*s));memset(f,0,sizeof(*f));EQ(atlas_ne_frame_init(s,gen,session),true);EQ(atlas_ne_frame_init(s,gen,session),false);}
static void tx_cmd(fixture*f,uint64_t token,uint64_t ticket,unsigned op,unsigned ix,bool success,unsigned verdict){
 uint32_t w[3]={(uint32_t)ticket,(uint32_t)(ticket>>32),ix|((unsigned)success<<16)|(op<<17)};command(f,1,token,w,3,verdict,false);
}
static uint8_t sample(unsigned i){return (uint8_t)((i*73)^(i>>3)^0x91);}
static void tx_script(fixture*f,uint64_t ticket,unsigned len,bool wait_byte,bool released){
 uint32_t w[3]={(uint32_t)ticket,(uint32_t)(ticket>>32),len};view(f,3,1,w,true,true);uint64_t token=1;
 for(unsigned i=0;i<len;i++){
  tx_cmd(f,token++,ticket,0,i,false,1);w[2]=i|((uint32_t)sample(i)<<16);
  if(wait_byte&&i==0)view(f,4,1,w,false,false);
  view(f,4,1+i+(wait_byte?1:0),w,true,true);
 }
 tx_cmd(f,token,ticket,1,0,false,released?1:2);
}
static atlas_ne_frame_state drive(atlas_ne_frame_service*s,fixture*f){
 atlas_ne_bus b={.context=f,.exchange=exchange};unsigned n=0;
 while((s->state>=ATLAS_NE_FRAME_TX_DESCRIPTOR&&s->state<=ATLAS_NE_FRAME_TX_RELEASE)||s->state==ATLAS_NE_FRAME_TX_COMPLETE){assert(n++<150000);atlas_ne_frame_step(s,&b,gen,session);}
 EQ(f->p,f->n);EQ(f->acks,f->n);return s->state;
}
int main(void){
 static fixture f;atlas_ne_frame_service s;atlas_ne_tx_descriptor d;atlas_ne_tx_result r;uint8_t out[1514];
 init_frame(&s,&f);EQ(atlas_ne_frame_start_tx(&s,0),false);EQ(atlas_ne_frame_copy_tx(&s,gen,session,out,sizeof(out),&d),false);EQ(atlas_ne_frame_get_tx(&s,&r),false);
 tx_script(&f,key,60,true,true);EQ(atlas_ne_frame_start_tx(&s,100000),true);EQ(atlas_ne_frame_start_tx(&s,100),false);
 EQ(drive(&s,&f),ATLAS_NE_FRAME_TX_HANDOFF);EQ(atlas_ne_frame_get_tx(&s,&r),false);
 EQ(atlas_ne_frame_copy_tx(&s,gen+1,session,out,sizeof(out),&d),false);EQ(atlas_ne_frame_copy_tx(&s,gen,session,out,59,&d),false);
 EQ(atlas_ne_frame_copy_tx(&s,gen,session,out,sizeof(out),&d),true);EQ(d.ticket,key);EQ(d.length,60);for(unsigned i=0;i<60;i++)EQ(out[i],sample(i));memset(out,0,60);
 EQ(atlas_ne_frame_copy_tx(&s,gen,session,out,sizeof(out),&d),true);for(unsigned i=0;i<60;i++)EQ(out[i],sample(i));
 atlas_ne_bus b={.context=&f,.exchange=exchange};unsigned old=f.busops;
 EQ(atlas_ne_frame_step(&s,&b,gen,session),ATLAS_NE_FRAME_TX_HANDOFF);EQ(f.busops,old);
 EQ(atlas_ne_frame_record_tx(&s,gen,session,key+1,ATLAS_NE_TX_DEFINITE_SUCCESS),false);EQ(s.state,ATLAS_NE_FRAME_TX_HANDOFF);
 EQ(atlas_ne_frame_record_tx(&s,gen,session,key,ATLAS_NE_TX_DEFINITE_SUCCESS),true);EQ(s.state,ATLAS_NE_FRAME_TX_COMPLETE);EQ(atlas_ne_frame_record_tx(&s,gen,session,key,ATLAS_NE_TX_DEFINITE_FAILURE),false);EQ(atlas_ne_frame_copy_tx(&s,gen,session,out,sizeof(out),&d),false);
 f.n=f.p=f.acks=0;tx_cmd(&f,62,key,2,0,true,1);EQ(drive(&s,&f),ATLAS_NE_FRAME_TX_DONE);EQ(atlas_ne_frame_get_tx(&s,&r),true);EQ(r.disposition,ATLAS_NE_TX_LOCAL_SUCCESS);EQ(r.descriptor.ticket,key);EQ(r.descriptor.length,60);
 // Reuse same service for RX without sharing/restarting token ledgers.
 f.n=f.p=f.acks=0;uint32_t rw[4]={1,0,60,0};command(&f,0,1,rw,4,2,false);EQ(atlas_ne_frame_queue_rx(&s,out,60,10000),true);while(s.state>=ATLAS_NE_FRAME_RX_BEGIN&&s.state<=ATLAS_NE_FRAME_RX_ACK)atlas_ne_frame_step(&s,&b,gen,session);EQ(s.state,ATLAS_NE_FRAME_RX_DONE);EQ(f.p,f.n);
 // Maximum length and definitive failure are distinct from uncertain sink.
 init_frame(&s,&f);tx_script(&f,key,1514,false,true);EQ(atlas_ne_frame_start_tx(&s,100000),true);EQ(drive(&s,&f),ATLAS_NE_FRAME_TX_HANDOFF);
 EQ(atlas_ne_frame_copy_tx(&s,gen,session,out,sizeof(out),&d),true);EQ(d.length,1514);for(unsigned i=0;i<1514;i++)EQ(out[i],sample(i));
 EQ(atlas_ne_frame_record_tx(&s,gen,session,key,ATLAS_NE_TX_DEFINITE_FAILURE),true);f.n=f.p=f.acks=0;tx_cmd(&f,1516,key,2,0,false,1);EQ(drive(&s,&f),ATLAS_NE_FRAME_TX_DONE);EQ(atlas_ne_frame_get_tx(&s,&r),true);EQ(r.disposition,ATLAS_NE_TX_LOCAL_FAILURE);
 // Odd byte count remains exact through snapshot release and completion.
 init_frame(&s,&f);tx_script(&f,key,61,false,true);EQ(atlas_ne_frame_start_tx(&s,10000),true);EQ(drive(&s,&f),ATLAS_NE_FRAME_TX_HANDOFF);EQ(atlas_ne_frame_copy_tx(&s,gen,session,out,sizeof(out),&d),true);EQ(d.length,61);for(unsigned i=0;i<61;i++)EQ(out[i],sample(i));EQ(atlas_ne_frame_record_tx(&s,gen,session,key,ATLAS_NE_TX_DEFINITE_SUCCESS),true);f.n=f.p=f.acks=0;tx_cmd(&f,63,key,2,0,true,1);EQ(drive(&s,&f),ATLAS_NE_FRAME_TX_DONE);
 // No acquisition known, no copy or send/complete.
 init_frame(&s,&f);uint32_t w[3]={0};view(&f,3,1,w,false,false);EQ(atlas_ne_frame_start_tx(&s,100),true);EQ(drive(&s,&f),ATLAS_NE_FRAME_TX_DONE);EQ(atlas_ne_frame_get_tx(&s,&r),true);EQ(r.disposition,ATLAS_NE_TX_NO_DESCRIPTOR);EQ(atlas_ne_frame_copy_tx(&s,gen,session,out,sizeof(out),&d),false);
 // Wrong TX byte ticket: no consuming RELEASE, no external handoff.
 init_frame(&s,&f);w[0]=(uint32_t)key;w[1]=(uint32_t)(key>>32);w[2]=60;view(&f,3,1,w,true,true);tx_cmd(&f,1,key,0,0,false,1);w[0]^=1;w[2]=0xa00000;view(&f,4,1,w,true,false);EQ(atlas_ne_frame_start_tx(&s,1000),true);EQ(drive(&s,&f),ATLAS_NE_FRAME_FAULT);EQ(atlas_ne_frame_copy_tx(&s,gen,session,out,sizeof(out),&d),false);
 // Exact snapshot release rejection: no handoff.
 init_frame(&s,&f);tx_script(&f,key,60,false,false);EQ(atlas_ne_frame_start_tx(&s,10000),true);EQ(drive(&s,&f),ATLAS_NE_FRAME_FAULT);EQ(atlas_ne_frame_copy_tx(&s,gen,session,out,sizeof(out),&d),false);
 // Uncertain external outcome is sticky and emits no command, even after more steps.
 init_frame(&s,&f);tx_script(&f,key,60,false,true);EQ(atlas_ne_frame_start_tx(&s,10000),true);EQ(drive(&s,&f),ATLAS_NE_FRAME_TX_HANDOFF);old=f.busops;EQ(atlas_ne_frame_record_tx(&s,gen,session,key,ATLAS_NE_TX_UNCERTAIN),true);EQ(s.state,ATLAS_NE_FRAME_FAULT);EQ(atlas_ne_frame_step(&s,&b,gen,session),ATLAS_NE_FRAME_FAULT);EQ(f.busops,old);EQ(atlas_ne_frame_get_tx(&s,&r),false);
 // External result was recorded, but actual guest completion rejected: never replay.
 init_frame(&s,&f);tx_script(&f,key,60,false,true);EQ(atlas_ne_frame_start_tx(&s,10000),true);EQ(drive(&s,&f),ATLAS_NE_FRAME_TX_HANDOFF);EQ(atlas_ne_frame_record_tx(&s,gen,session,key,ATLAS_NE_TX_DEFINITE_SUCCESS),true);f.n=f.p=f.acks=0;tx_cmd(&f,62,key,2,0,true,2);EQ(drive(&s,&f),ATLAS_NE_FRAME_FAULT);EQ(atlas_ne_frame_get_tx(&s,&r),false);old=f.busops;EQ(atlas_ne_frame_step(&s,&b,gen,session),ATLAS_NE_FRAME_FAULT);EQ(f.busops,old);
 // Changed authorization at handoff is never a successful completion.
 init_frame(&s,&f);tx_script(&f,key,60,false,true);EQ(atlas_ne_frame_start_tx(&s,10000),true);EQ(drive(&s,&f),ATLAS_NE_FRAME_TX_HANDOFF);old=f.busops;EQ(atlas_ne_frame_step(&s,&b,gen+1,session),ATLAS_NE_FRAME_FAULT);EQ(f.busops,old);EQ(atlas_ne_frame_record_tx(&s,gen,session,key,ATLAS_NE_TX_DEFINITE_SUCCESS),false);
 init_frame(&s,&f);tx_script(&f,key,60,false,true);EQ(atlas_ne_frame_start_tx(&s,10000),true);EQ(drive(&s,&f),ATLAS_NE_FRAME_TX_HANDOFF);old=f.busops;EQ(atlas_ne_frame_record_tx(&s,gen+1,session,key+1,ATLAS_NE_TX_DEFINITE_SUCCESS),false);EQ(s.state,ATLAS_NE_FRAME_FAULT);EQ(f.busops,old);
 printf("PASS NE2000 C TX frame handoff service %u exact bus/state checks\n",checks);return 0;
}
