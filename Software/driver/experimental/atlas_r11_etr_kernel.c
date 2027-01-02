// SPDX-License-Identifier: GPL-2.0-only
/* Read-only ETR status, no trace data, register programming or bridge. */
#include <linux/errno.h>
#include <linux/io.h>
#include <linux/ioport.h>
#include <linux/of.h>
#include <linux/of_address.h>
#include <linux/printk.h>
#include "atlas_r11_etr_idle.h"
#include "atlas_hps_bridge_owner.h"
#include "atlas_hps_bridge_readback.h"

#define ETR_BASE 0xff006000UL
#define ETR_SIZE 0x1000UL
extern void __iomem *clk_mgr_base_addr;
extern int atlas_r11_debug_reset_readback(__u32 out[2]);
static int precheck(struct atlas_bridge_owner *owner,struct atlas_r11_etr_sample *s)
{
    struct atlas_bridge_readback rows[4];
    struct device_node *n,*next;
    struct resource r;
    __u32 reset[2];
    int ok;
    if(!owner||owner->worker!=current||!s||!clk_mgr_base_addr||
       atlas_bridge_owner_snapshot(owner,rows) ||
       atlas_r8_bridge_scope(rows,4,0x1ffu)!=AB_R8_ISOLATED_BITS)
        return -EPERM;
    n=of_find_compatible_node(NULL,NULL,"altr,clk-mgr");
    if(!n)return -ENODEV;
    next=of_find_compatible_node(of_node_get(n),NULL,"altr,clk-mgr");
    ok=!next&&of_device_is_available(n)&&!of_address_to_resource(n,0,&r)&&
       r.start==0xffd04000UL&&resource_size(&r)==0x1000;
    of_node_put(next);of_node_put(n);
    if(!ok||atlas_r11_debug_reset_readback(reset))return -ENODEV;
    s->mpu_reset=reset[0];s->misc_reset=reset[1];
    s->clock_enable=readl(clk_mgr_base_addr+0x60);
    return s->mpu_reset==2u&&!(s->misc_reset&0xe000u)&&
           (s->clock_enable&0x30u)==0x30u?0:-EIO;
}
static int sample(struct atlas_bridge_owner *owner,void __iomem *base,struct atlas_r11_etr_sample *s)
{
    struct atlas_r11_etr_sample final={};
    unsigned i;
    int rc=precheck(owner,s);
    if(rc)return rc;
    for(i=0;i<4;i++)s->component[i]=readl(base+0xff0+4*i);
    s->devid=readl(base+0xfc8);
    if(s->component[0]!=0x0du||s->component[1]!=0x90u||
       s->component[2]!=5u||s->component[3]!=0xb1u||
       (s->devid&0xc0u)!=0x40u)return -ENODEV;
    s->integration=readl(base+0xf00);
    if(s->integration)return -EIO;
    s->control=readl(base+0x020);
    s->status=readl(base+0x00c);
    rc=precheck(owner,&final);
    if(rc||final.clock_enable!=s->clock_enable||final.mpu_reset!=s->mpu_reset||
       final.misc_reset!=s->misc_reset)return -EIO;
    return 0;
}
int atlas_r11_etr_observe(struct atlas_bridge_owner *owner,const char *phase)
{
    struct atlas_r11_etr_sample a={},b={};
    void __iomem *base;
    int rc=precheck(owner,&a);
    if(rc){pr_info("Atlas16 R11 ETR %s precheck refused rc=%d; no ETR read\n",phase,rc);return rc;}
    if(!request_mem_region(ETR_BASE,ETR_SIZE,"atlas16-r11-etr-observer"))return -EBUSY;
    base=ioremap(ETR_BASE,ETR_SIZE);
    if(!base){rc=-ENOMEM;goto out;}
    rc=sample(owner,base,&a);
    if(!rc)rc=sample(owner,base,&b);
    iounmap(base);
    if(!rc&&!atlas_r11_etr_idle(&a,&b))rc=-EIO;
    pr_info("Atlas16 R11 ETR %s rc=%d clk=%08x/%08x mpu=%08x/%08x misc=%08x/%08x cid=%08x/%08x/%08x/%08x:%08x/%08x/%08x/%08x id=%08x/%08x xid=%08x/%08x cap=%08x/%08x sts=%08x/%08x; no bridge release\n",
            phase,rc,a.clock_enable,b.clock_enable,a.mpu_reset,b.mpu_reset,
            a.misc_reset,b.misc_reset,a.component[0],a.component[1],a.component[2],a.component[3],
            b.component[0],b.component[1],b.component[2],b.component[3],a.devid,b.devid,a.integration,b.integration,
            a.control,b.control,a.status,b.status);
out:
    release_mem_region(ETR_BASE,ETR_SIZE);
    return rc;
}
