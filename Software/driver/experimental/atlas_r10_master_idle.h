#ifndef ATLAS_R10_MASTER_IDLE_H
#define ATLAS_R10_MASTER_IDLE_H
#ifdef __UBOOT__
#include <linux/types.h>
#ifndef UINT32_C
#define UINT32_C(n) n##U
#endif
#else
#include <stdint.h>
#endif
/* Cyclone V actual peripheral reset fields: EMAC0/1, USB0/1, NAND,
 * SDMMC, PL330 DMA. ETR/DAP/MPU and fabric are separate proofs. */
#define ATLAS_R10_PER_MASTER_MASK UINT32_C(0x1040001f)
struct atlas_r10_mmc_sample {uint32_t ctrl,status,idsts,cmd,bmod;};
struct atlas_r10_reset_sample {uint32_t per,per2,bridge,ports;};
enum atlas_r10_mmc_state {ATLAS_MMC_UNQUALIFIED,ATLAS_MMC_IDLE_INTERNAL_ENABLED,ATLAS_MMC_IDLE_INTERNAL_DISABLED};
/* Read-only classifications of independently collected stable registers.
 * Not permission to issue reset, read/modify media, or open bridges. */
enum atlas_r10_mmc_state atlas_r10_mmc_idle(const struct atlas_r10_mmc_sample *,const struct atlas_r10_mmc_sample *);
int atlas_r10_peripheral_reset_observed(const struct atlas_r10_reset_sample *,const struct atlas_r10_reset_sample *);
#endif
