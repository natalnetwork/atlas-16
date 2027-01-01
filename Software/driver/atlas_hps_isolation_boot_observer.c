// SPDX-License-Identifier: GPL-2.0-only
/* Opt-in diagnostic only. Never register a provider, configure FPGA, alter
 * bridge state, touch a fabric window, or infer authority from readback. */
#include <linux/completion.h>
#include <linux/errno.h>
#include <linux/init.h>
#include <linux/kthread.h>
#include <linux/of.h>
#include <linux/printk.h>
#include <linux/of_platform.h>
#include <linux/firmware.h>
#include "atlas_hps_socfpga_image.h"
#include "atlas_hps_manager_readback.h"
#include "atlas_hps_bridge_owner.h"

static const char *const compat[4] = {
 "altr,socfpga-lwhps2fpga-bridge", "altr,socfpga-hps2fpga-bridge",
 "altr,socfpga-fpga2hps-bridge", "altr,socfpga-fpga2sdram-bridge"
};
static DECLARE_COMPLETION(observer_done);

/* Refuse ambiguity, disabled nodes, or a device-tree release directive. */
static struct device_node *unique_node(const char *name)
{
 struct device_node *n, *next;
 n = of_find_compatible_node(NULL, NULL, name);
 if (!n) return NULL;
 next = of_find_compatible_node(of_node_get(n), NULL, name);
 if (next || !of_device_is_available(n) || of_find_property(n,"bridge-enable",NULL)) {
  of_node_put(next);of_node_put(n);return NULL;
 }
 return n;
}
#ifdef CONFIG_ATLAS16_ISOLATED_FIRST_CONFIG
/* Separate one-shot diagnostic only: never release a bridge or admit an
 * IO provider. The firmware is embedded at build time and hash verified
 * by the existing exclusive manager load policy. Physically cold boot
 * and external configuration path isolation are separate test prerequisites.
 */
struct atlas_first_config_context {
 struct atlas_bridge_owner *owner;
 struct atlas_socfpga_image *lease;
 unsigned checks;
};
static int first_config_safe(void *context)
{
 struct atlas_first_config_context *c=context;struct atlas_bridge_readback rows[4];
 struct atlas_manager_readback a,b;
 if(!c||!atlas_socfpga_worker(c->lease)||c->checks>=2)return 0;
 if(atlas_bridge_owner_snapshot(c->owner,rows)||atlas_r8_bridge_scope(rows,4,0x1ffu)!=AB_R8_ISOLATED_BITS)return 0;
 if(atlas_target_socfpga_manager_readback(c->lease->manager,&a)||atlas_target_socfpga_manager_readback(c->lease->manager,&b))return 0;
 if(atlas_bridge_owner_snapshot(c->owner,rows)||atlas_r8_bridge_scope(rows,4,0x1ffu)!=AB_R8_ISOLATED_BITS)return 0;
 if(!c->checks?!atlas_manager_first_config_cold(&a,&b):!atlas_manager_first_config_operating(&a,&b))return 0;
 pr_info("Atlas16 isolated first-config guard=%u stat=%08x ctl=%08x mon=%08x; all bridges isolated\n",c->checks,a.stat,a.control,a.monitor);
 c->checks++;return 1;
}
static int first_config(struct atlas_bridge_owner *owner,struct atlas_socfpga_image *lease,struct device *dev)
{
 const struct firmware *fw;struct atlas_first_config_context c={owner,lease,0};
 struct atlas_lifetime_evidence witness={};int rc;
 rc=request_firmware_direct(&fw,"atlas16-r8-seed3.rbf",dev);
 if(rc)return rc;
 if(fw->size!=3412816)rc=-EINVAL;
 else rc=atlas_socfpga_program(lease,fw->data,fw->size,first_config_safe,&c);
 release_firmware(fw);
 if(!rc&&(c.checks!=2||atlas_socfpga_witness(lease,&witness,1)))rc=-EIO;
 if(rc){
  struct atlas_manager_readback last;struct atlas_bridge_readback rows[4];
  int ms=atlas_target_socfpga_manager_readback(lease->manager,&last);
  int bs=atlas_bridge_owner_snapshot(owner,rows);
  unsigned isolated=!bs&&atlas_r8_bridge_scope(rows,4,0x1ffu)==AB_R8_ISOLATED_BITS;
  if(!ms)pr_info("Atlas16 isolated first-config failure readback stat=%08x ctl=%08x mon=%08x bridges_isolated=%u\n",last.stat,last.control,last.monitor,isolated);
  else pr_info("Atlas16 isolated first-config failure readback unavailable=%d bridges_isolated=%u\n",ms,isolated);
  atlas_socfpga_fence(lease);
 }
 pr_info("Atlas16 isolated first-config result=%d checks=%u image_witness=%u; no provider admission\n",rc,c.checks,!!(witness.flags&ALW_IMAGE));
 return rc;
}
#endif
#ifdef CONFIG_ATLAS16_ISOLATION_MANAGER_OBSERVER
/* Use exact frozen R8 pin; normal diagnostic is passive. */
static int observe_manager(struct atlas_bridge_owner *owner)
{
 static const __u8 pin[32]={0xc5,0x50,0x8c,0x0d,0x4e,0x68,0x2f,0x50,0x92,0x5d,0x60,0xdc,0xe5,0x97,0x0b,0x16,0x08,0x9c,0x92,0xf1,0xfb,0x50,0x83,0x91,0x51,0x96,0xeb,0x6d,0x37,0x8c,0xd3,0x30};
 struct atlas_socfpga_image lease={};struct atlas_manager_readback a,b;
 struct atlas_bridge_readback rows[4];struct device_node *n;
 struct platform_device *p;int rc=-ENODEV;enum atlas_manager_scope scope=ATLAS_MGR_UNKNOWN;
 n=unique_node("altr,socfpga-fpga-mgr");if(!n)return -ENODEV;
 p=of_find_device_by_node(n);if(!p)goto out_node;
 rc=atlas_socfpga_acquire(&lease,&p->dev,n,pin,3412816);
 if(rc)goto out_dev;
 rc=-EIO;
 if(atlas_bridge_owner_snapshot(owner,rows)||atlas_r8_bridge_scope(rows,4,0x1ffu)!=AB_R8_ISOLATED_BITS)goto out_lease;
 if(atlas_target_socfpga_manager_readback(lease.manager,&a))goto out_lease;
 if(atlas_bridge_owner_snapshot(owner,rows)||atlas_r8_bridge_scope(rows,4,0x1ffu)!=AB_R8_ISOLATED_BITS)goto out_lease;
 if(atlas_target_socfpga_manager_readback(lease.manager,&b))goto out_lease;
 scope=atlas_manager_classify(&a,&b);
 pr_info("Atlas16 isolated manager sample1 stat=%08x ctl=%08x mon=%08x; sample2 stat=%08x ctl=%08x mon=%08x; scope=%u; no FPGA load\n",a.stat,a.control,a.monitor,b.stat,b.control,b.monitor,(unsigned)scope);
 if(scope!=ATLAS_MGR_UNKNOWN)rc=0;
#ifdef CONFIG_ATLAS16_ISOLATED_FIRST_CONFIG
 if(!rc&&scope==ATLAS_MGR_POWERUP_BITS&&atlas_manager_first_config_cold(&a,&b))rc=first_config(owner,&lease,&p->dev);
 else rc=-EIO;
#endif
out_lease:
 atlas_socfpga_release(&lease);
out_dev:
 put_device(&p->dev);
out_node:
 of_node_put(n);return rc;
}
#endif

static int observe_worker(void *unused)
{
 struct atlas_bridge_owner owner = {};
 struct atlas_bridge_readback rows[4];
 struct device_node *nodes[4] = {};
 enum atlas_r8_bridge_scope scope = AB_R8_INVALID;
 int i, rc = -ENODEV;
 (void)unused;
 for (i=0;i<4;i++) {
  nodes[i]=unique_node(compat[i]);
  if (!nodes[i]) goto done;
 }
 rc=atlas_bridge_owner_acquire(&owner,nodes,0x1ffu);
 if (rc) goto done;
 rc=atlas_bridge_owner_snapshot(&owner,rows);
 if (!rc) {
  for (i=0;i<4;i++) {
   const struct atlas_bridge_readback *r=&rows[i];
   pr_info("Atlas16 isolated kernel bridge role=%u flags=%08x reset=%u remap_mask=%08x remap_shadow=%08x handoff_probe=%08x handoff_now=%08x ports=%08x\n",
    r->role,r->flags,r->reset_status,r->remap_mask,r->remap_shadow,
    r->handoff_at_probe,r->handoff_now,r->enabled_ports);
  }
  scope=atlas_r8_bridge_scope(rows,4,0x1ffu);
  if (scope!=AB_R8_ISOLATED_BITS) rc=-EIO;
 }
#ifdef CONFIG_ATLAS16_ISOLATION_MANAGER_OBSERVER
 if(!rc)rc=observe_manager(&owner);
 pr_info("Atlas16 isolated manager observation result=%d; no provider admission\n",rc);
#endif
 /* No R8 transition session was initialized. Release references only. */
 if (atlas_bridge_owner_release(&owner)) rc=-EIO;
done:
 for (i=0;i<4;i++) of_node_put(nodes[i]);
 pr_info("Atlas16 isolated kernel observation result=%d scope=%u; no provider admission\n",rc,(unsigned)scope);
 complete(&observer_done);
 return 0;
}
static int __init atlas_isolation_boot_observer(void)
{
 struct task_struct *t=kthread_run(observe_worker,NULL,"atlas16-iso-watch");
 if (IS_ERR(t)) {
  pr_err("Atlas16 isolated kernel observer start failed=%ld; no provider admission\n",PTR_ERR(t));
  return 0;
 }
 /* The worker owns its references and completes exactly once. No retry,
  * reset or forced withdrawal is attempted if a driver blocks. */
 if (!wait_for_completion_timeout(&observer_done,msecs_to_jiffies(IS_ENABLED(CONFIG_ATLAS16_ISOLATED_FIRST_CONFIG)?10000:3000)))
  pr_err("Atlas16 isolated kernel observer timed out; no provider admission\n");
 return 0;
}
late_initcall(atlas_isolation_boot_observer);
