/* Independent v4 kernel-private guard handshake oracle, no actual device. */
#include "atlas_hps_continuity_policy.h"
#include <stdio.h>
#include <string.h>
struct fixture {
 struct atlas_kio_snapshot snapshot;
 __u32 marker,version,status,seq;
 unsigned observes,reads,writes,revokes,trigger;
 int fail_read,fail_write,lose_ack,allow_arm;
};
static unsigned checks;
#define CHECK(x) do{++checks;if(!(x)){fprintf(stderr,"FAIL %d: %s\n",__LINE__,#x);return 1;}}while(0)
static int observe(void *p,struct atlas_kio_snapshot *s){struct fixture *f=p;if(++f->observes==f->trigger)++f->snapshot.receipt.event;*s=f->snapshot;return 0;}
static int read32(void*p,__u32 port,__u32 word,__u32*out){struct fixture*f=p;++f->reads;if(f->fail_read||port!=ATLAS_KIO_AFSM)return -1;switch(word){case 0:*out=0x4d534641;break;case 1:*out=f->version;break;case 3:*out=f->seq;break;case 20:*out=f->marker;break;case 21:*out=f->status;break;default:return -1;}return 0;}
static int write32(void*p,__u32 port,__u32 word,__u32 value){struct fixture*f=p;++f->writes;if(port!=ATLAS_KIO_AFSM||word!=22||value!=0x344d5241||f->fail_write)return -1;if(f->allow_arm&&!f->lose_ack)f->status=0x1bf;return 0;}
static void revoke(void*p){++((struct fixture*)p)->revokes;}
static void init_fixture(struct fixture*f){memset(f,0,sizeof *f);f->marker=0x34474643;f->version=4;f->status=0x407;f->seq=5;f->allow_arm=1;f->snapshot.flags=ATLAS_KIO_REQUIRED|ATLAS_KIO_FRESH_RESET;f->snapshot.receipt.event=5;memset(f->snapshot.receipt.kernel_boot,1,16);memset(f->snapshot.receipt.bitstream,2,32);memset(f->snapshot.receipt.qsys_map,3,32);memset(f->snapshot.receipt.exclusive_session,4,16);}
static int begin(struct atlas_continuity_policy*c,struct fixture*f){memset(c,0,sizeof *c);struct atlas_kio_backend b={f,observe,read32,write32,revoke};return atlas_continuity_bind(c,&b,&f->snapshot.receipt);}
static int begin_profile(struct atlas_continuity_policy*c,struct fixture*f,__u32 profile){memset(c,0,sizeof *c);struct atlas_kio_backend b={f,observe,read32,write32,revoke};return atlas_continuity_bind_profile(c,&b,&f->snapshot.receipt,profile);}
static int valid_unarmed(__u32 s){return s==0x407||s==7||s==15||s==31||s==0x11f||s==0x31f;}
int main(void){
 struct fixture f;struct atlas_continuity_policy c;
 // Every possible status encoding in the defined 11-bit field.
 for(__u32 s=0;s<2048;s++){init_fixture(&f);CHECK(!begin(&c,&f));f.status=s;int rc=atlas_continuity_probe(&c);CHECK((rc==ATLAS_KIO_OK)==valid_unarmed(s));CHECK(f.writes==0&&f.revokes==(unsigned)!valid_unarmed(s));}
 // Upper undefined fields, inconsistent marker/ABI, unknown reset event.
 for(unsigned bit=11;bit<32;bit++){init_fixture(&f);CHECK(!begin(&c,&f));f.status|=1u<<bit;CHECK(atlas_continuity_probe(&c)==ATLAS_KIO_FAULT&&f.revokes==1&&f.writes==0);}
 for(int bad=0;bad<6;bad++){init_fixture(&f);if(bad==0)f.status=0x31f;if(bad==1)f.marker^=1;if(bad==2)f.version=3;if(bad==3)f.snapshot.flags&=~ATLAS_KIO_FRESH_RESET;if(bad==4)f.snapshot.flags|=0x80000000u;if(bad==5)f.trigger=2;CHECK(begin(&c,&f)!=ATLAS_KIO_OK&&f.writes==0&&f.revokes==1);}
 // Forward progress only. A transient ready bit may fall before arm,
 // but release/low/idle and raw-clear witnesses cannot regress.
 init_fixture(&f);CHECK(!begin(&c,&f));const __u32 states[]={7,15,31,0x11f,0x31f,0x11f,0x31f};for(unsigned i=0;i<sizeof states/sizeof*states;i++){f.status=states[i];CHECK(!atlas_continuity_probe(&c));}
 CHECK(atlas_continuity_arm_for_manager(&c,0x403)==ATLAS_KIO_DENIED&&f.writes==0&&f.revokes==0); // stale sequence
 CHECK(atlas_continuity_arm_for_manager(&c,0x504)==ATLAS_KIO_INVALID&&f.writes==0); // not manager
 CHECK(!atlas_continuity_arm_for_manager(&c,0x503)&&f.writes==1&&f.revokes==0&&f.status==0x1bf);
 CHECK(!atlas_continuity_probe(&c));f.seq=6;CHECK(!atlas_continuity_arm_for_manager(&c,0x603)&&f.writes==1); // never write arm twice
 f.status=0x17f;CHECK(atlas_continuity_probe(&c)==ATLAS_KIO_FAULT&&f.revokes==1);f.status=0x1bf;CHECK(atlas_continuity_probe(&c)!=ATLAS_KIO_OK&&f.revokes==1&&f.writes==1);
 {struct atlas_kio_backend b={&f,observe,read32,write32,revoke};f.status=0x407;CHECK(atlas_continuity_bind(&c,&b,&f.snapshot.receipt)!=ATLAS_KIO_OK&&f.revokes==1&&f.writes==1);}
 for(unsigned old=1;old<5;old++){init_fixture(&f);CHECK(!begin(&c,&f));f.status=states[old];CHECK(!atlas_continuity_probe(&c));f.status=old==1?7:states[old-1];if(old==1)f.status=0x407;if(old==4)f.status=31;CHECK(atlas_continuity_probe(&c)==ATLAS_KIO_FAULT&&f.revokes==1);}
 // No late arm after uncertain write or missing acknowledgement; no retry.
 for(int bad=0;bad<5;bad++){init_fixture(&f);CHECK(!begin(&c,&f));f.status=0x31f;if(bad==0)f.fail_write=1;if(bad==1)f.lose_ack=1;if(bad==2)f.trigger=f.observes+5;if(bad==3)f.snapshot.flags&=~ATLAS_KIO_FRESH_RESET;if(bad==4)f.fail_read=1;
   CHECK(atlas_continuity_arm_for_manager(&c,0x503)!=ATLAS_KIO_OK);unsigned writes=f.writes;CHECK(writes<=1&&f.revokes==1);f.fail_write=0;f.lose_ack=0;f.fail_read=0;f.status=0x31f;CHECK(atlas_continuity_arm_for_manager(&c,0x503)!=ATLAS_KIO_OK&&f.writes==writes&&f.revokes==1);}
 init_fixture(&f);CHECK(!begin(&c,&f));f.status=0x11f;CHECK(atlas_continuity_arm_for_manager(&c,0x503)==ATLAS_KIO_DENIED&&f.writes==0&&f.revokes==0);f.status=0x31f;CHECK(!atlas_continuity_arm_for_manager(&c,0x503)&&f.writes==1);
 // AFSM5 uses the same guarded status history but requires exact profile.
 for(__u32 status=0;status<2048;status++){init_fixture(&f);f.version=5;CHECK(!begin_profile(&c,&f,5));f.status=status;int rc=atlas_continuity_probe(&c);CHECK((rc==ATLAS_KIO_OK)==valid_unarmed(status));CHECK(f.writes==0&&f.revokes==(unsigned)!valid_unarmed(status));}
 for(__u32 profile=4;profile<=5;profile++){
   for(__u32 version=3;version<=6;version++){
     init_fixture(&f);f.version=version;
     CHECK((begin_profile(&c,&f,profile)==ATLAS_KIO_OK)==(version==profile));
     CHECK(f.writes==0&&f.revokes==(unsigned)(version!=profile));
   }
   init_fixture(&f);f.version=profile;CHECK(!begin_profile(&c,&f,profile));f.version=9-profile;
   CHECK(atlas_continuity_probe(&c)==ATLAS_KIO_FAULT&&f.revokes==1&&f.writes==0);
 }
 for(__u32 profile=0;profile<8;profile++)if(profile!=4&&profile!=5){
   init_fixture(&f);f.version=profile;
   CHECK(begin_profile(&c,&f,profile)==ATLAS_KIO_INVALID&&f.observes==0&&f.reads==0&&f.writes==0&&f.revokes==0);
 }
 init_fixture(&f);f.version=5;CHECK(!begin_profile(&c,&f,5));f.status=0x31f;
 CHECK(!atlas_continuity_arm_for_manager(&c,0x503)&&f.writes==1&&f.revokes==0);
 CHECK(!atlas_continuity_probe(&c));f.version=4;
 CHECK(atlas_continuity_probe(&c)==ATLAS_KIO_FAULT&&f.revokes==1&&f.writes==1);
 printf("PASS %u v4/v5 protected continuity policy checks; no device access\n",checks);return 0;
}
