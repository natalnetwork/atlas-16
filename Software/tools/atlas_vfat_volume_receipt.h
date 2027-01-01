#ifndef ATLAS_VFAT_VOLUME_RECEIPT_H
#define ATLAS_VFAT_VOLUME_RECEIPT_H
#include "atlas_vfat_device_scope.h"
/* Privileged read-only callback candidate using exact admitted Linux
 * vfat mount, private namespace, actual sysfs disk inventory, diskseq
 * and kernel boot UUID. Same boot and unchanged connected inventory
 * only; reboot/replug requires independent manual reconciliation, NOT
 * an automatic identity match. Does not read/write raw media or certify
 * FAT32 vs FAT16. Mount must outlive the receipt provider. */
typedef struct atlas_vfat_volume_receipt atlas_vfat_volume_receipt;
int atlas_vfat_volume_receipt_open(atlas_vfat_mount *,atlas_vfat_volume_receipt **);
/* Compatible with atlas_vfat_volume_observe_fn. Sticky loss; full zero
 * result on error. Exact supplied FD guard and kernel identity required. */
int atlas_vfat_volume_receipt_observe(void *,int,uint8_t[32]);
void atlas_vfat_volume_receipt_close(atlas_vfat_volume_receipt *);
#endif
