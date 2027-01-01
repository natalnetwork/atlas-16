#ifndef ATLAS_VFAT_RETAINED_STATUS_INTERNAL_H
#define ATLAS_VFAT_RETAINED_STATUS_INTERNAL_H
#include "atlas_vfat_retained_status.h"
#include "atlas_vfat_intent.h"
/* Module-private trusted callback; no guest entry or recovery authority. */
int atlas_vfat_retained_status_observe_guarded(int,atlas_vfat_exchange_guard_fn,void *,struct atlas_vfat_retained_status *);
#endif
