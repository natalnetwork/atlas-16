#include <stdio.h>
#include <stdlib.h>
#include "../Software/tools/atlas_ddr_diag_host.h"
static unsigned checks,reads,writes;
#define CHECK(x) do{++checks;if(!(x)){fprintf(stderr,"FAIL DDR co-sim %d: %s\n",__LINE__,#x);exit(1);}}while(0)
static uint32_t tx(unsigned op,unsigned index,uint32_t value){printf("%x %x %x\n",op,index,value);fflush(stdout);uint32_t r;CHECK(scanf("%x",&r)==1);return r;}
static int br(void *ctx,unsigned a,uint32_t *v){(void)ctx;++reads;*v=tx(0,a,0);return 0;}
static int bw(void *ctx,unsigned a,uint32_t v){(void)ctx;++writes;(void)tx(1,a,v);return 0;}
static bool let_scan_finish(void *context,const atlas_ddr_diag_stats *st){(void)context;CHECK(st!=NULL);(void)tx(2,0,0);return true;}
int main(void){
    atlas_sector_bus bus={.read=br,.write=bw};atlas_ddr_diag_session s=ATLAS_DDR_DIAG_SESSION_INIT;
    /* Synthetic bench capability only: never a physical boot reservation. */
    atlas_ddr_window_proof p={.byte_base=0x08000000,.size_bytes=0x08000000,.kernel_reserved=true,.no_map=true,.exclusive_owner=true,.bridge_ready=true,.firmware_clear=true,.verified_bitstream=true};atlas_ddr_diag_stats stats;
    CHECK(tx(2,0,0)==0&&tx(2,1,0)==0);
    atlas_ddr_probe_result probe;CHECK(atlas_ddr_diag_probe(bus,&probe)==ATLAS_DDR_OK&&probe.line_base==0&&writes==0);
    p.no_map=false;CHECK(atlas_ddr_diag_arm(&s,bus,p,50)==ATLAS_DDR_PROOF_MISSING&&writes==0);p.no_map=true;
    CHECK(atlas_ddr_diag_arm(&s,bus,p,50)==ATLAS_DDR_OK);CHECK(tx(2,2,0)==1&&tx(2,0,0)==0&&tx(2,1,0)==0);
    CHECK(atlas_ddr_diag_start(&s,50)==ATLAS_DDR_OK);CHECK(tx(2,0,0)==256&&tx(2,1,0)==16);
    /* 64-word synthetic fixture completes, but host full-size safety gate
       MUST NOT treat a smaller scan as proof of all 128 MiB. */
    CHECK(atlas_ddr_diag_poll(&s,&stats)==ATLAS_DDR_PROTOCOL_ERROR);
    CHECK(stats.written==256&&stats.verified==256&&stats.errors==0);
    CHECK(atlas_ddr_diag_revoke(&s,50)==ATLAS_DDR_OK&&!s.reservation_required&&tx(2,2,0)==0);
    s=(atlas_ddr_diag_session)ATLAS_DDR_DIAG_SESSION_INIT;
    CHECK(atlas_ddr_diag_execute(&s,bus,p,50,5,let_scan_finish,NULL,&stats)==ATLAS_DDR_PROTOCOL_ERROR);
    CHECK(stats.written==256&&stats.verified==256&&stats.errors==0&&s.reservation_required);
    CHECK(atlas_ddr_diag_revoke(&s,50)==ATLAS_DDR_OK&&!s.reservation_required&&tx(2,2,0)==0);
    fprintf(stderr,"PASS actual C/Avalon/DDR guard/diagnostic co-sim %u checks, %u reads %u writes; no premature access or false full-size PASS\n",checks,reads,writes);return 0;
}
