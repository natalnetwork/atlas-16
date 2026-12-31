#ifndef ATLAS_VFAT_RELEASE_INTERNAL_H
#define ATLAS_VFAT_RELEASE_INTERNAL_H
#include "atlas_vfat_release.h"
#include <limits.h>
#include <sys/types.h>
/* Trusted module-private ticket state. No portable wire representation. */
struct atlas_vfat_release {
    uint64_t id;
    uint32_t major,minor;
    dev_t ns_dev;
    ino_t ns_ino;
    int prepared,ns_fd;
    char path[PATH_MAX];
};
/* Capture only from a real live mount witness, not caller-supplied path. */
int atlas_vfat_mount_release_identity(atlas_vfat_mount *,atlas_vfat_release *);
int atlas_vfat_exchange_matches_mount(atlas_vfat_exchange *,atlas_vfat_mount *);
#endif
