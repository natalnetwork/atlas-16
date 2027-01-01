#ifndef ATLAS_INTERNAL_EXT4_MOUNTINFO_H
#define ATLAS_INTERNAL_EXT4_MOUNTINFO_H
#include "atlas_vfat_release_internal.h"
/* Pure complete mount-table candidate evidence only. Fixed /run/atlas16/internal
 * whole ext4 root, expected trusted mount ID and major/minor, private namespace
 * (no propagation), rw,nosuid,nodev,noexec, no device alias or nested mount.
 * AVR_PRESENT is an observation, not mount/device/journal/write authority. */
int atlas_internal_ext4_mountinfo_check(const char *,size_t,uint64_t,uint32_t,uint32_t);
#endif
