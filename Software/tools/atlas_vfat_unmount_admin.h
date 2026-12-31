#ifndef ATLAS_VFAT_UNMOUNT_ADMIN_H
#define ATLAS_VFAT_UNMOUNT_ADMIN_H
#include "atlas_vfat_device_scope.h"
/* Privileged broker-only candidate. NOT part of the guest/ordinary
 * exchange service. The isolated namespace/native service guard is supplied only by
 * atlas_vfat_admin_broker.c. No real board/MMIO authority is created here. */
typedef struct atlas_vfat_admin_guard atlas_vfat_admin_guard;
enum atlas_vfat_unmount_code {
    AVUA_UNMOUNTED_SCOPE_ONLY, AVUA_REFUSED, AVUA_BUSY,
    AVUA_UNCERTAIN, AVUA_ALREADY_ATTEMPTED, AVUA_NOT_PREPARED
};
struct atlas_vfat_unmount_result { int code,error,observation; };
/* Implemented only in a separately audited administrator broker.
 * Must hold an exclusive lease over namespace mutation, stable root-owned
 * mountpoint path, device admission/release and native STOP/drain for
 * the complete operation, including post-observation. Must revalidate
 * the real independent authority, NOT a guest flag or raw MMIO word.
 * Returns 1 only while that same guard is live (before or after unmount). */
int atlas_vfat_admin_guard_held(const atlas_vfat_admin_guard *,const atlas_vfat_release *);
/* Exactly one ordinary umount2 attempt, with UMOUNT_NOFOLLOW only.
 * Never repeat a syscall after any attempted result. Success means
 * absence in this namespace, not physical USB removal. */
struct atlas_vfat_unmount_result atlas_vfat_unmount_admin(
    atlas_vfat_release *,const atlas_vfat_device_scope *,const atlas_vfat_admin_guard *);
const char *atlas_vfat_unmount_description(int);
#endif
