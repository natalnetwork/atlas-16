/* SPDX-License-Identifier: GPL-2.0-only
 * Supervised one-boot diagnostic receipt. No command shell, no media
 * operation, no fabric reads/writes. A challenge is not a secret. */
#include <common.h>
#include <watchdog.h>
#include <libfdt.h>
#include <asm/io.h>
#include <asm/arch/reset_manager.h>
#include <asm/arch/sdram.h>
#include "atlas_r12_boot_receipt.h"
#ifndef ATLAS_R12_TEST_TOKEN
#include "atlas_r12_test_token.h"
#endif
#ifndef ATLAS_R12_TEST_TOKEN
#error R12 operator challenge required
#endif
static const char expected[]=ATLAS_R12_TEST_TOKEN;
static struct atlas_r12_token_state attempt;
static int isolated_cpu1(void)
{
    const struct socfpga_reset_manager *r=(const void *)SOCFPGA_RSTMGR_ADDRESS;
    const struct socfpga_sdr_ctrl *dram=(const void *)SDR_CTRLGRP_ADDRESS;
    u32 a=readl(&r->mpu_mod_reset),b=readl(&r->mpu_mod_reset);
    return a==2u&&b==a&&readl(&r->brg_mod_reset)==7u&&
           readl(&dram->fpgaport_rst)==0u&&
           (readl(&r->per_mod_reset)&0x1040001fu)==0x1040001fu&&
           (readl(&r->per2_mod_reset)&0xffu)==0xffu;
}
int atlas_r12_operator_gate(void *fdt,int pinned_verified,int final_mmc_isolated,int final_scope_isolated)
{
    unsigned char r[ATLAS_R12_RECEIPT_LEN];const void *old;
    const char *mark;
    int node,len,i;
    ulong start;
    enum atlas_r12_token_result result;
    if(!fdt||pinned_verified!=1||final_mmc_isolated!=1||final_scope_isolated!=1||
       !isolated_cpu1()||fdt_check_header(fdt))return -1;
    node=fdt_path_offset(fdt,"/chosen");if(node<0)return -1;
    mark=fdt_getprop(fdt,node,"atlas16,lw-control-diagnostic",&len);
    if(!mark||len!=sizeof("r12-lw-control-only-v1")||memcmp(mark,"r12-lw-control-only-v1",len))return -1;
    old=fdt_getprop(fdt,node,"atlas16,r12-boot-receipt",&len);
    if(!old||len!=ATLAS_R12_RECEIPT_LEN)return -1;
    for(i=0;i<len;i++)if(((const unsigned char *)old)[i])return -1;
    if(!atlas_r12_token_begin(&attempt,expected))return -1;
    puts("Atlas16 R12 supervised cold/no-DAP operator challenge; awaiting one token, 60s limit\n");
    start=get_timer(0);
    while(get_timer(start)<60000UL){
        WATCHDOG_RESET();
        if(!tstc()){udelay(1000);continue;}
        result=atlas_r12_token_byte(&attempt,expected,(unsigned char)getc());
        if(result==ATLAS_R12_REJECT)return -1;
        if(result!=ATLAS_R12_ACCEPT)continue;
        if(!isolated_cpu1()||
           !atlas_r12_boot_receipt_make(r,&attempt,expected,ATLAS_R12_BOOT_REQUIRED,2,7))return -1;
        if(fdt_setprop_inplace(fdt,node,"atlas16,r12-boot-receipt",r,sizeof(r)))return -1;
        old=fdt_getprop(fdt,node,"atlas16,r12-boot-receipt",&len);
        if(!old||len!=sizeof(r)||memcmp(old,r,sizeof(r)))return -1;
        puts("Atlas16 R12 operator receipt recorded in RAM; no FPGA load or bridge release\n");
        return 0;
    }
    atlas_r12_token_expire(&attempt);
    puts("Atlas16 R12 operator challenge expired; no bridge release\n");
    return -1;
}
