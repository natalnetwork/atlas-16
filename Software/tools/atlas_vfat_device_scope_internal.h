#ifndef ATLAS_VFAT_DEVICE_SCOPE_INTERNAL_H
#define ATLAS_VFAT_DEVICE_SCOPE_INTERNAL_H
#include "atlas_vfat_device_scope.h"
/* Canonical same-kernel-boot block inventory for a further restrictive
 * read-only receipt. No caller-supplied device IDs or physical identity. */
#define ATLAS_VFAT_SCOPE_WIRE_MAX (20u+256u*48u)
int atlas_vfat_device_scope_live_wire(const atlas_vfat_device_scope *,atlas_vfat_mount *,int,
    uint8_t[ATLAS_VFAT_SCOPE_WIRE_MAX],size_t *);
/* Internal separate pre-mount scope. Does not open any block device
 * or grant write authority. The caller must independently retain the
 * actual exclusive read-only FD and its observed geometry/identity. */
typedef struct atlas_vfat_unmounted_scope atlas_vfat_unmounted_scope;
int atlas_vfat_unmounted_scope_open(uint32_t,uint32_t,uint64_t,uint64_t,
    atlas_vfat_unmounted_scope **);
int atlas_vfat_unmounted_scope_check(atlas_vfat_unmounted_scope *);
/* After a separately controlled attachment, compare exact pre-mount
 * inventory and pinned namespace to the one permitted transitional RO
 * mount. One identity only, sticky loss. No mount, write or grant. */
int atlas_vfat_unmounted_scope_observe_attached_ro(atlas_vfat_unmounted_scope *,
    const char *,uint64_t);
/* Require successful original attached-RO observation first. Then
 * compare the very same mount/path, namespace and whole-disk receipt
 * after separately controlled per-mount enable. Monotonic RO->RW,
 * no new identity, permission, release or media operation. */
int atlas_vfat_unmounted_scope_observe_attached_rw(atlas_vfat_unmounted_scope *,
    const char *,uint64_t);

/* Exact canonical wire from the ORIGINAL pre-mount disk inventory,
 * not a new disk scope. Requires attached RW and standard bound mount
 * identity, including exact supplied FD. No release or write grant. */
int atlas_vfat_unmounted_scope_live_wire(atlas_vfat_unmounted_scope *,atlas_vfat_mount *,int,
    uint8_t[ATLAS_VFAT_SCOPE_WIRE_MAX],size_t *);
/* Only after a previously observed exact attachment. Observe all
 * original disk members absent again; no mount or physical removal. */
int atlas_vfat_unmounted_scope_observe_unmounted(atlas_vfat_unmounted_scope *);
void atlas_vfat_unmounted_scope_close(atlas_vfat_unmounted_scope *);
#endif
