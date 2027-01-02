#ifndef ATLAS_R10_FINAL_RESET_H
#define ATLAS_R10_FINAL_RESET_H
#include "atlas_r10_master_idle.h"
/* Scope: only the final SDMMC peripheral reset after the exact pinned
 * boot files are already in RAM, controller idle and internal DMA off. */
struct atlas_r10_final_reset_session {unsigned started;};
struct atlas_r10_final_reset_ops {
    void *context;
    int (*observe)(void *,struct atlas_r10_reset_sample *);
    int (*mmc_quiesce)(void *); /* trusted one-shot final read fence */
    int (*set_mmc_reset)(void *,uint32_t,uint32_t);
};
int atlas_r10_final_reset(struct atlas_r10_final_reset_session *,
    const struct atlas_r10_final_reset_ops *,int pinned_images_verified,int no_further_mmc_commands);
#endif
