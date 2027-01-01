#ifndef ATLAS_VFAT_MOUNT_INTERNAL_H
#define ATLAS_VFAT_MOUNT_INTERNAL_H
#include "atlas_vfat_mount.h"
/* Trusted candidate composition only. The original mount guard remains
 * unchanged at exchange/intents/release callsites. The additional
 * independent witness is set exactly once at admission, cannot be
 * removed, and failure permanently fences the mount. It may not call
 * back into the mount itself or perform media I/O side effects. */
typedef int (*atlas_vfat_mount_bound_fn)(void *);
int atlas_vfat_mount_open_bound(const char *,uint64_t,uint32_t,uint32_t,
    atlas_vfat_mount_bound_fn,void *,atlas_vfat_mount **);
#endif
