#include <stdio.h>
#include <stdlib.h>
#include "../Software/tools/atlas_boot_sector_guard.h"
static unsigned checks;
#define CHECK(x) do{++checks;if(!(x)){fprintf(stderr,"FAIL %u: %s\n",__LINE__,#x);exit(1);}}while(0)
typedef struct{uint32_t state,session,id,shadow_session,shadow_id;unsigned ops,writes;uint64_t epoch;bool active,break_after_write; } fixture;
static bool fence(void *c,uint64_t epoch){fixture*f=c;return f->active&&f->epoch==epoch;}
static int rd(void*c,unsigned a,uint32_t*v){fixture*f=c;f->ops++;switch(a){case ATLAS_HPS_STATE:*v=f->state;break;case ATLAS_HPS_REQ_SESSION:*v=f->session;break;case ATLAS_HPS_REQ_ID:*v=f->id;break;case ATLAS_HPS_SESSION:*v=f->shadow_session;break;case ATLAS_HPS_ID:*v=f->shadow_id;break;default:*v=0;break;}return 0;}
static int wr(void*c,unsigned a,uint32_t v){fixture*f=c;f->ops++;f->writes++;if(a==ATLAS_HPS_SESSION)f->shadow_session=v;if(a==ATLAS_HPS_ID)f->shadow_id=v;if(a==ATLAS_HPS_ACTION){if(v==ATLAS_HPS_ARM){f->state=ATLAS_HPS_ARMED;f->session=f->shadow_session;}else if(v==ATLAS_HPS_CLAIM)f->state&=~ATLAS_HPS_QUEUED;else if(v==ATLAS_HPS_SUCCESS||(v&255)==ATLAS_HPS_FAIL)f->state=ATLAS_HPS_ARMED|ATLAS_HPS_DONE;}if(f->break_after_write)f->active=false;return 0;}
static atlas_sector_bus init(atlas_boot_sector_guard*g,fixture*f){*f=(fixture){.epoch=42,.active=true};*g=(atlas_boot_sector_guard){0};atlas_sector_bus lower={f,rd,wr};CHECK(atlas_boot_sector_guard_open(g,lower,f,fence,42)==0);return atlas_boot_sector_guard_bus(g);}
static void arm(atlas_sector_bus b){CHECK(b.write(b.context,ATLAS_HPS_SESSION,123)==0);CHECK(b.write(b.context,ATLAS_HPS_ACTION,ATLAS_HPS_CLEAR_REJECT)==0);CHECK(b.write(b.context,ATLAS_HPS_ACTION,ATLAS_HPS_ARM)==0);}
static void claim(atlas_sector_bus b,fixture*f,bool write){f->id++;f->state=ATLAS_HPS_ARMED|ATLAS_HPS_BUSY|ATLAS_HPS_QUEUED|(write?ATLAS_HPS_WRITE:0);CHECK(b.write(b.context,ATLAS_HPS_SESSION,123)==0);CHECK(b.write(b.context,ATLAS_HPS_ID,f->id)==0);CHECK(b.write(b.context,ATLAS_HPS_ACTION,ATLAS_HPS_CLEAR_REJECT)==0);CHECK(b.write(b.context,ATLAS_HPS_ACTION,ATLAS_HPS_CLAIM)==0);}
int main(void){
 atlas_boot_sector_guard g;fixture f;atlas_sector_bus b=init(&g,&f);uint32_t v;unsigned n;
 n=f.ops;CHECK(b.write(b.context,0,1)!=0&&f.ops==n);CHECK(b.read(b.context,ATLAS_HPS_STATE,&v)!=0&&f.ops==n);
 b=init(&g,&f);arm(b);claim(b,&f,false);
 for(unsigned i=0;i<256;i++){CHECK(b.write(b.context,ATLAS_HPS_INDEX,i)==0);CHECK(b.write(b.context,ATLAS_HPS_DATA,i^0xace0)==0);}
 CHECK(b.write(b.context,ATLAS_HPS_ACTION,ATLAS_HPS_SUCCESS)==0);claim(b,&f,true);
 CHECK(b.write(b.context,ATLAS_HPS_ACTION,ATLAS_HPS_FAIL|(ATLAS_IMAGE_READ_ONLY<<8))==0);
 claim(b,&f,false);CHECK(b.write(b.context,ATLAS_HPS_INDEX,0)==0);CHECK(b.write(b.context,ATLAS_HPS_DATA,1)==0);
 n=f.ops;CHECK(b.write(b.context,ATLAS_HPS_ACTION,ATLAS_HPS_SUCCESS)!=0&&f.ops==n);CHECK(g.faulted);
 b=init(&g,&f);arm(b);claim(b,&f,true);n=f.ops;CHECK(b.read(b.context,ATLAS_HPS_DATA,&v)!=0&&f.ops==n);
 b=init(&g,&f);arm(b);claim(b,&f,true);n=f.ops;CHECK(b.write(b.context,ATLAS_HPS_INDEX,0)!=0&&f.ops==n);
 b=init(&g,&f);arm(b);claim(b,&f,false);n=f.ops;CHECK(b.write(b.context,ATLAS_HPS_INDEX,1)!=0&&f.ops==n);
 b=init(&g,&f);arm(b);claim(b,&f,false);n=f.ops;CHECK(b.write(b.context,ATLAS_HPS_DATA,0xdead)!=0&&f.ops==n);
 b=init(&g,&f);arm(b);claim(b,&f,false);CHECK(b.write(b.context,ATLAS_HPS_INDEX,0)==0);n=f.ops;CHECK(b.write(b.context,ATLAS_HPS_DATA,0x10000)!=0&&f.ops==n);
 b=init(&g,&f);arm(b);claim(b,&f,false);f.epoch=43;n=f.ops;CHECK(b.read(b.context,ATLAS_HPS_STATE,&v)!=0&&f.ops==n&&g.faulted);
 b=init(&g,&f);arm(b);claim(b,&f,false);f.break_after_write=true;n=f.ops;CHECK(b.write(b.context,ATLAS_HPS_INDEX,0)!=0&&f.ops==n+1&&g.faulted);n=f.ops;CHECK(b.write(b.context,ATLAS_HPS_INDEX,0)!=0&&f.ops==n);
 b=init(&g,&f);arm(b);n=f.ops;CHECK(b.write(b.context,ATLAS_HPS_ACTION,0xfeed)!=0&&f.ops==n);
 /* No wrong session, stale/reused id, unexpected live state or
  * uncertain link can lead to a subsequent physical side effect. */
 b=init(&g,&f);arm(b);n=f.ops;CHECK(b.write(b.context,ATLAS_HPS_SESSION,124)!=0&&f.ops==n);
 b=init(&g,&f);arm(b);n=f.ops;CHECK(b.write(b.context,ATLAS_HPS_ACTION,ATLAS_HPS_ARM)!=0&&f.ops==n);
 b=init(&g,&f);arm(b);claim(b,&f,true);CHECK(b.write(b.context,ATLAS_HPS_ACTION,ATLAS_HPS_FAIL|(ATLAS_IMAGE_READ_ONLY<<8))==0);n=f.ops;CHECK(b.write(b.context,ATLAS_HPS_ID,1)!=0&&f.ops==n);
 b=init(&g,&f);arm(b);CHECK(b.write(b.context,ATLAS_HPS_ID,1)==0);f.id=2;f.state=ATLAS_HPS_ARMED|ATLAS_HPS_BUSY|ATLAS_HPS_QUEUED;n=f.writes;CHECK(b.write(b.context,ATLAS_HPS_ACTION,ATLAS_HPS_CLAIM)!=0&&f.writes==n);
 b=init(&g,&f);arm(b);CHECK(b.write(b.context,ATLAS_HPS_ID,1)==0);f.id=1;f.session=124;f.state=ATLAS_HPS_ARMED|ATLAS_HPS_BUSY|ATLAS_HPS_QUEUED;n=f.writes;CHECK(b.write(b.context,ATLAS_HPS_ACTION,ATLAS_HPS_CLAIM)!=0&&f.writes==n);
 b=init(&g,&f);arm(b);CHECK(b.write(b.context,ATLAS_HPS_ID,1)==0);f.id=1;f.state=ATLAS_HPS_ARMED|ATLAS_HPS_BUSY|ATLAS_HPS_QUEUED|ATLAS_HPS_BUFFER_VALID;n=f.writes;CHECK(b.write(b.context,ATLAS_HPS_ACTION,ATLAS_HPS_CLAIM)!=0&&f.writes==n);
 b=init(&g,&f);arm(b);claim(b,&f,true);n=f.ops;CHECK(b.write(b.context,ATLAS_HPS_ACTION,ATLAS_HPS_FAIL|(ATLAS_IMAGE_IO<<8))!=0&&f.ops==n);
 b=init(&g,&f);arm(b);claim(b,&f,false);f.active=false;v=0xdeadbeef;n=f.ops;CHECK(b.read(b.context,ATLAS_HPS_STATE,&v)!=0&&v==0&&f.ops==n);
 CHECK(atlas_boot_sector_guard_open(&g,(atlas_sector_bus){&f,rd,wr},&f,fence,42)!=0);
 printf("PASS boot sector typed guard %u checks, no physical access\n",checks);return 0;
}
