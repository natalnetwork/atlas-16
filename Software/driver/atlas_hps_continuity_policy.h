#ifndef ATLAS_HPS_CONTINUITY_POLICY_H
#define ATLAS_HPS_CONTINUITY_POLICY_H
#include "atlas_hps_transport_core.h"
/* Private opt-in AFSM v4 handshake. No new UAPI or device mapping.
 * The already-qualified kernel configuration owner supplies an exclusive
 * backend and its actual boot anchor receipt (not userspace data).
 * All calls serialized under its existing lifecycle/credential policy.
 * Zero initialize once per newly qualified configuration; never reuse after
 * revoke or use this object as proof of physical bus accessibility. */
struct atlas_continuity_policy {
 struct atlas_kio_backend backend;
 struct atlas_kio_receipt receipt;
 __u32 status,rank,arm_issued,nonfresh,phase,profile;
};
int atlas_continuity_bind(struct atlas_continuity_policy *,const struct atlas_kio_backend *,const struct atlas_kio_receipt *);
int atlas_continuity_bind_profile(struct atlas_continuity_policy *,const struct atlas_kio_backend *,const struct atlas_kio_receipt *,__u32 profile);
int atlas_continuity_probe(struct atlas_continuity_policy *);
/* This is invoked only by the protected transport during authenticated
 * START_MANAGER. The caller still issues the typed AFSM command and
 * checks its completion. This helper never exposes a raw arm write. */
int atlas_continuity_arm_for_manager(struct atlas_continuity_policy *,__u32 command);
#endif
