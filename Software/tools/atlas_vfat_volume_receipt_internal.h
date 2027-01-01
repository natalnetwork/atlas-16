#ifndef ATLAS_VFAT_VOLUME_RECEIPT_INTERNAL_H
#define ATLAS_VFAT_VOLUME_RECEIPT_INTERNAL_H
#include "atlas_vfat_volume_receipt.h"
#include "atlas_vfat_device_scope_internal.h"
/* Same canonical digest, but exclusively from the retained original
 * pre-mount scope. No fresh device inventory may become the source of
 * the receipt. Mount and original scope outlive the borrowed provider. */
int atlas_vfat_volume_receipt_open_original(atlas_vfat_mount *,atlas_vfat_unmounted_scope *,atlas_vfat_volume_receipt **);
#endif
