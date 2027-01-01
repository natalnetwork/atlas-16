// SPDX-License-Identifier: GPL-2.0-only
#include <linux/delay.h>
#include <linux/errno.h>
#include <linux/kconfig.h>
#include "atlas_hps_gp_observer_kernel.h"
#include "atlas_hps_manager_readback.h"
#if IS_BUILTIN(CONFIG_ATLAS16_ISOLATED_GP_OBSERVER) && !defined(MODULE)
/* Target-specific hard FPGA manager helper; not arbitrary MMIO. */
extern int atlas_target_gp_read_gpi(struct fpga_manager *,__u32 *);
extern int atlas_target_gp_read_gpo(struct fpga_manager *,__u32 *);
extern int atlas_target_gp_write_gpo(struct fpga_manager *,__u32);
struct gp_context { struct atlas_bridge_owner *owner;struct atlas_socfpga_image *lease; };
static int gp_safe(void *p)
{
 struct gp_context *c=p;struct atlas_bridge_readback rows[4];struct atlas_manager_readback a,b;
 struct atlas_lifetime_evidence witness={};
 if(!c||!atlas_socfpga_worker(c->lease)||c->owner->worker!=current||c->owner->r8_session.initialized)return 0;
 if(atlas_socfpga_witness(c->lease,&witness,1)||!(witness.flags&ALW_IMAGE))return 0;
 if(atlas_bridge_owner_snapshot(c->owner,rows)||atlas_r8_bridge_scope(rows,4,0x1ffu)!=AB_R8_ISOLATED_BITS)return 0;
 if(atlas_target_socfpga_manager_readback(c->lease->manager,&a)||atlas_target_socfpga_manager_readback(c->lease->manager,&b)||!atlas_manager_first_config_operating(&a,&b))return 0;
 return 1;
}
static int rd_gpo(void *p,__u32 *v){struct gp_context *c=p;return atlas_target_gp_read_gpo(c->lease->manager,v);}
static int rd_gpi(void *p,__u32 *v){struct gp_context *c=p;return atlas_target_gp_read_gpi(c->lease->manager,v);}
static int wr_gpo(void *p,__u32 v){struct gp_context *c=p;return atlas_target_gp_write_gpo(c->lease->manager,v);}
static int pause_gp(void *p){(void)p;usleep_range(1000,2000);return 0;}
int atlas_gp_kernel_observe(struct atlas_bridge_owner *owner,struct atlas_socfpga_image *lease,struct atlas_gp_result *r)
{
 struct gp_context c={owner,lease};struct atlas_gp_ops o={&c,gp_safe,rd_gpo,rd_gpi,wr_gpo,pause_gp};
 if(!owner||!lease||!r)return -EINVAL;
 if(atlas_gp_observe(&o,r)) {atlas_socfpga_fence(lease);return -EIO;}
 return 0;
}
#else
int atlas_gp_kernel_observe(struct atlas_bridge_owner *o,struct atlas_socfpga_image *l,struct atlas_gp_result *r)
{(void)o;(void)l;if(r){r->samples=0;r->flags[0]=r->flags[1]=r->flags[2]=0;}return -EOPNOTSUPP;}
#endif
