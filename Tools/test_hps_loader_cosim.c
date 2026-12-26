#include <stdio.h>
#include <stdlib.h>
#include "../Software/tools/atlas_hps_loader.h"

static unsigned checks, writes, reads;
#define CHECK(x) do{++checks;if(!(x)){fprintf(stderr,"FAIL cosim loader line %d: %s\n",__LINE__,#x);exit(1);}}while(0)
static uint32_t tx(unsigned op,unsigned index,uint32_t value)
{
    printf("%x %x %x\n",op,index,value);fflush(stdout);
    uint32_t r;CHECK(scanf("%x",&r)==1);return r;
}
static unsigned fail_at=0;
static int br(void *ctx,unsigned a,uint32_t *v){(void)ctx;++reads;*v=tx(0,a,0);return 0;}
static int bw(void *ctx,unsigned a,uint32_t v)
{
    (void)ctx;++writes;
    if(fail_at&&writes>=fail_at)return -1;
    (void)tx(1,a,v);return 0;
}
int main(void)
{
    atlas_sector_bus bus={.read=br,.write=bw};
    const uint16_t program[]={42,0xec10,123,0xe308,4,0xea87};
    CHECK(atlas_hps_load_rom(bus,program,6,false)==ATLAS_LOAD_OK);
    CHECK(tx(2,0,0)==0&&tx(2,2,0)==1);
    CHECK(bw(NULL,0,6)==0);
    CHECK(tx(2,1,0)==42&&tx(2,2,0)==0);
    const uint16_t changed[]={99,0xec10,123,0xe308,4,0xea87};
    fail_at=writes+8;
    CHECK(atlas_hps_load_rom(bus,changed,6,true)==ATLAS_LOAD_TRANSFER_FAILED);
    CHECK(tx(2,0,0)==0&&tx(2,2,0)==1&&tx(2,1,0)==42);
    fail_at=0;
    CHECK(atlas_hps_load_rom(bus,changed,6,true)==ATLAS_LOAD_OK);
    CHECK(tx(2,1,0)==99&&tx(2,2,0)==0);
    fprintf(stderr,"PASS actual CPU/Avalon C loader %u checks, %u HPS reads %u writes, failed partial image never executed\n",checks,reads,writes);
    return 0;
}
