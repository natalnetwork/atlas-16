/* MIT — classify an independently observed CoreSight ETR. */
#include "atlas_r11_etr_idle.h"
int atlas_r11_etr_idle(const struct atlas_r11_etr_sample *a,const struct atlas_r11_etr_sample *b)
{
    unsigned i;
    if(!a||!b||a->clock_enable!=b->clock_enable||
       a->misc_reset!=b->misc_reset||a->mpu_reset!=b->mpu_reset||
       a->devid!=b->devid||a->integration!=b->integration||
       a->control!=b->control||a->status!=b->status)return 0;
    for(i=0;i<4;i++)if(a->component[i]!=b->component[i])return 0;
    if((a->clock_enable&0x30u)!=0x30u||(a->misc_reset&0xe000u)||
       a->mpu_reset!=2u)return 0;
    if(a->component[0]!=0x0du||a->component[1]!=0x90u||
       a->component[2]!=5u||a->component[3]!=0xb1u||
       (a->devid&0xc0u)!=0x40u)return 0;
    /* ITCTRL functional, CTL capture off; STS Ready and FtEmpty
       both set and MemErr clear. Full/Triggered/Empty are not drain. */
    return a->integration==0u&&a->control==0u&&(a->status&0x2cu)==0x0cu;
}
