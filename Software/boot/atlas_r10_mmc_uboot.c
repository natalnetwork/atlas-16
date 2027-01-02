/* GPL-2.0-only: source-only pinned U-Boot adapter for the last MMC
 * transfer. Does not submit storage commands, reset or open bridges.
 * Not linked in a boot image; physical operation requires qualification. */
#include <common.h>
#include <asm/io.h>
#include <asm/arch/base_addr_ac5.h>
#include <dwmmc.h>
#include "atlas_r10_mmc_quiesce.h"
static struct atlas_r10_mmc_quiesce_session attempt;
static int owner;
static int observe(void *context,struct atlas_r10_mmc_sample *s)
{
    const unsigned long base=SOCFPGA_SDMMC_ADDRESS;
    if(context!=&owner||!s)return -1;
    s->ctrl=readl(base+DWMCI_CTRL);
    s->status=readl(base+DWMCI_STATUS);
    s->idsts=readl(base+DWMCI_IDSTS);
    s->cmd=readl(base+DWMCI_CMD);
    s->bmod=readl(base+DWMCI_BMOD);
    printf("Atlas16 R10 final MMC ctrl=%08x status=%08x idsts=%08x cmd=%08x bmod=%08x\n",
           s->ctrl,s->status,s->idsts,s->cmd,s->bmod);
    return 0;
}
static int clear_enable(void *context,unsigned reg,uint32_t old,uint32_t value)
{
    unsigned long address;
    uint32_t mask;
    if(context!=&owner)return -1;
    switch(reg){
    case ATLAS_R10_MMC_BMOD:address=SOCFPGA_SDMMC_ADDRESS+DWMCI_BMOD;mask=DWMCI_BMOD_IDMAC_EN;break;
    case ATLAS_R10_MMC_CTRL:address=SOCFPGA_SDMMC_ADDRESS+DWMCI_CTRL;mask=DWMCI_IDMAC_EN;break;
    default:return -1;
    }
    /* Ordered device accesses via U-Boot readl/writel. No read-modify
     * from an unobserved field, no descriptor demand or reset bit. */
    if(!(old&mask)||value!=(old&~mask)||readl(address)!=old)return -1;
    writel(value,address);
    printf("Atlas16 R10 final MMC disable reg=%u old=%08x new=%08x\n",reg,old,value);
    return 0;
}
int atlas_r10_mmc_uboot_quiesce(int verified_pinned_files,int no_further_mmc_commands)
{
    const struct atlas_r10_mmc_quiesce_ops ops={&owner,observe,clear_enable};
    return atlas_r10_mmc_quiesce(&attempt,&ops,verified_pinned_files,no_further_mmc_commands);
}
