/* Independent v4 protected dispatch fixture. No actual hardware. */
#include "atlas_hps_transport_core.h"
#include "atlas_hps_resource_map.h"
#include "atlas_hps_continuity_policy.h"
#include <stdio.h>
#include <string.h>
struct fixture {
 struct atlas_kio_core core;struct atlas_continuity_policy policy;struct atlas_kio_pins pins;struct atlas_kio_snapshot snap;
 __u32 status,version,marker,seq;unsigned reads,writes,arm_writes,manager_writes,revokes,observes;
 int fail_arm,lose_arm,loss_after_manager,event_after_arm;int token,other;
};
static unsigned checks;
#define CHECK(x) do{++checks;if(!(x)){fprintf(stderr,"FAIL %d: %s\n",__LINE__,#x);return 1;}}while(0)
static int observe(void*p,struct atlas_kio_snapshot*s){struct fixture*f=p;++f->observes;*s=f->snap;return 0;}
static int rd(void*p,__u32 port,__u32 word,__u32*out){struct fixture*f=p;++f->reads;*out=0;
 if(port==ATLAS_KIO_AFSM){switch(word){case 0:*out=0x4d534641;break;case 1:*out=f->version;break;case 2:*out=0x2032b;break;case 3:*out=f->seq;break;case 18:*out=7;break;case 19:*out=15;break;case 20:*out=f->marker;break;case 21:*out=f->status;break;default:break;}}
 else if(port==ATLAS_KIO_ATB2){if(word==0)*out=0x41544232;else if(word==2)*out=0x41544f32;}
 return 0;}
static int wr(void*p,__u32 port,__u32 word,__u32 val){struct fixture*f=p;++f->writes;
 if(port==ATLAS_KIO_AFSM&&word==22){++f->arm_writes;if(val!=0x344d5241||f->fail_arm)return -1;f->status=0x1bf;if(f->event_after_arm)++f->snap.receipt.event;return f->lose_arm?-1:0;}
 if(port==ATLAS_KIO_AFSM&&word==9){if((val&255)==3){++f->manager_writes;if(f->loss_after_manager)f->status=0x17f;}++f->seq;}
 return 0;}
static void revoke(void*p){++((struct fixture*)p)->revokes;}
static void setup(struct fixture*f){memset(f,0,sizeof*f);f->status=0x407;f->version=4;f->marker=0x34474643;f->seq=1;f->snap.flags=255;f->snap.receipt.event=42;memset(f->snap.receipt.kernel_boot,1,16);memset(f->snap.receipt.bitstream,2,32);memset(f->snap.receipt.qsys_map,3,32);memset(f->snap.receipt.exclusive_session,4,16);memcpy(f->pins.kernel_boot,f->snap.receipt.kernel_boot,16);memcpy(f->pins.bitstream,f->snap.receipt.bitstream,32);memcpy(f->pins.qsys_map,f->snap.receipt.qsys_map,32);}
static int init(struct fixture*f,__u32 profile,struct atlas_continuity_policy*p){struct atlas_kio_backend b={f,observe,rd,wr,revoke};return atlas_kio_core_init_profile(&f->core,&f->pins,&b,profile,p);}
static int begin(struct fixture*f){setup(f);return init(f,ATLAS_KIO_ADMIN_V4,&f->policy)||atlas_kio_core_open(&f->core,&f->token);}
static int access(struct fixture*f,const void*token,__u32 port,__u32 word,__u32 value,int write){struct atlas_kio_word w={0};w.abi=ATLAS_KIO_ABI;w.port=port;w.word=word;w.value=value;return atlas_kio_core_dispatch(&f->core,token,write?ATLAS_KIO_WRITE:ATLAS_KIO_READ,&w,sizeof w);}
static int put(struct fixture*f,__u32 p,__u32 w,__u32 v){return access(f,&f->token,p,w,v,1);}
static int get(struct fixture*f,__u32 p,__u32 w){return access(f,&f->token,p,w,0,0);}
int main(void){
 struct fixture f;
 for(unsigned v=0;v<8;v++){setup(&f);int rc=init(&f,v,v==4?&f.policy:NULL);CHECK((rc==0)==(v==3||v==4));}
 setup(&f);CHECK(init(&f,4,NULL)==ATLAS_KIO_INVALID);setup(&f);CHECK(init(&f,3,&f.policy)==ATLAS_KIO_INVALID);
 setup(&f);f.policy.phase=1;CHECK(init(&f,4,&f.policy)==ATLAS_KIO_INVALID);
 for(unsigned kind=0;kind<3;kind++){setup(&f);if(kind==0)f.version=3;if(kind==1)f.marker^=1;if(kind==2)f.status=0x31f;CHECK(!init(&f,4,&f.policy));CHECK(atlas_kio_core_open(&f.core,&f.token)==ATLAS_KIO_FAULT&&f.revokes==1&&f.writes==0);}
 setup(&f);CHECK(!init(&f,3,NULL));CHECK(atlas_kio_core_open(&f.core,&f.token)==ATLAS_KIO_FAULT); // v3 cannot adopt v4
 CHECK(!begin(&f));CHECK(f.writes==0&&f.revokes==0);
 unsigned reads=f.reads;
 for(unsigned w=20;w<32;w++){CHECK(put(&f,ATLAS_KIO_AFSM,w,0x344d5241)==ATLAS_KIO_INVALID);CHECK(get(&f,ATLAS_KIO_AFSM,w)==ATLAS_KIO_INVALID);}
 CHECK(f.reads==reads&&f.writes==0); // no direct guard access whatsoever
 CHECK(access(&f,&f.other,ATLAS_KIO_AFSM,9,0x103,1)==ATLAS_KIO_DENIED&&f.writes==0);
 CHECK(put(&f,ATLAS_KIO_AFSB,8,1)==ATLAS_KIO_DENIED&&f.writes==0);
 CHECK(get(&f,ATLAS_KIO_ADW1,0)==ATLAS_KIO_DENIED);
 CHECK(put(&f,ATLAS_KIO_AFSM,4,1)==ATLAS_KIO_DENIED&&put(&f,ATLAS_KIO_AFSM,9,0x104)==ATLAS_KIO_DENIED&&f.writes==0);
 CHECK(put(&f,ATLAS_KIO_AFSM,9,0x103)==ATLAS_KIO_DENIED&&f.writes==0);
 CHECK(!put(&f,ATLAS_KIO_AFSM,9,0x101));CHECK(f.writes==1&&f.seq==2);
 CHECK(!get(&f,ATLAS_KIO_ATB2,1));
 f.status=0x31f;CHECK(put(&f,ATLAS_KIO_AFSM,9,0x103)==ATLAS_KIO_DENIED&&f.arm_writes==0);
 CHECK(!put(&f,ATLAS_KIO_AFSM,9,0x203)&&f.arm_writes==1&&f.manager_writes==1&&f.seq==3);
 CHECK(!put(&f,ATLAS_KIO_AFSB,8,1));CHECK(!get(&f,ATLAS_KIO_ADW1,0));
 CHECK(!put(&f,ATLAS_KIO_AFSM,9,0x306));CHECK(!put(&f,ATLAS_KIO_AFSM,9,0x403)&&f.arm_writes==1&&f.manager_writes==2);
 f.status=0x17f;CHECK(get(&f,ATLAS_KIO_AFSM,0)==ATLAS_KIO_FAULT&&f.revokes==1);CHECK(put(&f,ATLAS_KIO_AFSM,9,0x503)==ATLAS_KIO_DENIED&&f.arm_writes==1);atlas_kio_core_close(&f.core,&f.token);CHECK(f.revokes==1);
 for(unsigned i=0;i<4;i++){CHECK(!begin(&f));f.status=0x31f;if(i==0)f.fail_arm=1;if(i==1)f.lose_arm=1;if(i==2)f.event_after_arm=1;if(i==3)f.loss_after_manager=1;CHECK(put(&f,ATLAS_KIO_AFSM,9,0x103)==ATLAS_KIO_FAULT&&f.revokes==1&&f.arm_writes==1&&f.manager_writes==(i==3));unsigned n=f.writes;CHECK(put(&f,ATLAS_KIO_AFSM,9,0x103)==ATLAS_KIO_DENIED&&f.writes==n&&f.revokes==1);}
 CHECK(!begin(&f));f.status=0x31f;f.snap.flags&=~ATLAS_KIO_FRESH_RESET;CHECK(put(&f,ATLAS_KIO_AFSM,9,0x103)==ATLAS_KIO_FAULT&&f.writes==0&&f.revokes==1);
 CHECK(!begin(&f));f.status=0x31f;CHECK(!get(&f,ATLAS_KIO_AFSM,2));f.status=0x407;CHECK(get(&f,ATLAS_KIO_AFSM,2)==ATLAS_KIO_FAULT&&f.revokes==1);
 printf("PASS %u protected v4 core dispatch checks\n",checks);
 unsigned baseline=checks;
 setup(&f);f.version=5;CHECK(!init(&f,5,&f.policy));CHECK(!atlas_kio_core_open(&f.core,&f.token));
 CHECK(!get(&f,ATLAS_KIO_AFSM,23));CHECK(!get(&f,ATLAS_KIO_AFSM,24));CHECK(!get(&f,ATLAS_KIO_AFSM,28));
 CHECK(put(&f,ATLAS_KIO_AFSM,25,65)==ATLAS_KIO_DENIED&&f.writes==0);
 CHECK(put(&f,ATLAS_KIO_AFSM,26,0xa6880401)==ATLAS_KIO_DENIED&&f.writes==0);
 CHECK(put(&f,ATLAS_KIO_AFSM,27,0x101)==ATLAS_KIO_DENIED&&f.writes==0);
 CHECK(put(&f,ATLAS_KIO_AFSM,22,0x344d5241)==ATLAS_KIO_INVALID&&f.writes==0);
 CHECK(!put(&f,ATLAS_KIO_AFSM,9,0x101));f.status=0x31f;CHECK(!put(&f,ATLAS_KIO_AFSM,9,0x203));
 CHECK(f.arm_writes==1&&f.manager_writes==1);
 unsigned writes=f.writes;reads=f.reads;
 unsigned invalid[]={23,24,28,29,30,31};for(unsigned i=0;i<sizeof invalid/sizeof invalid[0];i++)CHECK(put(&f,ATLAS_KIO_AFSM,invalid[i],0)==ATLAS_KIO_INVALID);
 for(unsigned w=25;w<=27;w++)CHECK(get(&f,ATLAS_KIO_AFSM,w)==ATLAS_KIO_INVALID);
 CHECK(get(&f,ATLAS_KIO_AFSM,31)==ATLAS_KIO_INVALID);
 CHECK(put(&f,ATLAS_KIO_AFSM,25,0x10041)==ATLAS_KIO_INVALID&&put(&f,ATLAS_KIO_AFSM,25,127)==ATLAS_KIO_INVALID&&put(&f,ATLAS_KIO_AFSM,25,153)==ATLAS_KIO_INVALID);
 CHECK(put(&f,ATLAS_KIO_AFSM,26,0xaa880401)==ATLAS_KIO_INVALID&&put(&f,ATLAS_KIO_AFSM,26,0xa6800356)==ATLAS_KIO_INVALID&&put(&f,ATLAS_KIO_AFSM,26,0xa6080000)==ATLAS_KIO_INVALID);
 CHECK(put(&f,ATLAS_KIO_AFSM,27,1)==ATLAS_KIO_INVALID&&put(&f,ATLAS_KIO_AFSM,27,0xffffff01)==ATLAS_KIO_INVALID&&put(&f,ATLAS_KIO_AFSM,27,0x103)==ATLAS_KIO_INVALID);
 CHECK(f.writes==writes&&f.reads==reads);
 CHECK(access(&f,&f.other,ATLAS_KIO_AFSM,25,65,1)==ATLAS_KIO_DENIED);
 CHECK(!put(&f,ATLAS_KIO_AFSM,25,65)&&!put(&f,ATLAS_KIO_AFSM,27,0x101));
 CHECK(!put(&f,ATLAS_KIO_AFSM,26,0xa6880401)&&!put(&f,ATLAS_KIO_AFSM,27,0x202));
 CHECK(!get(&f,ATLAS_KIO_AFSM,30)&&f.writes==writes+4);
 f.status=0x17f;CHECK(put(&f,ATLAS_KIO_AFSM,25,65)==ATLAS_KIO_FAULT&&f.revokes==1&&f.writes==writes+4);
 CHECK(put(&f,ATLAS_KIO_AFSM,25,65)==ATLAS_KIO_DENIED&&f.revokes==1);
 setup(&f);f.version=4;CHECK(!init(&f,5,&f.policy));CHECK(atlas_kio_core_open(&f.core,&f.token)==ATLAS_KIO_FAULT&&f.writes==0);
 setup(&f);f.version=5;CHECK(!init(&f,4,&f.policy));CHECK(atlas_kio_core_open(&f.core,&f.token)==ATLAS_KIO_FAULT&&f.writes==0);
 printf("PASS %u protected v5 HID-specific dispatch checks\n",checks-baseline);return 0;
}
