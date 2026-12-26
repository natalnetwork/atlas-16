#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include "../Software/tools/atlas_ddr_diag_host.h"
static unsigned checks;
#define CHECK(x) do{++checks;if(!(x)){fprintf(stderr,"FAIL %u: %s\n",__LINE__,#x);exit(1);}}while(0)
enum { ACTIVE=1u<<16,Q=1u<<17,DRAINED=1u<<18,VERIFIED=1u<<19,REJECT=1u<<20,HOLD=1u<<21,TRANSITION=1u<<22 };
typedef struct {
    uint32_t identity,abi,diag,flags,base,staged,status,memor[12];
    unsigned writes,arms,starts,revokes,fail_write,fail_read,reads;
    bool wrong_base,ignore_arm,ignore_start,ignore_revoke;
} fixture;
static fixture fresh(void){return (fixture){.identity=0x41543136,.abi=0x10000,.diag=0x44445231,.flags=HOLD|Q|DRAINED};}
static int read_bus(void *ctx,unsigned a,uint32_t *value){
    fixture *f=ctx;++f->reads;if(f->fail_read&&f->reads>=f->fail_read)return -1;
    switch(a){case 31:*value=f->identity;break;case 30:*value=f->abi;break;case 0:*value=f->diag;break;case 1:*value=0xd3000000|f->flags|f->status;break;case 11:*value=f->base;break;default:CHECK(a>=2&&a<=10);*value=f->memor[a];}return 0;
}
static int write_bus(void *ctx,unsigned a,uint32_t v){
    fixture *f=ctx;++f->writes;if(f->fail_write&&f->writes>=f->fail_write)return -1;
    if(a==3){CHECK(!(f->flags&ACTIVE));f->staged=v;}
    else{CHECK(a==0);if(v==0xa716dd11){++f->arms;if(!f->ignore_arm){f->base=(f->staged>>5)+(f->wrong_base?1:0);f->flags=ACTIVE|VERIFIED|HOLD|DRAINED;}}
    else if(v==0xa716dd13){++f->starts;CHECK((f->flags&(ACTIVE|VERIFIED|HOLD))==(ACTIVE|VERIFIED|HOLD));if(!f->ignore_start){f->flags=ACTIVE|VERIFIED;f->status=1;}}
    else if(v==0xa716dd12){++f->revokes;if(!f->ignore_revoke){f->flags=HOLD|Q|DRAINED;f->status=0;}}
    else CHECK(0);}return 0;
}
static atlas_sector_bus bus(fixture *f){return (atlas_sector_bus){f,read_bus,write_bus};}
static atlas_ddr_window_proof proof(void){return (atlas_ddr_window_proof){.byte_base=0x30000000,.size_bytes=0x08000000,.kernel_reserved=true,.no_map=true,.exclusive_owner=true,.bridge_ready=true,.firmware_clear=true,.verified_bitstream=true};}
static void done(fixture *f,bool errors){f->status=0x2b|(errors?0x10:0);f->memor[3]=0x10000000;f->memor[4]=0x10000000;f->memor[5]=errors?1:0;}
typedef struct {fixture *f;unsigned calls,finish_after;bool errors,cancel;} watcher;
static bool watch(void *ctx,const atlas_ddr_diag_stats *st){
    watcher *w=ctx;CHECK(st!=NULL);w->calls++;
    if(w->finish_after==w->calls)done(w->f,w->errors);
    return !w->cancel;
}
int main(void){
    fixture f=fresh();atlas_ddr_diag_session s=ATLAS_DDR_DIAG_SESSION_INIT;atlas_ddr_window_proof p=proof();atlas_ddr_diag_stats stats;
    p.kernel_reserved=false;CHECK(atlas_ddr_diag_arm(&s,bus(&f),p,3)==ATLAS_DDR_PROOF_MISSING&&f.writes==0);
    p=proof();p.byte_base=0x3c000000;CHECK(atlas_ddr_diag_arm(&s,bus(&f),p,3)==ATLAS_DDR_ARGUMENT&&f.writes==0);
    p=proof();p.byte_base++;CHECK(atlas_ddr_diag_arm(&s,bus(&f),p,3)==ATLAS_DDR_ARGUMENT&&f.writes==0);
    p=proof();f.diag=0;CHECK(atlas_ddr_diag_arm(&s,bus(&f),p,3)==ATLAS_DDR_ABI_MISMATCH&&f.writes==0);f.diag=0x44445231;
    f.flags=ACTIVE|VERIFIED;CHECK(atlas_ddr_diag_arm(&s,bus(&f),p,3)==ATLAS_DDR_BUSY&&f.writes==0);f.flags=HOLD|Q|DRAINED;
    CHECK(atlas_ddr_diag_start(&s,3)==ATLAS_DDR_ARGUMENT&&f.writes==0);
    CHECK(atlas_ddr_diag_arm(&s,bus(&f),p,3)==ATLAS_DDR_OK&&f.arms==1&&f.starts==0&&s.reservation_required);
    CHECK(atlas_ddr_diag_start(&s,3)==ATLAS_DDR_OK&&f.starts==1);
    CHECK(atlas_ddr_diag_poll(&s,&stats)==ATLAS_DDR_RUNNING);
    done(&f,false);CHECK(atlas_ddr_diag_poll(&s,&stats)==ATLAS_DDR_PASS&&stats.written==0x10000000&&stats.verified==0x10000000&&stats.errors==0);
    f.memor[4]=1;CHECK(atlas_ddr_diag_poll(&s,&stats)==ATLAS_DDR_PROTOCOL_ERROR);done(&f,true);CHECK(atlas_ddr_diag_poll(&s,&stats)==ATLAS_DDR_TEST_ERRORS);
    f.ignore_revoke=true;CHECK(atlas_ddr_diag_revoke(&s,3)==ATLAS_DDR_REVOKE_UNCERTAIN&&s.reservation_required);
    f.ignore_revoke=false;CHECK(atlas_ddr_diag_revoke(&s,3)==ATLAS_DDR_OK&&!s.reservation_required);
    f=fresh();s=(atlas_ddr_diag_session)ATLAS_DDR_DIAG_SESSION_INIT;f.wrong_base=true;
    CHECK(atlas_ddr_diag_arm(&s,bus(&f),p,3)==ATLAS_DDR_ARM_UNCERTAIN&&f.starts==0&&s.reservation_required);
    CHECK(atlas_ddr_diag_start(&s,3)!=ATLAS_DDR_OK&&f.starts==0);CHECK(atlas_ddr_diag_revoke(&s,3)==ATLAS_DDR_OK);
    f=fresh();s=(atlas_ddr_diag_session)ATLAS_DDR_DIAG_SESSION_INIT;f.fail_write=2;
    CHECK(atlas_ddr_diag_arm(&s,bus(&f),p,3)==ATLAS_DDR_ARM_UNCERTAIN&&s.reservation_required&&f.starts==0);
    f.fail_write=0;CHECK(atlas_ddr_diag_revoke(&s,3)==ATLAS_DDR_OK);
    f=fresh();s=(atlas_ddr_diag_session)ATLAS_DDR_DIAG_SESSION_INIT;CHECK(atlas_ddr_diag_arm(&s,bus(&f),p,3)==ATLAS_DDR_OK);f.base++;
    CHECK(atlas_ddr_diag_start(&s,3)==ATLAS_DDR_START_UNCERTAIN&&f.starts==0&&s.reservation_required);
    CHECK(atlas_ddr_diag_revoke(&s,3)==ATLAS_DDR_OK);
    f=fresh();s=(atlas_ddr_diag_session)ATLAS_DDR_DIAG_SESSION_INIT;CHECK(atlas_ddr_diag_arm(&s,bus(&f),p,3)==ATLAS_DDR_OK);f.ignore_start=true;
    CHECK(atlas_ddr_diag_start(&s,3)==ATLAS_DDR_START_UNCERTAIN&&f.starts==1);
    CHECK(atlas_ddr_diag_start(&s,3)!=ATLAS_DDR_OK&&f.starts==1);
    CHECK(atlas_ddr_diag_revoke(&s,3)==ATLAS_DDR_OK);
    f=fresh();s=(atlas_ddr_diag_session)ATLAS_DDR_DIAG_SESSION_INIT;watcher w={&f,0,2,false,false};
    CHECK(atlas_ddr_diag_execute(&s,bus(&f),p,3,5,watch,&w,&stats)==ATLAS_DDR_PASS);
    CHECK(w.calls==2&&f.arms==1&&f.starts==1&&f.revokes==0&&s.reservation_required&&stats.written==0x10000000);
    CHECK(atlas_ddr_diag_revoke(&s,3)==ATLAS_DDR_OK&&!s.reservation_required);
    f=fresh();s=(atlas_ddr_diag_session)ATLAS_DDR_DIAG_SESSION_INIT;w=(watcher){&f,0,1,true,false};
    CHECK(atlas_ddr_diag_execute(&s,bus(&f),p,3,5,watch,&w,&stats)==ATLAS_DDR_TEST_ERRORS&&stats.errors==1&&s.reservation_required);
    CHECK(atlas_ddr_diag_revoke(&s,3)==ATLAS_DDR_OK);
    f=fresh();s=(atlas_ddr_diag_session)ATLAS_DDR_DIAG_SESSION_INIT;w=(watcher){&f,0,0,false,false};
    CHECK(atlas_ddr_diag_execute(&s,bus(&f),p,3,2,watch,&w,&stats)==ATLAS_DDR_TIMEOUT&&w.calls==2&&s.reservation_required);
    CHECK(atlas_ddr_diag_revoke(&s,3)==ATLAS_DDR_OK);
    f=fresh();s=(atlas_ddr_diag_session)ATLAS_DDR_DIAG_SESSION_INIT;w=(watcher){&f,0,0,false,true};
    CHECK(atlas_ddr_diag_execute(&s,bus(&f),p,3,5,watch,&w,&stats)==ATLAS_DDR_CANCELLED&&w.calls==1&&s.reservation_required);
    CHECK(atlas_ddr_diag_revoke(&s,3)==ATLAS_DDR_OK);
    f=fresh();s=(atlas_ddr_diag_session)ATLAS_DDR_DIAG_SESSION_INIT;p=proof();p.exclusive_owner=false;
    CHECK(atlas_ddr_diag_execute(&s,bus(&f),p,3,5,watch,&w,&stats)==ATLAS_DDR_PROOF_MISSING&&f.writes==0&&!s.reservation_required);
    p=proof();f=fresh();s=(atlas_ddr_diag_session)ATLAS_DDR_DIAG_SESSION_INIT;f.ignore_start=true;
    CHECK(atlas_ddr_diag_execute(&s,bus(&f),p,3,5,watch,&w,&stats)==ATLAS_DDR_START_UNCERTAIN&&f.starts==1&&s.reservation_required);
    CHECK(atlas_ddr_diag_revoke(&s,3)==ATLAS_DDR_OK);
    printf("PASS host DDR diagnostic control %u checks, no live MMIO\n",checks);return 0;
}
