#ifndef ATLAS_VFAT_DEVICE_SCOPE_H
#define ATLAS_VFAT_DEVICE_SCOPE_H
#include "atlas_vfat_release.h"
/* Read-only candidate for whole block-disk evidence, not physical USB
 * removal, device permission, or a mount namespace ownership proof.
 * Must capture while original admitted mount is still present. */
typedef struct atlas_vfat_device_scope atlas_vfat_device_scope;
enum atlas_vfat_device_scope_code {
    AVDS_PRESENT, AVDS_ABSENT_SCOPE_ONLY, AVDS_BUSY, AVDS_PROPAGATING,
    AVDS_CHANGED, AVDS_UNAVAILABLE, AVDS_NOT_PREPARED, AVDS_SWAP_ACTIVE
};
/* A successful open returns PRESENT, not permission to unmount. Fixed
 * kernel sysfs only; no caller-supplied device path, geometry or number. */
int atlas_vfat_device_scope_open(atlas_vfat_mount *, atlas_vfat_device_scope **);
/* Same original mount + namespace ticket; recheck all disk members and
 * the complete mount table. No operation on media, cached success, or
 * proof of mounts/handles outside the admitted namespace. */
int atlas_vfat_device_scope_check(const atlas_vfat_device_scope *,const atlas_vfat_release *);
void atlas_vfat_device_scope_close(atlas_vfat_device_scope *);
const char *atlas_vfat_device_scope_description(int);
#endif
