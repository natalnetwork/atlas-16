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
#ifdef CONFIG_ATLAS16_ISOLATION_MANAGER_OBSERVER
/* Use exact frozen R8 pin, but acquire and observe only; no image load. */
static int observe_manager(struct atlas_bridge_owner *owner)
{
 static const __u8 pin[32]={0xdc,0x9f,0x3a,0xfe,0x2d,0xfc,0xb1,0xfe,0x83,0x03,0x11,0x69,0x97,0x34,0xa0,0x70,0x9f,0x2b,0x77,0x1b,0x80,0x7b,0x60,0x48,0x30,0xda,0xbd,0xbc,0x23,0x47,0x54,0x0f};
 struct atlas_socfpga_image lease={};struct atlas_manager_readback a,b;
 struct atlas_bridge_readback rows[4];struct device_node *n;
 struct platform_device *p;int rc=-ENODEV;enum atlas_manager_scope scope=ATLAS_MGR_UNKNOWN;
 n=unique_node("altr,socfpga-fpga-mgr");if(!n)return -ENODEV;
 p=of_find_device_by_node(n);if(!p)goto out_node;
 rc=atlas_socfpga_acquire(&lease,&p->dev,n,pin,7007204);
 if(rc)goto out_dev;
 rc=-EIO;
 if(atlas_bridge_owner_snapshot(owner,rows)||atlas_r8_bridge_scope(rows,4,0x1ffu)!=AB_R8_ISOLATED_BITS)goto out_lease;
 if(atlas_target_socfpga_manager_readback(lease.manager,&a))goto out_lease;
 if(atlas_bridge_owner_snapshot(owner,rows)||atlas_r8_bridge_scope(rows,4,0x1ffu)!=AB_R8_ISOLATED_BITS)goto out_lease;
 if(atlas_target_socfpga_manager_readback(lease.manager,&b))goto out_lease;
 scope=atlas_manager_classify(&a,&b);
 pr_info("Atlas16 isolated manager sample1 stat=%08x ctl=%08x mon=%08x; sample2 stat=%08x ctl=%08x mon=%08x; scope=%u; no FPGA load\n",a.stat,a.control,a.monitor,b.stat,b.control,b.monitor,(unsigned)scope);
 if(scope!=ATLAS_MGR_UNKNOWN)rc=0;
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
 if (!wait_for_completion_timeout(&observer_done,msecs_to_jiffies(3000)))
  pr_err("Atlas16 isolated kernel observer timed out; no provider admission\n");
 return 0;
}
late_initcall(atlas_isolation_boot_observer);
