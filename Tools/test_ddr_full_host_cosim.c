#include <stdio.h>
#include <stdlib.h>
#include "../Software/tools/atlas_ddr_full_host.h"
static unsigned checks,reads,writes;
#define CHECK(x) do{++checks;if(!(x)){fprintf(stderr,"FAIL full DDR co-sim %d: %s\n",__LINE__,#x);exit(1);}}while(0)
static uint32_t tx(unsigned op,unsigned index,uint32_t value){printf("%x %x %x\n",op,index,value);fflush(stdout);uint32_t r;CHECK(scanf("%x",&r)==1);return r;}
static int br(void *ctx,unsigned a,uint32_t *v){(void)ctx;++reads;*v=tx(0,a,0);return 0;}
static int bw(void *ctx,unsigned a,uint32_t v){(void)ctx;++writes;(void)tx(1,a,v);return 0;}
int main(void){
 atlas_sector_bus bus={.read=br,.write=bw};atlas_ddr_full_session s=ATLAS_DDR_FULL_SESSION_INIT;
 atlas_ddr_window_proof p={.byte_base=0x08000000,.size_bytes=0x08000000,.kernel_reserved=true,.no_map=true,.exclusive_owner=true,.bridge_ready=true,.firmware_clear=true,.verified_bitstream=true};
 const uint16_t rom[]={42,0xec10,0x7000,0xe308,0x7000,0xfc10,123,0xe308,8,0xea87};
 CHECK(tx(2,0,0)==0&&tx(2,3,0)==0);
 CHECK(atlas_ddr_full_arm(&s,bus,p,50)==ATLAS_DDR_OK&&tx(2,2,0)==1&&tx(2,3,0)==0);
 CHECK(atlas_ddr_full_start(&s,50)==ATLAS_DDR_OK&&tx(2,3,0)==0&&tx(2,6,0)==1);
 CHECK(atlas_ddr_full_load(&s,rom,sizeof rom/sizeof *rom,true)==ATLAS_LOAD_OK);
 CHECK(tx(2,4,0)==42&&tx(2,5,0)==42&&tx(2,0,0)==1&&tx(2,3,0)>0);
 CHECK(atlas_ddr_full_revoke(&s,50)==ATLAS_DDR_OK&&!s.reservation_required&&tx(2,2,0)==0);
 fprintf(stderr,"PASS full C lifecycle + real Avalon/Atlas CPU/guard/synthetic DDR, %u checks, %u reads %u writes\n",checks,reads,writes);return 0;
}
