#include "ne2000_lane_test_fixture.h"
static void init(atlas_ne_lane_service*s,fixture*f){memset(s,0,sizeof(*s));memset(f,0,sizeof(*f));EQ(atlas_ne_lane_init(s,gen,session),true);EQ(atlas_ne_lane_init(s,gen,session),false);}
static atlas_ne_lane_state drive(atlas_ne_lane_service*s,fixture*f){
 atlas_ne_bus b={.context=f,.exchange=exchange};unsigned n=0;
 while(s->state==ATLAS_NE_LANE_COMMAND||s->state==ATLAS_NE_LANE_VIEW){assert(n++<1000);atlas_ne_lane_step(s,&b,gen,session);}
 EQ(f->p,f->n);EQ(f->acks,f->n);return s->state;
}
static void clear_script(fixture*f){EQ(f->state,0);EQ(f->p,f->n);f->n=f->p=f->acks=0;}
int main(void){
 atlas_ne_lane_service s;static fixture f;atlas_ne_lane_result r;
 const uint32_t rx[4]={(uint32_t)key,(uint32_t)(key>>32),60,0};
 const uint32_t tx[3]={(uint32_t)key,(uint32_t)(key>>32),0x50001};
 uint32_t vr[3]={(uint32_t)key,(uint32_t)(key>>32),7},vd[3]={(uint32_t)key,(uint32_t)(key>>32),1514},vb[3]={(uint32_t)key,(uint32_t)(key>>32),0xa705e9};
 init(&s,&f);EQ(atlas_ne_lane_command(&s,2,rx,4,50),false);EQ(atlas_ne_lane_command(&s,0,rx,3,50),false);EQ(atlas_ne_lane_command(&s,0,rx,4,0),false);
 command(&f,0,1,rx,4,1,true);f.uncertain_control=2;EQ(atlas_ne_lane_command(&s,0,rx,4,100),true);EQ(atlas_ne_lane_get(&s,&r),false);EQ(drive(&s,&f),ATLAS_NE_LANE_DONE);EQ(atlas_ne_lane_get(&s,&r),true);EQ(r.verdict,1);EQ(r.accepted,true);clear_script(&f);
 command(&f,0,2,rx,4,2,false);f.uncertain_control=5;EQ(atlas_ne_lane_command(&s,0,rx,4,100),true);EQ(drive(&s,&f),ATLAS_NE_LANE_DONE);EQ(atlas_ne_lane_get(&s,&r),true);EQ(r.accepted,false);EQ(r.verdict,2);clear_script(&f);
 command(&f,1,1,tx,3,1,false);EQ(atlas_ne_lane_command(&s,1,tx,3,100),true);EQ(drive(&s,&f),ATLAS_NE_LANE_DONE);clear_script(&f);
 view(&f,2,1,vr,false,false);EQ(atlas_ne_lane_view(&s,2,key,0,100),true);EQ(drive(&s,&f),ATLAS_NE_LANE_DONE);EQ(atlas_ne_lane_get(&s,&r),true);EQ(r.accepted,false);clear_script(&f);
 view(&f,2,2,vr,true,true);EQ(atlas_ne_lane_view(&s,2,key,0,100),true);EQ(drive(&s,&f),ATLAS_NE_LANE_DONE);EQ(atlas_ne_lane_get(&s,&r),true);EQ(r.accepted,true);EQ(memcmp(r.words,vr,12),0);clear_script(&f);
 view(&f,3,1,vd,true,true);EQ(atlas_ne_lane_view(&s,3,0,0,100),true);EQ(drive(&s,&f),ATLAS_NE_LANE_DONE);EQ(atlas_ne_lane_get(&s,&r),true);EQ(memcmp(r.words,vd,12),0);clear_script(&f);
 // TX byte index 1529 is outside any frame; valid upper boundary index 1513.
 EQ(atlas_ne_lane_view(&s,4,key,1529,100),false);view(&f,4,1,vb,true,true);EQ(atlas_ne_lane_view(&s,4,key,1529-16,100),true);EQ(drive(&s,&f),ATLAS_NE_LANE_DONE);EQ(atlas_ne_lane_get(&s,&r),true);EQ(memcmp(r.words,vb,12),0);clear_script(&f);
 // Known invalid command padding does not allocate a token or access bus.
 clear_script(&f);uint32_t pad[4]={0,0,0,4096};EQ(atlas_ne_lane_command(&s,0,pad,4,50),false);EQ(f.n,0);
 // Fault on bad keys or malformed view before consuming any byte.
 init(&s,&f);view(&f,4,1,vb,true,false);EQ(atlas_ne_lane_view(&s,4,key+1,1513,100),true);EQ(drive(&s,&f),ATLAS_NE_LANE_FAULT);EQ(atlas_ne_lane_get(&s,&r),false);EQ(atlas_ne_lane_view(&s,4,key,1513,100),false);
 init(&s,&f);vb[2]|=0x01000000u;view(&f,4,1,vb,true,false);EQ(atlas_ne_lane_view(&s,4,key,1513,100),true);EQ(drive(&s,&f),ATLAS_NE_LANE_FAULT);vb[2]&=0xffffff;
 init(&s,&f);view(&f,4,1,vb,true,false);EQ(atlas_ne_lane_view(&s,4,key,1512,100),true);EQ(drive(&s,&f),ATLAS_NE_LANE_FAULT);
 init(&s,&f);vd[2]=59;view(&f,3,1,vd,true,false);EQ(atlas_ne_lane_view(&s,3,0,0,100),true);EQ(drive(&s,&f),ATLAS_NE_LANE_FAULT);
 init(&s,&f);vr[2]=11;view(&f,2,1,vr,true,false);EQ(atlas_ne_lane_view(&s,2,key,0,100),true);EQ(drive(&s,&f),ATLAS_NE_LANE_FAULT);
 init(&s,&f);vr[2]=7|(3u<<4);view(&f,2,1,vr,true,false);EQ(atlas_ne_lane_view(&s,2,key,0,100),true);EQ(drive(&s,&f),ATLAS_NE_LANE_FAULT);vr[2]=7;
 init(&s,&f);add(&f,4,1,0,0,0,true,0,0);add(&f,4,1,1,0,0,false,0,0);EQ(atlas_ne_lane_view(&s,4,key,0,100),true);EQ(drive(&s,&f),ATLAS_NE_LANE_FAULT);
 init(&s,&f);view(&f,4,1,vb,true,false);add(&f,4,1,2,0,0,false,0,0);EQ(atlas_ne_lane_view(&s,4,key,1513,100),true);EQ(drive(&s,&f),ATLAS_NE_LANE_FAULT);
 init(&s,&f);command(&f,0,1,rx,4,3,false);EQ(atlas_ne_lane_command(&s,0,rx,4,100),true);EQ(drive(&s,&f),ATLAS_NE_LANE_FAULT);
 init(&s,&f);s.highwater[0]=UINT64_MAX;EQ(atlas_ne_lane_command(&s,0,rx,4,100),false);EQ(f.busops,0);
 init(&s,&f);EQ(atlas_ne_lane_command(&s,0,rx,4,100),true);atlas_ne_bus b={.context=&f,.exchange=exchange};EQ(atlas_ne_lane_step(&s,&b,gen+1,session),ATLAS_NE_LANE_FAULT);EQ(f.busops,0);
 init(&s,&f);add(&f,0,1,0,0,0,true,0,0);EQ(atlas_ne_lane_command(&s,0,rx,4,1),true);EQ(atlas_ne_lane_step(&s,&b,gen,session),ATLAS_NE_LANE_COMMAND);unsigned prior=f.busops;EQ(atlas_ne_lane_step(&s,&b,gen,session),ATLAS_NE_LANE_FAULT);EQ(f.busops,prior);
 printf("PASS NE2000 C lane command/view service %u exact bus/state checks\n",checks);return 0;
}
