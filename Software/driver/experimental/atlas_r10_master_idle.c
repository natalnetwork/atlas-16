/* MIT — pure Cyclone V register evidence. No register addresses or I/O. */
#include "atlas_r10_master_idle.h"
#define BIT(n) (UINT32_C(1)<<(n))
enum atlas_r10_mmc_state atlas_r10_mmc_idle(const struct atlas_r10_mmc_sample *a,const struct atlas_r10_mmc_sample *b){
    if(!a||!b||a->ctrl!=b->ctrl||a->status!=b->status||a->idsts!=b->idsts||
       a->cmd!=b->cmd||a->bmod!=b->bmod)return ATLAS_MMC_UNQUALIFIED;
    /* Official register map: command FSM [7:4], card/data busy
     * [10:9], FIFO count [29:17], empty bit 2, full bit 3;
     * IDMAC FSM [16:13] = 0 means idle, error fields must be clear.
     * U-Boot's historic CTRL DMA_EN bit 5 is additionally refused,
     * not treated as independent evidence of IDMAC idle. */
    if((a->status&(UINT32_C(0x3ffe0000)|0x6f8u))||!(a->status&BIT(2))||
       (a->idsts&(0x1fe00u|BIT(5)|BIT(4)|BIT(2)))||
       (a->ctrl&(0x7u|BIT(5)|0xfc0u))||
       (a->cmd&(BIT(31)|0x0f000000u))||(a->bmod&BIT(0)))return ATLAS_MMC_UNQUALIFIED;
    /* Both enable indicators must agree; enabled-but-idle does not
     * imply disabled or safe automatic reset. */
    if(!!(a->ctrl&BIT(25))!=!!(a->bmod&BIT(7)))return ATLAS_MMC_UNQUALIFIED;
    return a->ctrl&BIT(25)?ATLAS_MMC_IDLE_INTERNAL_ENABLED:ATLAS_MMC_IDLE_INTERNAL_DISABLED;
}
int atlas_r10_peripheral_reset_observed(const struct atlas_r10_reset_sample *a,const struct atlas_r10_reset_sample *b){
    return a&&b&&a->per==b->per&&a->per2==b->per2&&a->bridge==b->bridge&&a->ports==b->ports&&
           (a->per&ATLAS_R10_PER_MASTER_MASK)==ATLAS_R10_PER_MASTER_MASK&&
           !(a->per&(BIT(29)|BIT(16)|BIT(8)|BIT(6)))&&(a->per2&0xffu)==0xffu&&
           a->bridge==7u&&a->ports==0u;
}
