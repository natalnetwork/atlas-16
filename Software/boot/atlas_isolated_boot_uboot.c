/* GPL-2.0-only — dedicated diagnostic adapter for the pinned Cyclone V
 * U-Boot. No command shell, no write, no FPGA load or bridge release. */
#include <common.h>
#include <command.h>
#include <fs.h>
#include <u-boot/sha256.h>
#include <asm/arch/reset_manager.h>
#include <asm/arch/system_manager.h>
#include <asm/arch/sdram.h>
#include <asm/io.h>
#include "atlas_isolated_boot_gate.h"
DECLARE_GLOBAL_DATA_PTR;

static int atlas_observe(void *context)
{
    const struct socfpga_reset_manager *reset=(const void *)SOCFPGA_RSTMGR_ADDRESS;
    const struct socfpga_system_manager *sys=(const void *)SOCFPGA_SYSMGR_ADDRESS;
    const struct socfpga_sdr_ctrl *sdr=(const void *)SDR_CTRLGRP_ADDRESS;
    u32 bridges=readl(&reset->brg_mod_reset),ports=readl(&sdr->fpgaport_rst);
    u32 h0=readl(&sys->iswgrp_handoff[0]),h1=readl(&sys->iswgrp_handoff[1]),h3=readl(&sys->iswgrp_handoff[3]);
    (void)context;
    printf("Atlas16 isolation readback: bridges=%08x ports=%08x handoff=%08x/%08x/%08x\n",bridges,ports,h0,h1,h3);
    if(!gd->bd||gd->ram_size!=0x40000000UL||gd->bd->bi_dram[0].start!=0||gd->bd->bi_dram[0].size!=0x40000000UL)return -1;
    return (bridges&7)==7&&(ports&0x3fff)==0&&h0==7&&h1==1&&h3==0x1ff?0:-1;
}
static int atlas_size(void *context,const char *path,unsigned long *size)
{
    loff_t n=0;int ret;
    (void)context;*size=0;
    if(fs_set_blk_dev("mmc","0:1",FS_TYPE_FAT))return -1;
    ret=fs_size(path,&n);
    if(ret||n<=0||n>0xffffffffULL)return -1;
    *size=(unsigned long)n;return 0;
}
static int atlas_read(void *context,const char *path,unsigned long address,unsigned long len,unsigned long *actual)
{
    loff_t n=0;int ret;
    (void)context;*actual=0;
    if(!len||len>7177968UL||fs_set_blk_dev("mmc","0:1",FS_TYPE_FAT))return -1;
    ret=fs_read(path,address,0,len,&n);
    if(ret||n<0||n>(loff_t)len)return -1;
    *actual=(unsigned long)n;return 0;
}
static int atlas_digest(void *context,unsigned long addr,unsigned long len,unsigned char *out)
{
    (void)context;
    sha256_csum_wd((const unsigned char *)addr,(unsigned int)len,out,CHUNKSZ_SHA256);return 0;
}
static int atlas_launch(void *context,unsigned long kernel,unsigned long dtb)
{
    char *const args[]={"bootz","02000000","-","03f00000",NULL};
    cmd_tbl_t cmd={.name="bootz",.maxargs=4,.repeatable=0,.cmd=do_bootz};
    (void)context;
    if(kernel!=0x02000000UL||dtb!=0x03f00000UL)return -1;
    puts("Atlas16: pinned isolated Linux and disabled-provider DTB verified; no FPGA load\n");
    return do_bootz(&cmd,0,4,args);
}
void main_loop(void)
{
    static int local_context;
    const struct atlas_boot_ops ops={&local_context,atlas_observe,atlas_size,atlas_read,atlas_digest,atlas_launch};
    int result;
    puts("Atlas16 R8 pinned isolation diagnostic; no command shell\n");
    result=atlas_isolated_boot(&ops);
    printf("Atlas16 isolated boot stopped (%d)\n",result);
    hang();
}
