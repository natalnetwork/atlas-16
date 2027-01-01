#ifndef ATLAS_VFAT_PREFLIGHT_INTERNAL_H
#define ATLAS_VFAT_PREFLIGHT_INTERNAL_H
#include "atlas_vfat_preflight.h"
/* Only built with explicit ATLAS_VFAT_ENABLE_STAGED_CANDIDATE; absent
 * from the read-only CLI and default production builds.
 * Trusted admin candidate, initially detached only. An explicit call to
 * stage consumes the read-only capability and changes only superblock
 * state; per-mount RO/NOSUID/NODEV/NOEXEC must remain set. No attach,
 * descriptor export, data-write API, receipt or media release. */
typedef struct atlas_vfat_staged_rw atlas_vfat_staged_rw;
enum atlas_vfat_stage_code {
    AVST_INVALID, AVST_READY, AVST_ROLLED_BACK, AVST_REFUSED, AVST_UNCERTAIN
};
/* If an owner is consumed, *out owns it even on failure. Refusal before
 * reconfigure and uncertainty after possible reconfigure are separated.
 * No auto-retry, no automatic rollback. Alias use is forbidden. */
int atlas_vfat_staged_rw_open(atlas_vfat_provisional_ro **,atlas_vfat_staged_rw **);
int atlas_vfat_staged_rw_check(atlas_vfat_staged_rw *);
/* Explicit rollback permitted only from still-verified READY. Returns
 * ROLLED_BACK only on same-device/mount + exact clean header witness.
 * Fresh offline checking after close is still required; no release. */
int atlas_vfat_staged_rw_rollback(atlas_vfat_staged_rw *);
/* Releases detached references only. In uncertain state, final kernel
 * teardown may change media metadata; this is not clean-state proof. */
void atlas_vfat_staged_rw_close(atlas_vfat_staged_rw *);
#endif
