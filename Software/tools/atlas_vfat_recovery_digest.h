#ifndef ATLAS_VFAT_RECOVERY_DIGEST_H
#define ATLAS_VFAT_RECOVERY_DIGEST_H
#include "atlas_vfat_exchange.h"
/* SHA-256 and length are supplied by an independently retained trusted
 * intent, never inferred from the volume under inspection. This is only
 * content observation, not proof of media identity, commit or authority. */
struct atlas_vfat_content_identity {uint32_t size;uint8_t digest[32];};
struct atlas_vfat_exchange_result atlas_vfat_recovery_inspect_digest_guarded(int,
    atlas_vfat_exchange_guard_fn,void *,const char *,const struct atlas_vfat_content_identity *,
    const struct atlas_vfat_content_identity *,struct atlas_vfat_recovery_report *);
struct atlas_vfat_exchange_result atlas_vfat_recovery_inspect_digest(atlas_vfat_mount *,
    const char *,const struct atlas_vfat_content_identity *,const struct atlas_vfat_content_identity *,
    struct atlas_vfat_recovery_report *);
#endif
