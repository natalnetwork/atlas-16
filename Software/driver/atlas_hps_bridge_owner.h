#ifndef ATLAS_HPS_BRIDGE_OWNER_H
#define ATLAS_HPS_BRIDGE_OWNER_H
#ifdef __KERNEL__
#include <linux/fpga/fpga-bridge.h>
#include <linux/of.h>
#include <linux/sched.h>
#include "atlas_hps_bridge_readback.h"
#include "atlas_hps_r8_bridge_transition.h"
/* A trusted, separately qualified board worker supplies these facts.
 * A raw register snapshot or a userspace receipt must never manufacture
 * them. The independent fence must be safe even if normal I/O stalls. */
struct atlas_r8_bridge_authority {
    void *context;
    int (*facts)(void *,__u32 *);
    void (*fence)(void *);
};
struct atlas_bridge_owner {
    struct fpga_bridge *bridge[4];
    struct task_struct *worker;
    __u32 handoff_pin;
    bool lw_diag_hold; /* experimental diagnostic owner must not retire on loss */
    struct atlas_r8_bridge_session r8_session;
    struct atlas_r8_bridge_authority r8_authority;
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
/* Inert until called by an independently qualified same-thread owner. */
int atlas_bridge_owner_begin_r8(struct atlas_bridge_owner *,const struct atlas_r8_bridge_authority *);
int atlas_bridge_owner_step_r8(struct atlas_bridge_owner *,enum atlas_r8_bridge_scope);
#endif
#endif
