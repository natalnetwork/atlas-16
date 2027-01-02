#ifndef ATLAS_R10_MMC_QUIESCE_H
#define ATLAS_R10_MMC_QUIESCE_H
#include "atlas_r10_master_idle.h"
/* Trusted final boot path only. No automatic reset, retry or media command. */
enum atlas_r10_mmc_register {ATLAS_R10_MMC_BMOD=1,ATLAS_R10_MMC_CTRL=2};
struct atlas_r10_mmc_quiesce_session {unsigned started;};
struct atlas_r10_mmc_quiesce_ops {
    void *context;
    int (*observe)(void *,struct atlas_r10_mmc_sample *);
    /* Adapter must reread/check exact old register and write only new
       value, with device barriers. A nonzero result is uncertain. */
    int (*clear_enable)(void *,unsigned,uint32_t,uint32_t);
};
int atlas_r10_mmc_quiesce(struct atlas_r10_mmc_quiesce_session *,
    const struct atlas_r10_mmc_quiesce_ops *,int pinned_images_verified,int no_further_mmc_commands);
#endif
