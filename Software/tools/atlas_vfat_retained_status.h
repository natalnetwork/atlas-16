#ifndef ATLAS_VFAT_RETAINED_STATUS_H
#define ATLAS_VFAT_RETAINED_STATUS_H
#include <stdint.h>
#include "atlas_file_mount_witness.h"
/* Host-side diagnostic only. Both witness and fd must already refer to the
 * independently admitted INTERNAL journal directory; never take a path or
 * witness from guest input. No media identity or authority is returned. */
enum {
    AVRS_VERSION=1,
    AVRS_OUTCOME_UNKNOWN=1u<<0,
    AVRS_DO_NOT_RETRY=1u<<1,
    AVRS_RETAINED_PRESENT=1u<<2
};
struct atlas_vfat_retained_status {
    uint32_t version,code,profile,flags;
};
/* Fixed redacted fields; no transaction/volume ID, name or content digest.
 * AVI_INTENT_OK means retained evidence was read, NOT that a write committed.
 * Source/profile fields are zero on failure; no retry on any result. */
int atlas_vfat_retained_status_observe(atlas_mount_witness *,int,struct atlas_vfat_retained_status *);
#endif
