#include <stdio.h>
#include <stdlib.h>
#include "../Software/tools/atlas_ddr_full_host.h"
static unsigned checks;
#define CHECK(x) do{++checks;if(!(x)){fprintf(stderr,"FAIL %d: %s\n",__LINE__,#x);exit(1);}}while(0)
enum {HOLD=1u<<21,VERIFIED=1u<<19,ACTIVE=1u<<16,DRAINED=1u<<18,Q=1u<<17};
typedef struct {uint32_t profile,flags,base,staged;bool cpu_halt,wrong_base,ignore_start,ignore_revoke,drop_on_rom;unsigned writes,arms,starts,revokes,loads,runs;uint16_t addr,data,rom[4];} fixture;
static fixture fresh(void){return(fixture){.profile=0x41544400,.flags=HOLD|DRAINED|Q,.cpu_halt=true};}
static int rd(void *ctx,unsigned a,uint32_t *v){
 fixture *f=ctx;
 switch(a){case 31:*v=0x41543136;break;case 30:*v=0x10000;break;case 0:*v=f->profile|((f->flags&HOLD)?0x31:0);break;case 1:*v=0xd3000001|f->flags|(f->cpu_halt?2:0);break;case 11:*v=(f->flags&HOLD)?f->base:0x8080;break;case 2:*v=f->addr;break;case 3:*v=f->data;break;default:CHECK(0);}
 return 0;
}
static int wr(void *ctx,unsigned a,uint32_t v){
 fixture *f=ctx;f->writes++;
 if(a==3&&(f->flags&HOLD)){CHECK(!(f->flags&ACTIVE));f->staged=v;return 0;}
 if(a==0&&v==0xa716dd11){f->arms++;f->base=(f->staged>>5)+(f->wrong_base?1:0);f->flags=ACTIVE|VERIFIED|HOLD|DRAINED;return 0;}
 if(a==0&&v==0xa716dd13){f->starts++;if(!f->ignore_start){f->flags=VERIFIED|ACTIVE|DRAINED;f->cpu_halt=true;}return 0;}
 if(a==0&&v==0xa716dd12){f->revokes++;if(!f->ignore_revoke){f->flags=HOLD|DRAINED|Q;f->base=0;f->cpu_halt=true;}return 0;}
 CHECK((f->flags&(ACTIVE|VERIFIED|HOLD))==(ACTIVE|VERIFIED));
 if(a==0&&v==4){f->cpu_halt=true;return 0;}
 if(a==0&&v==2){CHECK(f->cpu_halt&&f->addr<4);f->rom[f->addr]=f->data;f->loads++;if(f->drop_on_rom)f->flags=HOLD|DRAINED|Q;return 0;}
 if(a==0&&v==6){f->runs++;f->cpu_halt=false;return 0;}
 if(a==2){f->addr=(uint16_t)v;return 0;}
 if(a==3){f->data=(uint16_t)v;return 0;}
 CHECK(0);return -1;
}
static atlas_sector_bus bus(fixture *f){return(atlas_sector_bus){f,rd,wr};}
static atlas_ddr_window_proof proof(void){return(atlas_ddr_window_proof){0x30000000,0x08000000,true,true,true,true,true,true};}
int main(void){
 fixture f=fresh();atlas_ddr_full_session s=ATLAS_DDR_FULL_SESSION_INIT;atlas_ddr_window_proof p=proof();uint16_t words[]={42,0xec10,123,0xe308};
 CHECK(atlas_ddr_full_load(&s,words,4,true)==ATLAS_LOAD_HOLD_UNCONFIRMED&&f.writes==0);
 CHECK(!atlas_ddr_full_guest_active(&s)&&s.run_epoch==0);
 atlas_ddr_diag_result probe=atlas_ddr_full_probe(bus(&f));CHECK(probe==ATLAS_DDR_OK&&f.writes==0);
 f.base=1;CHECK(atlas_ddr_full_probe(bus(&f))==ATLAS_DDR_BUSY&&f.writes==0);f.base=0;
 f.flags|=ACTIVE;CHECK(atlas_ddr_full_probe(bus(&f))==ATLAS_DDR_BUSY&&f.writes==0);f=fresh();
 f.profile=0x44445200;CHECK(atlas_ddr_full_arm(&s,bus(&f),p,3)==ATLAS_DDR_ABI_MISMATCH&&f.writes==0);
 f=fresh();p.no_map=false;CHECK(atlas_ddr_full_arm(&s,bus(&f),p,3)==ATLAS_DDR_PROOF_MISSING&&f.writes==0);p=proof();
 CHECK(atlas_ddr_full_arm(&s,bus(&f),p,3)==ATLAS_DDR_OK&&f.arms==1&&s.reservation_required&&f.starts==0);
 CHECK(atlas_ddr_full_load(&s,words,4,true)==ATLAS_LOAD_HOLD_UNCONFIRMED&&f.runs==0);
 CHECK(atlas_ddr_full_start(&s,3)==ATLAS_DDR_OK&&f.starts==1&&f.cpu_halt);
 CHECK(!atlas_ddr_full_guest_active(&s)&&s.run_epoch==0);
 CHECK(atlas_ddr_full_load(&s,words,4,true)==ATLAS_LOAD_OK&&f.runs==1&&f.loads==4&&!f.cpu_halt);
 CHECK(f.rom[0]==42&&f.rom[3]==0xe308);
 CHECK(atlas_ddr_full_guest_active(&s)&&s.run_epoch==1);
 f.cpu_halt=true;CHECK(!atlas_ddr_full_guest_active(&s));
 f.cpu_halt=false;CHECK(!atlas_ddr_full_guest_active(&s)); // no implicit recovery
 CHECK(atlas_ddr_full_load(&s,words,4,false)==ATLAS_LOAD_OK&&!atlas_ddr_full_guest_active(&s)&&s.run_epoch==1);
 CHECK(atlas_ddr_full_load(&s,words,4,true)==ATLAS_LOAD_OK&&atlas_ddr_full_guest_active(&s)&&s.run_epoch==2);
 CHECK(atlas_ddr_full_revoke(&s,3)==ATLAS_DDR_OK&&!s.reservation_required&&f.revokes==1);
 f=fresh();s=(atlas_ddr_full_session)ATLAS_DDR_FULL_SESSION_INIT;f.wrong_base=true;
 CHECK(atlas_ddr_full_arm(&s,bus(&f),p,3)==ATLAS_DDR_ARM_UNCERTAIN&&f.starts==0&&s.reservation_required);
 CHECK(atlas_ddr_full_start(&s,3)!=ATLAS_DDR_OK&&f.starts==0);CHECK(atlas_ddr_full_revoke(&s,3)==ATLAS_DDR_OK);
 f=fresh();s=(atlas_ddr_full_session)ATLAS_DDR_FULL_SESSION_INIT;f.ignore_start=true;
 CHECK(atlas_ddr_full_arm(&s,bus(&f),p,3)==ATLAS_DDR_OK);
 CHECK(atlas_ddr_full_start(&s,3)==ATLAS_DDR_START_UNCERTAIN&&f.starts==1);
 CHECK(atlas_ddr_full_start(&s,3)!=ATLAS_DDR_OK&&f.starts==1);CHECK(atlas_ddr_full_revoke(&s,3)==ATLAS_DDR_OK);
 f=fresh();s=(atlas_ddr_full_session)ATLAS_DDR_FULL_SESSION_INIT;
 CHECK(atlas_ddr_full_arm(&s,bus(&f),p,3)==ATLAS_DDR_OK&&atlas_ddr_full_start(&s,3)==ATLAS_DDR_OK);
 f.drop_on_rom=true;CHECK(atlas_ddr_full_load(&s,words,4,true)==ATLAS_LOAD_TRANSFER_FAILED&&f.loads==1&&f.runs==0&&s.reservation_required);
 f.base=0;CHECK(atlas_ddr_full_revoke(&s,3)==ATLAS_DDR_OK);
 f=fresh();s=(atlas_ddr_full_session)ATLAS_DDR_FULL_SESSION_INIT;
 CHECK(atlas_ddr_full_arm(&s,bus(&f),p,3)==ATLAS_DDR_OK&&atlas_ddr_full_start(&s,3)==ATLAS_DDR_OK);
 CHECK(atlas_ddr_full_load(&s,words,4,true)==ATLAS_LOAD_OK&&atlas_ddr_full_guest_active(&s));
 f.ignore_revoke=true;CHECK(atlas_ddr_full_revoke(&s,3)==ATLAS_DDR_REVOKE_UNCERTAIN&&s.reservation_required&&!atlas_ddr_full_guest_active(&s));
 f.ignore_revoke=false;CHECK(atlas_ddr_full_revoke(&s,3)==ATLAS_DDR_OK&&!s.reservation_required);
 printf("PASS full DDR lifecycle, protected ROM load and revoke %u checks\n",checks);return 0;
}
