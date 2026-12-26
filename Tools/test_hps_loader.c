#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../Software/tools/atlas_hps_loader.h"

static unsigned checks;
#define CHECK(x) do{++checks;if(!(x)){fprintf(stderr,"FAIL line %d: %s\n",__LINE__,#x);exit(1);}}while(0)
typedef struct {
    uint32_t magic,abi;
    bool held;
    uint16_t addr,data,rom[32768];
    unsigned writes,loads,run_count,fail_after;
    bool ignore_halt,ignore_run;
} fixture;
static int br(void *ctx,unsigned a,uint32_t *v)
{
    fixture *f=ctx;
    switch(a){
    case 0x1f:*v=f->magic;break;
    case 0x1e:*v=f->abi;break;
    case 1:*v=1u|(f->held?2u:0u);break;
    case 2:*v=f->addr;break;
    case 3:*v=f->data;break;
    default:CHECK(0);
    }
    return 0;
}
static int bw(void *ctx,unsigned a,uint32_t v)
{
    fixture *f=ctx;++f->writes;
    if(f->fail_after&&f->writes>=f->fail_after)return -1;
    switch(a){
    case 0:
        if(v==4){if(!f->ignore_halt)f->held=true;}
        else if(v==6){++f->run_count;if(!f->ignore_run)f->held=false;}
        else if(v==2){CHECK(f->held&&f->addr==f->loads);f->rom[f->addr]=f->data;++f->loads;}
        else CHECK(0);
        break;
    case 2:CHECK(f->held&&v<32768);f->addr=(uint16_t)v;break;
    case 3:CHECK(f->held&&v<65536);f->data=(uint16_t)v;break;
    default:CHECK(0);
    }
    return 0;
}
static atlas_sector_bus bus(fixture *f){return (atlas_sector_bus){.context=f,.read=br,.write=bw};}
int main(void)
{
    fixture f={.magic=0x41543136,.abi=0x10000};
    uint16_t words[32768];
    for(unsigned i=0;i<32768;++i)words[i]=(uint16_t)(0x1234^i);
    CHECK(atlas_hps_load_rom(bus(&f),words,0,true)==ATLAS_LOAD_ARGUMENT&&f.writes==0);
    CHECK(atlas_hps_load_rom(bus(&f),words,32769,true)==ATLAS_LOAD_ARGUMENT&&f.writes==0);
    f.magic=0;CHECK(atlas_hps_load_rom(bus(&f),words,1,true)==ATLAS_LOAD_ABI_MISMATCH&&f.writes==0);
    f.magic=0x41543136;f.abi=0x20000;CHECK(atlas_hps_load_rom(bus(&f),words,1,true)==ATLAS_LOAD_ABI_MISMATCH&&f.writes==0);
    f.abi=0x10000;f.ignore_halt=true;
    CHECK(atlas_hps_load_rom(bus(&f),words,2,true)==ATLAS_LOAD_HOLD_UNCONFIRMED&&f.loads==0&&f.run_count==0);
    f=(fixture){.magic=0x41543136,.abi=0x10000};
    CHECK(atlas_hps_load_rom(bus(&f),words,32768,true)==ATLAS_LOAD_OK);
    CHECK(f.loads==32768&&f.run_count==1&&!f.held&&memcmp(words,f.rom,sizeof words)==0);
    f=(fixture){.magic=0x41543136,.abi=0x10000};
    CHECK(atlas_hps_load_rom(bus(&f),words,17,false)==ATLAS_LOAD_OK);
    CHECK(f.loads==17&&f.run_count==0&&f.held);
    f=(fixture){.magic=0x41543136,.abi=0x10000,.fail_after=7};
    CHECK(atlas_hps_load_rom(bus(&f),words,17,true)==ATLAS_LOAD_TRANSFER_FAILED&&f.loads==1&&f.run_count==0&&f.held);
    f=(fixture){.magic=0x41543136,.abi=0x10000,.ignore_run=true};
    CHECK(atlas_hps_load_rom(bus(&f),words,1,true)==ATLAS_LOAD_RELEASE_UNCONFIRMED&&f.loads==1&&f.run_count==1&&f.held);
    printf("PASS extended HPS ROM loader %u checks, full 32768-word image and fail-closed hold\n",checks);
    return 0;
}
