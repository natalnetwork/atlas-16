#ifndef ATLAS_BOOT_SECTOR_RESOURCE_H
#define ATLAS_BOOT_SECTOR_RESOURCE_H
#include "atlas_hps_resource_map.h"
#define ATLAS_BOOT_SECTOR_RECEIPT_BYTES 144u
#define ATLAS_BOOT_SECTOR_RESOURCE_PORT 6u
#define ATLAS_BOOT_SECTOR_RELATIVE 0x9040u
#define ATLAS_BOOT_SECTOR_SPAN 64u
#define ATLAS_BOOT_SECTOR_READ_MASK 0x63fu
#define ATLAS_BOOT_SECTOR_WRITE_MASK 0x1f0u

/* Independently pinned QSR1 companion proposal for the original five
 * resource QMR3, never a raw register permission or physical map.
 * Actual provider must independently establish generated inventory,
 * loaded bitstream/boot lifetime and exclusive typed access. */
int atlas_boot_sector_resource_validate(const __u8 *qmr,size_t qmr_len,
    const __u8 qmr_sha[32],const struct atlas_kio_resource *resources,size_t count,
    const __u8 *qsr,size_t qsr_len,const __u8 qsr_sha[32],
    const struct atlas_kio_resource *sector,atlas_kio_sha256 sha,void *context);
#endif
