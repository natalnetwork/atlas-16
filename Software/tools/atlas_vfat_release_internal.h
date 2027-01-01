#ifndef ATLAS_VFAT_RELEASE_INTERNAL_H
#define ATLAS_VFAT_RELEASE_INTERNAL_H
#include "atlas_vfat_release.h"
#include <limits.h>
#include <sys/types.h>
/* Trusted module-private ticket state. No portable wire representation. */
struct atlas_vfat_release {
    uint64_t id;
    uint32_t major,minor,admission;
    dev_t ns_dev;
    ino_t ns_ino;
    int prepared,ns_fd,unmount_attempted;
    char path[PATH_MAX];
};
/* Internal whole-device extension for the read-only scope checker.
 * Other device IDs and propagation are checked in the SAME snapshot. */
struct atlas_vfat_device_id { uint32_t major,minor; };
enum { AVR_DISK_BUSY=AVR_INVALID+1, AVR_PROPAGATING };
int atlas_vfat_release_observe_scope(const atlas_vfat_release *,
                                      const struct atlas_vfat_device_id *,size_t);
/* Same strict bounded mountinfo parser, no removable-volume access.
 * Requires fixed procfs, original pinned namespace and no propagation. */
int atlas_vfat_private_namespace(const atlas_vfat_release *);
/* Transitional observation only: exact selected mount has per-mount RO
 * but superblock RW, all protective flags retained, same private
 * namespace, no aliases/other disk mounts. Never a release ticket. */
int atlas_vfat_attached_ro_mountinfo_check(const char *,size_t,const char *,uint64_t,
    uint32_t,uint32_t,const struct atlas_vfat_device_id *,size_t);
int atlas_vfat_attached_ro_observe_scope(const atlas_vfat_release *,
    const struct atlas_vfat_device_id *,size_t);

/* Unmounted observation: all exact whole-disk member device IDs must
 * be absent from a complete, private namespace snapshot. No path,
 * release ticket or authority is synthesized. */
int atlas_vfat_unmounted_mountinfo_check(const char *,size_t,
    const struct atlas_vfat_device_id *,size_t);
int atlas_vfat_unmounted_observe_scope(const atlas_vfat_release *,
    const struct atlas_vfat_device_id *,size_t);

/* Capture only from a real live mount witness, not caller-supplied path. */
int atlas_vfat_mount_release_identity(atlas_vfat_mount *,atlas_vfat_release *);
int atlas_vfat_exchange_matches_mount(atlas_vfat_exchange *,atlas_vfat_mount *);
#endif
