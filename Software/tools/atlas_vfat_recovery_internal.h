#ifndef ATLAS_VFAT_RECOVERY_INTERNAL_H
#define ATLAS_VFAT_RECOVERY_INTERNAL_H
#include "atlas_vfat_exchange.h"
/* Private read-only observer: matchers classify a verified snapshot's bytes.
 * They are never used to authorize writes, release or media repair. */
typedef int (*atlas_vfat_recovery_match_fn)(const void *,size_t,const void *,uint32_t *);
struct atlas_vfat_exchange_result atlas_vfat_recovery_observe_guarded(int,
    atlas_vfat_exchange_guard_fn,void *,const char *,atlas_vfat_recovery_match_fn,
    const void *,struct atlas_vfat_recovery_report *);
#endif
