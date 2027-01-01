#ifndef ATLAS_VFAT_DEVICE_SCOPE_INTERNAL_H
#define ATLAS_VFAT_DEVICE_SCOPE_INTERNAL_H
#include "atlas_vfat_device_scope.h"
/* Canonical same-kernel-boot block inventory for a further restrictive
 * read-only receipt. No caller-supplied device IDs or physical identity. */
#define ATLAS_VFAT_SCOPE_WIRE_MAX (20u+256u*48u)
int atlas_vfat_device_scope_live_wire(const atlas_vfat_device_scope *,atlas_vfat_mount *,int,
    uint8_t[ATLAS_VFAT_SCOPE_WIRE_MAX],size_t *);
#endif
