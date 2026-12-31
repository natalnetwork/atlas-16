#include "atlas_hps_bridge_readback.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned checks;
#define CHECK(x) do{++checks;if(!(x)){fprintf(stderr,"FAIL line %d: %s\n",__LINE__,#x);exit(1);}}while(0)
static struct atlas_bridge_readback f2s(__u32 pin,__u32 ports){
    return (struct atlas_bridge_readback){AB_F2S,AB_PORT_BITS|AB_HANDOFF,0,0,0,pin,pin,ports};
}
int main(void){
    const __u32 masks[]={1,0x111,0x3fff};
    for(size_t m=0;m<sizeof masks/sizeof *masks;++m){
        __u32 pin=masks[m];
        for(__u32 p=0;p<=AB_F2S_MASK;++p){
            struct atlas_bridge_readback s=f2s(pin,p);
            enum atlas_f2s_control expect=p==0?AB_F2S_ALL_PORT_BITS_ZERO:p==pin?AB_F2S_EXPECTED_PORT_BITS:AB_F2S_OTHER_PORT_BITS;
            CHECK(atlas_f2s_classify(&s,pin)==expect);
        }
    }
    for(unsigned m=0;m<11;++m){
        struct atlas_bridge_readback s=f2s(0x111,0);__u32 pin=0x111;
        switch(m){
        case 0:pin=0;s.handoff_at_probe=s.handoff_now=pin;break;case 1:pin=1u<<16;s.handoff_at_probe=s.handoff_now=pin;break;case 2:s.role=AB_H2F;break;
        case 3:s.flags^=AB_HANDOFF;break;case 4:s.flags|=AB_RESET_RAW;break;
        case 5:s.handoff_at_probe^=1;break;case 6:s.handoff_now^=1;break;
        case 7:s.enabled_ports=1u<<31;break;case 8:s.reset_status=1;break;
        case 9:s.remap_mask=0x8;break;case 10:s.remap_shadow=0x8;break;
        }
        CHECK(atlas_f2s_classify(&s,pin)==AB_F2S_INVALID);
    }
    struct atlas_bridge_readback rows[]={
        {AB_LW,AB_RESET_RAW,0,0x10,0,0,0,0},
        {AB_H2F,AB_RESET_RAW|AB_REMAP_SHADOW,1,0x8,0x8,0,0,0},
        {AB_F2H,AB_RESET_RAW,1,0,0,0,0,0},
        {AB_F2S,AB_PORT_BITS|AB_HANDOFF,0,0,0,0x111,0x111,0x10}};
    /* Mixed port bits remain a valid *observation*, never classified as
     * isolated. Raw HPS reset and shadow fields are not physical proof. */
    CHECK(!atlas_bridge_validate_inventory(rows,4,0x111));
    CHECK(atlas_f2s_classify(&rows[3],0x111)==AB_F2S_OTHER_PORT_BITS);
    for(unsigned m=0;m<10;++m){
        struct atlas_bridge_readback r[4];memcpy(r,rows,sizeof r);size_t n=4;
        switch(m){
        case 0:n=3;break;case 1:r[0].role=AB_H2F;break;case 2:r[0].flags=0;break;
        case 3:r[0].reset_status=2;break;case 4:r[0].remap_mask=8;break;
        case 5:r[0].remap_shadow=0x10;break;case 6:r[1].remap_shadow=0x10;break;
        case 7:r[2].flags|=AB_REMAP_SHADOW;break;case 8:r[2].enabled_ports=1;break;
        case 9:r[3].handoff_now=0;break;
        }
        CHECK(atlas_bridge_validate_inventory(r,n,0x111)!=0);
    }
    printf("PASS %u bridge register observation checks; no physical access\n",checks);return 0;
}
