/* Exact full FCS-free RX frame path through production lane+packet runner. */
#include "ne2000_lane_test_fixture.h"
#include "atlas_ne2000_frame_service.h"
static void init_frame(atlas_ne_frame_service*s,fixture*f){memset(s,0,sizeof(*s));memset(f,0,sizeof(*f));EQ(atlas_ne_frame_init(s,gen,session),true);EQ(atlas_ne_frame_init(s,gen,session),false);}
static void rx_cmd(fixture*f,uint64_t token,uint64_t seq,unsigned op,unsigned length,unsigned ix,unsigned data,bool final,unsigned verdict){
 uint32_t w[4]={(uint32_t)seq,(uint32_t)(seq>>32),length|(ix<<16),data|((unsigned)final<<8)|(op<<9)};
 command(f,0,token,w,4,verdict,false);
}
static void frame_script(fixture*f,const uint8_t*data,unsigned len,uint64_t seq,uint64_t cmdtok,uint64_t viewtok,unsigned code,unsigned reason,bool wait_result){
 rx_cmd(f,cmdtok++,seq,0,len,0,0,false,1);
 for(unsigned i=0;i<len;i++)rx_cmd(f,cmdtok++,seq,1,len,i,data[i],i==len-1,1);
 rx_cmd(f,cmdtok++,seq,2,len,0,0,false,1);
 uint32_t w[3]={(uint32_t)seq,(uint32_t)(seq>>32),code|(reason<<4)};
 if(wait_result)view(f,2,viewtok++,w,false,false);
 view(f,2,viewtok,w,true,true);rx_cmd(f,cmdtok,seq,4,0,0,0,false,1);
}
static atlas_ne_frame_state drive_frame(atlas_ne_frame_service*s,fixture*f){
 atlas_ne_bus b={.context=f,.exchange=exchange};unsigned n=0;
 while(s->state>=ATLAS_NE_FRAME_RX_BEGIN&&s->state<=ATLAS_NE_FRAME_RX_ACK){assert(n++<150000);atlas_ne_frame_step(s,&b,gen,session);}
 EQ(f->p,f->n);EQ(f->acks,f->n);return s->state;
}
static uint8_t sample(unsigned i){return (uint8_t)((i*73)^(i>>3)^0x91);}
int main(void){
 static fixture f;atlas_ne_frame_service s;atlas_ne_rx_result r;uint8_t data[1514];
 for(unsigned i=0;i<sizeof(data);i++)data[i]=sample(i);
 init_frame(&s,&f);EQ(atlas_ne_frame_queue_rx(&s,data,59,100),false);EQ(atlas_ne_frame_queue_rx(&s,data,1515,100),false);EQ(atlas_ne_frame_queue_rx(&s,NULL,60,100),false);EQ(atlas_ne_frame_queue_rx(&s,data,60,0),false);
 frame_script(&f,data,60,1,1,1,7,0,true);EQ(atlas_ne_frame_queue_rx(&s,data,60,100000),true);EQ(atlas_ne_frame_queue_rx(&s,data,60,100),false);EQ(atlas_ne_frame_get_rx(&s,&r),false);
 memset(data,0,sizeof(data)); // source mutation must not affect accepted private frame
 EQ(drive_frame(&s,&f),ATLAS_NE_FRAME_RX_DONE);EQ(atlas_ne_frame_get_rx(&s,&r),true);EQ(r.disposition,ATLAS_NE_RX_TERMINAL);EQ(r.sequence,1);EQ(r.code,7);EQ(r.reason,0);EQ(r.commit_accepted,true);
 // New frame in same session: actual command sequence count 63, view 2.
 EQ(s.lanes.highwater[0],63);EQ(s.lanes.highwater[2],2);f.n=f.p=f.acks=0;
 for(unsigned i=0;i<sizeof(data);i++)data[i]=sample(i);
 frame_script(&f,data,1514,2,64,3,1,0,false);EQ(atlas_ne_frame_queue_rx(&s,data,1514,100000),true);
 EQ(drive_frame(&s,&f),ATLAS_NE_FRAME_RX_DONE);EQ(atlas_ne_frame_get_rx(&s,&r),true);EQ(r.sequence,2);EQ(r.code,1);EQ(r.commit_accepted,true);
 // Known rejected descriptor has no fabricated terminal or ACK.
 init_frame(&s,&f);rx_cmd(&f,1,1,0,60,0,0,false,2);EQ(atlas_ne_frame_queue_rx(&s,data,60,10000),true);EQ(drive_frame(&s,&f),ATLAS_NE_FRAME_RX_DONE);EQ(atlas_ne_frame_get_rx(&s,&r),true);EQ(r.disposition,ATLAS_NE_RX_REJECTED);EQ(r.commit_accepted,false);
 // Known early byte rejection: observe actual source timeout, do not replay.
 init_frame(&s,&f);rx_cmd(&f,1,1,0,60,0,0,false,1);rx_cmd(&f,2,1,1,60,0,data[0],false,2);
 uint32_t w[3]={1,0,10};view(&f,2,1,w,true,true);rx_cmd(&f,3,1,4,0,0,0,false,1);EQ(atlas_ne_frame_queue_rx(&s,data,60,10000),true);EQ(drive_frame(&s,&f),ATLAS_NE_FRAME_RX_DONE);EQ(atlas_ne_frame_get_rx(&s,&r),true);EQ(r.code,10);EQ(r.commit_accepted,false);
 // Impossible early PRX must fault instead of ACKing a fabricated success.
 init_frame(&s,&f);rx_cmd(&f,1,1,0,60,0,0,false,1);rx_cmd(&f,2,1,1,60,0,data[0],false,2);w[2]=7;view(&f,2,1,w,true,true);EQ(atlas_ne_frame_queue_rx(&s,data,60,10000),true);EQ(drive_frame(&s,&f),ATLAS_NE_FRAME_FAULT);EQ(atlas_ne_frame_get_rx(&s,&r),false);
 // Exact result mismatched sequence faults before view release.
 init_frame(&s,&f);rx_cmd(&f,1,1,0,60,0,0,false,1);rx_cmd(&f,2,1,1,60,0,data[0],false,2);w[0]=2;w[2]=10;view(&f,2,1,w,true,false);EQ(atlas_ne_frame_queue_rx(&s,data,60,10000),true);EQ(drive_frame(&s,&f),ATLAS_NE_FRAME_FAULT);
 // Commit rejection distinct from accepted terminal; actual result still drained.
 init_frame(&s,&f);rx_cmd(&f,1,1,0,60,0,0,false,1);for(unsigned i=0;i<60;i++)rx_cmd(&f,2+i,1,1,60,i,data[i],i==59,1);rx_cmd(&f,62,1,2,60,0,0,false,2);w[0]=1;w[2]=5;view(&f,2,1,w,true,true);rx_cmd(&f,63,1,4,0,0,0,false,1);
 EQ(atlas_ne_frame_queue_rx(&s,data,60,10000),true);EQ(drive_frame(&s,&f),ATLAS_NE_FRAME_RX_DONE);EQ(atlas_ne_frame_get_rx(&s,&r),true);EQ(r.code,5);EQ(r.commit_accepted,false);
 // Odd frame length and definitive last ACK rejection are separate cases.
 init_frame(&s,&f);frame_script(&f,data,61,1,1,1,7,0,false);EQ(atlas_ne_frame_queue_rx(&s,data,61,10000),true);EQ(drive_frame(&s,&f),ATLAS_NE_FRAME_RX_DONE);EQ(atlas_ne_frame_get_rx(&s,&r),true);EQ(r.code,7);
 init_frame(&s,&f);rx_cmd(&f,1,1,0,60,0,0,false,1);for(unsigned i=0;i<60;i++)rx_cmd(&f,2+i,1,1,60,i,data[i],i==59,1);rx_cmd(&f,62,1,2,60,0,0,false,1);w[0]=1;w[2]=7;view(&f,2,1,w,true,true);rx_cmd(&f,63,1,4,0,0,0,false,2);EQ(atlas_ne_frame_queue_rx(&s,data,60,10000),true);EQ(drive_frame(&s,&f),ATLAS_NE_FRAME_FAULT);EQ(atlas_ne_frame_get_rx(&s,&r),false);
 // Lost authority before first access; finite budget stops without replay.
 init_frame(&s,&f);EQ(atlas_ne_frame_queue_rx(&s,data,60,100),true);atlas_ne_bus b={.context=&f,.exchange=exchange};EQ(atlas_ne_frame_step(&s,&b,gen+1,session),ATLAS_NE_FRAME_FAULT);EQ(f.busops,0);EQ(atlas_ne_frame_queue_rx(&s,data,60,100),false);
 init_frame(&s,&f);add(&f,0,1,0,0,0,true,0,0);EQ(atlas_ne_frame_queue_rx(&s,data,60,1),true);EQ(atlas_ne_frame_step(&s,&b,gen,session),ATLAS_NE_FRAME_RX_BEGIN);unsigned old=f.busops;EQ(atlas_ne_frame_step(&s,&b,gen,session),ATLAS_NE_FRAME_FAULT);EQ(f.busops,old);
 init_frame(&s,&f);s.rx_sequence=UINT64_MAX;EQ(atlas_ne_frame_queue_rx(&s,data,60,100),false);EQ(f.busops,0);
 printf("PASS NE2000 C RX frame service %u exact bus/state checks\n",checks);return 0;
}
