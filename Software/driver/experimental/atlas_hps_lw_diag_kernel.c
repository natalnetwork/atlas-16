// SPDX-License-Identifier: GPL-2.0-only
/* Separate R10 source-only adapter. No platform driver, firmware load,
 * ioremap, AXI aperture, guest or provider registration. */
#include <linux/delay.h>
#include <linux/errno.h>
#include <linux/kconfig.h>
#include <linux/of.h>
#include <linux/string.h>
#include "atlas_hps_lw_diag_kernel.h"
#include "atlas_hps_manager_readback.h"
#if IS_BUILTIN(CONFIG_ATLAS16_R10_LW_CONTROL_DIAG) && !defined(MODULE)
extern int atlas_target_gp_read_gpi(struct fpga_manager *,__u32 *);
extern int atlas_target_gp_read_gpo(struct fpga_manager *,__u32 *);
extern int atlas_target_gp_write_gpo(struct fpga_manager *,__u32);
static const __u8 r9_pin[32]={0x49,0xda,0x72,0xcf,0xc8,0x9c,0x4f,0x68,0x1d,0x78,0xa7,0x38,0x9b,0x9d,0x3d,0x0b,0x7b,0xf6,0xc4,0x5c,0x56,0xdc,0x02,0x5d,0xac,0xca,0x52,0x70,0xcd,0xf7,0x94,0x2d};
struct ctx {struct atlas_bridge_owner *owner;struct atlas_socfpga_image *lease;const struct atlas_lw_diag_authority *authority;};
/* Runtime confirmation of the restrictive diagnostic DTS overlay;
 * does not itself prove external masters are idle or have no mappings. */
static bool restricted_boot(void){
    static const char *const disabled[]={
        "/i2c_gpio","/leds","/soc/amba","/soc/dwmmc0@ff704000",
        "/soc/eccmgr","/soc/ethernet@ff702000","/soc/gpio@ff708000",
        "/soc/gpio@ff709000","/soc/gpio@ff70a000","/soc/i2c@ffc04000",
        "/soc/i2c@ffc06000","/soc/sdramedac","/soc/serial1@ffc03000",
        "/soc/usb@ffb40000","/soc/usbphy","/soc/base_fpga_region",
        "/atlas16-kio@ff240000","/atlas16-ddr-owner",
        "/soc/can@ffc00000","/soc/can@ffc01000","/soc/ethernet@ff700000",
        "/soc/i2c@ffc05000","/soc/i2c@ffc07000","/soc/nand@ff900000",
        "/soc/spi@ff705000","/soc/spi@fff00000","/soc/spi@fff01000",
        "/soc/usb@ffb00000","/soc/watchdog@ffd03000","/MiSTer_fb"
    };
    struct device_node *n;const char *marker;unsigned i;bool ok;
    if(IS_ENABLED(CONFIG_DEVMEM)||IS_ENABLED(CONFIG_DEVKMEM)||
       IS_ENABLED(CONFIG_UIO)||IS_ENABLED(CONFIG_MODULES)||
       IS_ENABLED(CONFIG_OF_OVERLAY)||IS_ENABLED(CONFIG_FPGA_REGION)||
       IS_ENABLED(CONFIG_KEXEC)||IS_ENABLED(CONFIG_DEBUG_FS)||IS_ENABLED(CONFIG_BPF_SYSCALL))return false;
    n=of_find_node_by_path("/chosen");
    if(!n)return false;
    ok=!of_property_read_string(n,"atlas16,lw-control-diagnostic",&marker)&&
       !strcmp(marker,"r10-lw-control-only-v1");
    of_node_put(n);if(!ok)return false;
    for(i=0;i<ARRAY_SIZE(disabled);i++){
        n=of_find_node_by_path(disabled[i]);if(!n)return false;
        ok=!of_device_is_available(n);of_node_put(n);if(!ok)return false;
    }
    return true;
}

static int owned(struct ctx *c){
    return c&&atlas_socfpga_worker(c->lease)&&c->owner&&c->owner->worker==current&&
           c->owner->lw_diag_hold&&c->lease->lw_diag_hold&&!c->owner->r8_session.initialized&&
           c->owner->handoff_pin==0x1ffu&&c->lease->configured&&
           c->lease->policy.size==3406608&&!memcmp(c->lease->policy.pin,r9_pin,32);
}
static int observe(void *p,enum atlas_r8_bridge_scope *scope,__u32 *facts){
    struct ctx *c=p;struct atlas_bridge_readback rows[4];struct atlas_manager_readback a,b;
    struct atlas_lifetime_evidence w={};__u32 independent=0;
    *scope=AB_R8_INVALID;*facts=0;
    if(!owned(c)||!restricted_boot()||c->authority->facts(c->authority->context,&independent)||independent!=ATLAS_LW_DIAG_EXTERNAL||
       atlas_socfpga_witness(c->lease,&w,1)||!(w.flags&ALW_IMAGE)||memcmp(w.bitstream,r9_pin,32)||
       atlas_bridge_owner_snapshot(c->owner,rows)||
       atlas_target_socfpga_manager_readback(c->lease->manager,&a)||
       atlas_target_socfpga_manager_readback(c->lease->manager,&b)||!atlas_manager_first_config_operating(&a,&b))return -EIO;
    *scope=atlas_r8_bridge_scope(rows,4,0x1ffu);
    if(*scope!=AB_R8_ISOLATED_BITS&&*scope!=AB_R8_LW_ONLY_BITS)return -EIO;
    *facts=independent|ATLAS_LW_DIAG_OWNER|ATLAS_LW_DIAG_IMAGE;return 0;
}
static int safe(void *p){return owned(p);}
static int rd_in(void *p,__u32 *v){struct ctx *c=p;return atlas_target_gp_read_gpi(c->lease->manager,v);}
static int rd_out(void *p,__u32 *v){struct ctx *c=p;return atlas_target_gp_read_gpo(c->lease->manager,v);}
static int wr_out(void *p,__u32 v){struct ctx *c=p;return atlas_target_gp_write_gpo(c->lease->manager,v);}
static int pause_gp(void *p){(void)p;usleep_range(1000,2000);return 0;}
static int effect(void *p,enum atlas_lw_diag_action a){
    struct ctx *c=p;enum atlas_r8_bridge_scope scope;__u32 facts;
    if(observe(c,&scope,&facts)||facts!=ATLAS_LW_DIAG_REQUIRED)return -EIO;
    if(a==ATLAS_LW_DIAG_OPEN&&scope==AB_R8_ISOLATED_BITS)return fpga_bridge_enable(c->owner->bridge[0]);
    if(a==ATLAS_LW_DIAG_CLOSE&&scope==AB_R8_LW_ONLY_BITS)return fpga_bridge_disable(c->owner->bridge[0]);
    return -EPERM;
}
static void fence(void *p){
    struct ctx *c=p;
    atlas_socfpga_fence(c->lease);
    c->authority->fence(c->authority->context);
    /* Hold flags remain set on both objects. Never reset a potentially
     * uncertain bridge or drop an exclusive manager/bridge reference. */
}
int atlas_lw_diag_kernel_once(struct atlas_bridge_owner *owner,struct atlas_socfpga_image *lease,
                              const struct atlas_lw_diag_authority *a,struct atlas_lw_diag *d){
    struct ctx c={owner,lease,a};
    struct atlas_lw_diag_ops o={&c,observe,effect,fence,{&c,safe,rd_out,rd_in,wr_out,pause_gp}};
    int rc;
    if(!owner||!lease||!d||d->used||!a||!a->context||!a->facts||!a->fence||
       !atlas_socfpga_worker(lease)||owner->worker!=current||owner->lw_diag_hold||lease->lw_diag_hold||
       owner->r8_session.initialized||!lease->configured)return -EPERM;
    owner->lw_diag_hold=true;lease->lw_diag_hold=true;
    rc=atlas_lw_diag_once(d,&o);
    /* Never retain a pointer to this stack callback context. The one-shot
     * state cannot be reused. Asymmetric loss preserves both holds. */
    memset(&d->ops,0,sizeof d->ops);memset(&d->epoch.ops,0,sizeof d->epoch.ops);
    if(rc||!d->completed||d->scope!=AB_R8_ISOLATED_BITS)return -EIO;
    owner->lw_diag_hold=false;lease->lw_diag_hold=false;
    return 0;
}
#else
int atlas_lw_diag_kernel_once(struct atlas_bridge_owner *o,struct atlas_socfpga_image *l,
                              const struct atlas_lw_diag_authority *a,struct atlas_lw_diag *d)
{(void)o;(void)l;(void)a;(void)d;return -EOPNOTSUPP;}
#endif
