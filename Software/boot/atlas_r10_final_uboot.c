/* GPL-2.0-only — R10 source-only final boot gate. No FPGA aperture.
 * The only reset effect is SDMMC after exact final MMC quiescence. */
#include <common.h>
#include <asm/io.h>
#include <asm/arch/reset_manager.h>
#include <asm/arch/sdram.h>
#include "atlas_r10_final_reset.h"
extern int atlas_r10_mmc_uboot_quiesce(int,int);
static struct atlas_r10_final_reset_session attempt;
static int owner;
static int reset_observe(void *context,struct atlas_r10_reset_sample *s)
{
    const struct socfpga_reset_manager *r=(const void *)SOCFPGA_RSTMGR_ADDRESS;
    const struct socfpga_sdr_ctrl *dram=(const void *)SDR_CTRLGRP_ADDRESS;
    if(context!=&owner||!s)return -1;
    s->per=readl(&r->per_mod_reset);s->per2=readl(&r->per2_mod_reset);
    s->bridge=readl(&r->brg_mod_reset);s->ports=readl(&dram->fpgaport_rst);
    printf("Atlas16 R10 final reset per=%08x per2=%08x bridge=%08x ports=%08x\n",
           s->per,s->per2,s->bridge,s->ports);
    return 0;
}
static int mmc_quiesce(void *context)
{
    if(context!=&owner)return -1;
    /* Called only by the scoped one-shot gate after the supplied trusted
     * pinned verification and no-future-read preconditions pass. */
    return atlas_r10_mmc_uboot_quiesce(1,1);
}
static int reset_effect(void *context,uint32_t before,uint32_t after)
{
    const struct socfpga_reset_manager *r=(const void *)SOCFPGA_RSTMGR_ADDRESS;
    const struct socfpga_sdr_ctrl *dram=(const void *)SDR_CTRLGRP_ADDRESS;
    const uint32_t sd=UINT32_C(1)<<22;
    if(context!=&owner||(before&sd)||after!=(before|sd)||
       (before&(ATLAS_R10_PER_MASTER_MASK&~sd))!=(ATLAS_R10_PER_MASTER_MASK&~sd)||
       (before&UINT32_C(0x20010140))||
       readl(&r->per_mod_reset)!=before||(readl(&r->per2_mod_reset)&0xffu)!=0xffu||
       readl(&r->brg_mod_reset)!=7u||readl(&dram->fpgaport_rst)!=0u)return -1;
    writel(after,&r->per_mod_reset);
    printf("Atlas16 R10 final SDMMC reset %08x -> %08x\n",before,after);
    return 0;
}
int atlas_r10_uboot_prepare_launch(int verified_pinned_files,int no_further_mmc_commands)
{
    const struct atlas_r10_final_reset_ops ops={&owner,reset_observe,mmc_quiesce,reset_effect};
    int rc=atlas_r10_final_reset(&attempt,&ops,verified_pinned_files,no_further_mmc_commands);
    printf("Atlas16 R10 final boot isolation result=%d; no FPGA bridge release\n",rc);
    return rc;
}
