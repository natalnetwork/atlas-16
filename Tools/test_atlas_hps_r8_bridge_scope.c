/* Exhaustive register-only state classification; no actual bridge action. */
#include "atlas_hps_bridge_readback.h"
#include <assert.h>
#include <stdio.h>
int main(void){
    unsigned checks=0;const unsigned pin=0x1ff;
    for(unsigned reset=0;reset<8;++reset)for(unsigned ports=0;ports<=AB_F2S_MASK;++ports){
        struct atlas_bridge_readback s[4]={
          {AB_LW,AB_RESET_RAW|AB_REMAP_SHADOW,reset&1,0x10,(reset&1)?0:0x10,0,0,0},
          {AB_H2F,AB_RESET_RAW|AB_REMAP_SHADOW,(reset>>1)&1,0x8,(reset&2)?0:0x8,0,0,0},
          {AB_F2H,AB_RESET_RAW,(reset>>2)&1,0,0,0,0,0},
          {AB_F2S,AB_PORT_BITS|AB_HANDOFF,0,0,0,pin,pin,ports}
        };
        enum atlas_r8_bridge_scope want=AB_R8_OTHER;
        if(reset==7&&ports==0)want=AB_R8_ISOLATED_BITS;
        if(reset==6&&ports==0)want=AB_R8_LW_ONLY_BITS;
        if(reset==6&&ports==pin)want=AB_R8_LW_DDR_BITS;
        assert(atlas_r8_bridge_scope(s,4,pin)==want);++checks;
        if(reset==6&&(ports==0||ports==pin)){
            s[0].flags=AB_RESET_RAW;s[0].remap_shadow=0;
            assert(atlas_r8_bridge_scope(s,4,pin)==AB_R8_OTHER);++checks;
        }
    }
    struct atlas_bridge_readback s[4]={
          {AB_LW,AB_RESET_RAW|AB_REMAP_SHADOW,1,0x10,0x10,0,0,0},
          {AB_H2F,AB_RESET_RAW|AB_REMAP_SHADOW,1,0x8,0,0,0,0},
          {AB_F2H,AB_RESET_RAW,1,0,0,0,0,0},
          {AB_F2S,AB_PORT_BITS|AB_HANDOFF,0,0,0,pin,pin,0}};
    assert(atlas_r8_bridge_scope(s,4,pin)==AB_R8_OTHER);++checks;
    s[0].remap_shadow=0;assert(atlas_r8_bridge_scope(s,4,0x111)==AB_R8_INVALID);++checks;
    printf("PASS %u exact R8 bridge state observations, no authority or physical access\n",checks);
}
