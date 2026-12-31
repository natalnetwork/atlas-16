#ifndef ATLAS_VFAT_RELEASE_H
#define ATLAS_VFAT_RELEASE_H
#include "atlas_vfat_exchange.h"
/* Source-only graceful release coordination. No mount, umount, device
 * power-off, sysfs write or physical-removal authorization. The kernel
 * namespace observation covers one partition and one mount namespace. */
typedef struct atlas_vfat_release atlas_vfat_release;
enum atlas_vfat_release_status {
    AVR_PRESENT, AVR_ABSENT_SCOPE_ONLY, AVR_DEVICE_ALIAS, AVR_PATH_CONFLICT,
    AVR_IDENTITY_CHANGED, AVR_UNAVAILABLE, AVR_NAMESPACE_CHANGED,
    AVR_NOT_PREPARED, AVR_INVALID
};
/* Pure strict parser. Never produces a real release authorization. */
int atlas_vfat_release_mountinfo_check(const char *,size_t,const char *,uint64_t,uint32_t,uint32_t);
/* Independent trusted callback must verify actual native AFSB+AFGE
 * STOP/drain and clean durable service, not a guest flag. The owner
 * serializes this whole release and prohibits new sessions until done.
 * Accepts only actual paired vfat witness and production exchange.
 * On verified flush, consumes both handles, returns a ticket with no open volume descriptor (namespace pinned).
 * Otherwise retains handles (possibly fenced), returns no ticket. */
typedef int (*atlas_vfat_release_ready_fn)(void *);
struct atlas_vfat_exchange_result atlas_vfat_exchange_prepare_release(
    atlas_vfat_mount **,atlas_vfat_exchange **,atlas_vfat_release_ready_fn,void *,atlas_vfat_release **);
/* Same live kernel observation before and after the administrator
 * performs an independently authorized, ordinary unmount. BEFORE:
 * only PRESENT confirms exact mount remains and no conflicting alias.
 * AFTER: only ABSENT_SCOPE_ONLY confirms absence in captured namespace;
 * never permission to physically remove a USB device. No cached success. */
int atlas_vfat_release_precheck(const atlas_vfat_release *);
int atlas_vfat_release_observe(const atlas_vfat_release *);
void atlas_vfat_release_close(atlas_vfat_release *);
const char *atlas_vfat_release_description(int);
#endif
