#ifndef ATLAS_HPS_BRIDGE_OWNER_H
#define ATLAS_HPS_BRIDGE_OWNER_H
#ifdef __KERNEL__
#include <linux/fpga/fpga-bridge.h>
#include <linux/of.h>
#include <linux/sched.h>
#include "atlas_hps_bridge_readback.h"
struct atlas_bridge_owner {
    struct fpga_bridge *bridge[4];
    struct task_struct *worker;
    __u32 handoff_pin;
};
/* Only acquisition/release of Linux driver references and read-only
 * register observation. No automatic effect or physical authorization.
 * Claim/release on the same dedicated kernel worker. Snapshot must be
 * serialized by provider's lifecycle lock with release; don't use after
 * release. Expected handoff pin must come from the reviewed early boot
 * and fitted design, not these observed data. */
int atlas_bridge_owner_acquire(struct atlas_bridge_owner *,struct device_node *const[4],__u32);
int atlas_bridge_owner_snapshot(struct atlas_bridge_owner *,struct atlas_bridge_readback[4]);
int atlas_bridge_owner_release(struct atlas_bridge_owner *);
#endif
#endif
