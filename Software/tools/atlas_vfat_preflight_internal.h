#ifndef ATLAS_VFAT_PREFLIGHT_INTERNAL_H
#define ATLAS_VFAT_PREFLIGHT_INTERNAL_H
#include "atlas_vfat_preflight.h"
#include "atlas_vfat_attach_target.h"
#include "atlas_vfat_exchange.h"
#include "atlas_vfat_intent_replace.h"
/* Only built with explicit ATLAS_VFAT_ENABLE_STAGED_CANDIDATE; absent
 * from the read-only CLI and default production builds.
 * Trusted admin candidate, initially detached only. An explicit call to
 * stage consumes the read-only capability and changes only superblock
 * state; per-mount RO/NOSUID/NODEV/NOEXEC must remain set. Explicit
 * same-mount RO attachment is possible only at the fixed trusted target.
 * Optional bounded writer is only an explicit synthetic candidate,
 * no descriptor export, native writer authority or media release. */
typedef struct atlas_vfat_staged_rw atlas_vfat_staged_rw;
enum atlas_vfat_stage_code {
    AVST_INVALID, AVST_READY, AVST_ROLLED_BACK, AVST_REFUSED, AVST_UNCERTAIN,
    AVST_ATTACHED_RO, AVST_UNMOUNTED_ROLLBACK, AVST_ENABLED, AVST_UNMOUNTED_WRITES
};
/* If an owner is consumed, *out owns it even on failure. Refusal before
 * reconfigure and uncertainty after possible reconfigure are separated.
 * No auto-retry, no automatic rollback. Alias use is forbidden. */
int atlas_vfat_staged_rw_open(atlas_vfat_provisional_ro **,atlas_vfat_staged_rw **);
int atlas_vfat_staged_rw_check(atlas_vfat_staged_rw *);
/* Move the exact mount to the fixed trusted pinned empty target, still
 * per-mount RO. Consumes the target at the point of possible attachment;
 * no descriptor/permission or application-write path is exported. */
int atlas_vfat_staged_rw_attach_ro(atlas_vfat_staged_rw *,atlas_vfat_attach_target **);
/* Explicit test-candidate enable only on the already verified attachment.
 * Owns mount, exchange and original evidence; no guest/raw FD exported.
 * The caller serializes access; native service and real media not qualified. */
int atlas_vfat_staged_rw_enable(atlas_vfat_staged_rw *);
struct atlas_vfat_exchange_result atlas_vfat_staged_rw_list(atlas_vfat_staged_rw *,struct atlas_vfat_exchange_entry *,size_t,size_t *);
struct atlas_vfat_exchange_result atlas_vfat_staged_rw_read(atlas_vfat_staged_rw *,const char *,void *,size_t,size_t *);
struct atlas_vfat_exchange_result atlas_vfat_staged_rw_create(atlas_vfat_staged_rw *,const char *,const void *,size_t);
struct atlas_vfat_exchange_result atlas_vfat_staged_rw_replace(atlas_vfat_staged_rw *,const char *,const void *,size_t,const void *,size_t);
/* Trusted durable-intent wrappers, root is separately admitted private
 * internal POSIX journal; guard/context and transaction ID never guest
 * supplied. Receipt retains original pre-mount disk/namespace binding. */
int atlas_vfat_staged_rw_intent_create(atlas_vfat_staged_rw *,const char *,const void *,size_t,
    int,atlas_vfat_exchange_guard_fn,void *,const uint8_t[16],struct atlas_vfat_intent_create_result *);
int atlas_vfat_staged_rw_intent_replace(atlas_vfat_staged_rw *,const char *,const void *,size_t,const void *,size_t,
    int,atlas_vfat_exchange_guard_fn,void *,const uint8_t[16],struct atlas_vfat_intent_replace_result *);
/* Flush, stop and one ordinary unmount, only if still verified. Fresh
 * exclusive full fsck after close and actual file validation mandatory. */
int atlas_vfat_staged_rw_finish(atlas_vfat_staged_rw *);
/* Explicit rollback only from still-verified READY or ATTACHED_RO. Returns
 * ROLLED_BACK only on same-device/mount + exact clean header witness.
 * Attached RO rollback performs one ordinary unmount, then original
 * scope + target and exact clean header witnesses. Fresh offline checking
 * after close is still required; no release. */
int atlas_vfat_staged_rw_rollback(atlas_vfat_staged_rw *);
/* Releases references only. Never implicitly unmounts an attached
 * candidate. In uncertain state, final kernel teardown may change media
 * metadata; close is not clean-state proof. */
void atlas_vfat_staged_rw_close(atlas_vfat_staged_rw *);
#endif
