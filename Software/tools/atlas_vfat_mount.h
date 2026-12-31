#ifndef ATLAS_VFAT_MOUNT_H
#define ATLAS_VFAT_MOUNT_H
#include <stddef.h>
#include <stdint.h>
/* External Linux vfat volume admission, deliberately separate from the
 * private POSIX AtlasFS store. No mount/umount, raw device or guest paths.
 * Linux vfat does not itself distinguish FAT12/16/32 in mountinfo; exact
 * on-disk format qualification is a separate step. */
typedef struct atlas_vfat_mount atlas_vfat_mount;
enum atlas_vfat_mount_code {
    AVM_OK, AVM_INVALID, AVM_ACCESS, AVM_CHANGED, AVM_READONLY,
    AVM_UNAVAILABLE, AVM_WRONG_FS, AVM_UNSAFE
};
/* Pure parser for independent review/testing; never grants an admission.
 * Requires exact mount ID, device numbers, mountpoint, root "/", vfat,
 * rw and nodev,nosuid,noexec. Buffer must be complete and newline-ended. */
int atlas_vfat_mountinfo_check(const char *,size_t,const char *,uint64_t,uint32_t,uint32_t);
/* Administrator supplies expected identity, never guest-provided values.
 * Caller owns serialized lifetime; sticky failure requires fresh admission. */
int atlas_vfat_mount_open(const char *,uint64_t,uint32_t,uint32_t,atlas_vfat_mount **);
int atlas_vfat_mount_check(atlas_vfat_mount *);
int atlas_vfat_mount_dup_fd(atlas_vfat_mount *);
int atlas_vfat_mount_guard(void *,int);
void atlas_vfat_mount_close(atlas_vfat_mount *);
const char *atlas_vfat_mount_description(int);
#endif
