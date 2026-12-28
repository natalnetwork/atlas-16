#include "atlas_hps_loader.h"

enum { MB_CMD=0, MB_STATUS=1, MB_ADDR=2, MB_DATA=3,
       MB_ABI=0x1e, MB_ID=0x1f, HALT=4, LOAD_ROM=2, RUN=6 };
static bool read_eq(atlas_sector_bus bus,unsigned addr,uint32_t expected)
{
    uint32_t v;
    return bus.read(bus.context,addr,&v)==0&&v==expected;
}
static bool held(atlas_sector_bus bus)
{
    uint32_t v;
    return bus.read(bus.context,MB_STATUS,&v)==0&&(v&3u)==3u;
}

atlas_load_result atlas_hps_load_rom(atlas_sector_bus bus,const uint16_t *words,
                                     size_t count,bool release)
{
    if(!bus.read||!bus.write||!words||count==0||count>32768)return ATLAS_LOAD_ARGUMENT;
    uint32_t magic,abi;
    if(bus.read(bus.context,MB_ID,&magic)||bus.read(bus.context,MB_ABI,&abi))
        return ATLAS_LOAD_LINK_ERROR;
    if(magic!=0x41543136u||(abi!=0x00010000u&&abi!=0x00010001u))return ATLAS_LOAD_ABI_MISMATCH;
    if(bus.write(bus.context,MB_CMD,HALT)||!held(bus))
        return ATLAS_LOAD_HOLD_UNCONFIRMED;
    for(size_t i=0;i<count;++i){
        if(!held(bus)||
           bus.write(bus.context,MB_ADDR,(uint32_t)i)||
           bus.write(bus.context,MB_DATA,words[i])||
           !read_eq(bus,MB_ADDR,(uint32_t)i)||
           !read_eq(bus,MB_DATA,words[i])||
           bus.write(bus.context,MB_CMD,LOAD_ROM)||
           !held(bus))return ATLAS_LOAD_TRANSFER_FAILED;
    }
    if(release){
        uint32_t status;
        if(bus.write(bus.context,MB_CMD,RUN)||
           bus.read(bus.context,MB_STATUS,&status)||(status&3u)!=1u)
            return ATLAS_LOAD_RELEASE_UNCONFIRMED;
    }
    return ATLAS_LOAD_OK;
}
