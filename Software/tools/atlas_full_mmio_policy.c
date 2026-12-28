#include "atlas_full_mmio_policy.h"
#include "atlas_sector_service.h"
bool atlas_full_read_allowed(bool interactive,unsigned a){
    return a==0||a==1||a==2||a==3||a==11||a==30||a==31||
        (interactive&&(a==5||a==14||(a>=ATLAS_HPS_STATE&&a<=ATLAS_HPS_ERROR)));
}
bool atlas_full_write_allowed(bool interactive,size_t rom_words,unsigned a,uint32_t v){
    if(a==0)return v==0xa716dd11u||v==0xa716dd12u||v==0xa716dd13u||v==2||v==4||v==6;
    if(a==2)return v<rom_words;
    if(a==3)return v<=65535u||v==0x30000000u;
    if(!interactive)return false;
    if(a==5)return v==0||(v>=32&&v<=126)||v==128||v==129||v==140;
    if(a==14)return (v>>24)==0xa6u&&(v&1023u)<854u&&((v>>10)&511u)<480u&&
        ((v&0x00800000u)||!(v&0x00780000u));
    if(a==ATLAS_HPS_SESSION||a==ATLAS_HPS_ID)return v!=0;
    if(a==ATLAS_HPS_ACTION)return v<=ATLAS_HPS_CLEAR_REJECT||
        ((v&255u)==ATLAS_HPS_FAIL&&((v>>8)<=ATLAS_IMAGE_WRITE_UNCERTAIN||(v>>8)==ATLAS_HPS_ERR_PROTOCOL));
    if(a==ATLAS_HPS_INDEX)return v<256u;
    if(a==ATLAS_HPS_DATA)return v<=65535u;
    return false;
}
