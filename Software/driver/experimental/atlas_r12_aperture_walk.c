// SPDX-License-Identifier: GPL-2.0-only
/* Inspect actual ARMv7 short-descriptor page tables, no fabric access. */
#include <linux/errno.h>
#include <linux/mm.h>
#include <linux/preempt.h>
#include <linux/irqflags.h>
#include <linux/sched.h>
#include <linux/cpumask.h>
#include <linux/atlas_r12_map_guard.h>
#include <asm/memory.h>
#include "atlas_r12_shortdesc.h"

static __u32 ttbr0_read(void)
{
    __u32 v;
    asm volatile("mrc p15, 0, %0, c2, c0, 0" : "=r" (v));
    return v;
}
static __u32 ttbcr_read(void)
{
    __u32 v;
    asm volatile("mrc p15, 0, %0, c2, c0, 2" : "=r" (v));
    return v;
}
static const __u32 *ram_table(__u64 base)
{
    const void *v;
    /* R11 protected boot exposed only 0..768 MiB as kernel RAM.
       A coarse table is 1 KiB-aligned and cannot straddle a page. */
    if(base>=0x30000000ULL || (base&1023u) ||
       !pfn_valid((unsigned long)(base>>PAGE_SHIFT)))
        return NULL;
    v=__va((phys_addr_t)base);
    return virt_addr_valid(v)?v:NULL;
}
int atlas_r12_aperture_walk(unsigned *l1_count,unsigned *l2_count)
{
    unsigned i,j,sections=0,pages=0;
    unsigned long flags;
    __u32 ttbr,ttbcr;
    __u64 base,size;
    const __u32 *l1,*l2;
    int rc=-EPERM,kind;
    if(!l1_count||!l2_count)return -EINVAL;
    *l1_count=*l2_count=0;
    if(IS_ENABLED(CONFIG_SMP)||IS_ENABLED(CONFIG_ARM_LPAE)||
       IS_ENABLED(CONFIG_HIGHMEM)||num_online_cpus()!=1||
       current->mm||current->active_mm!=&init_mm||
       !atlas_r12_map_guard_clean())return -EPERM;
    preempt_disable();local_irq_save(flags);
    ttbcr=ttbcr_read();ttbr=ttbr0_read();
    /* For the pinned ARMv7 kernel TTBCR=0 selects the 16 KiB TTBR0
       table, including both user and kernel virtual addresses. */
    if(ttbcr || (ttbr&0xffffc000u)!=(__u32)__pa(init_mm.pgd)||
       !virt_addr_valid(init_mm.pgd))goto out;
    l1=(const __u32 *)init_mm.pgd;
    for(i=0;i<4096;i++){
        kind=atlas_r12_l1_desc(READ_ONCE(l1[i]),&base,&size);
        if(kind==ATLAS_R12_DESC_BAD)goto out;
        if(kind==ATLAS_R12_DESC_FAULT)continue;
        if(kind==ATLAS_R12_DESC_MAP){sections++;continue;}
        l2=ram_table(base);
        if(!l2)goto out;
        for(j=0;j<256;j++){
            kind=atlas_r12_l2_desc(READ_ONCE(l2[j]),&base,&size);
            if(kind==ATLAS_R12_DESC_BAD)goto out;
            if(kind==ATLAS_R12_DESC_MAP)pages++;
        }
    }
    if(ttbr!=ttbr0_read()||ttbcr!=ttbcr_read()||
       !atlas_r12_map_guard_clean())goto out;
    *l1_count=sections;*l2_count=pages;rc=0;
out:
    local_irq_restore(flags);preempt_enable();
    return rc;
}
