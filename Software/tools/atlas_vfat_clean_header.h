#ifndef ATLAS_VFAT_CLEAN_HEADER_H
#define ATLAS_VFAT_CLEAN_HEADER_H
#include <stddef.h>
#include <stdint.h>
/* Read-only pre-mount header classifier. The callback must serve exact
 * bytes from a single stable, independently bound unmounted volume.
 * It returns zero only for a complete read. No opening, mounting,
 * repair, writes, or device/namespace authorization is performed here. */
typedef int (*atlas_vfat_header_read_fn)(void *,uint64_t,void *,size_t);
enum atlas_vfat_header_code {
    AVFH_CLEAR, AVFH_DIRTY, AVFH_HARD_ERROR, AVFH_INCONSISTENT,
    AVFH_UNSUPPORTED, AVFH_IO, AVFH_INVALID
};
struct atlas_vfat_header_report {
    uint32_t sector_bytes,cluster_count;
    uint64_t volume_bytes;
    uint8_t boot_status[2];
    uint32_t fat1[2];
};
/* CLEAR only means selected header markers are clear under the strict
 * profile (two mirrored FATs and exact capacity). It is NOT fsck,
 * permission to mount/write, a receipt, or a recovery authorization.
 * A full independently qualified offline check is still required.
 * All rejected results zero the output. Reads at most four sectors. */
int atlas_vfat_clean_header(atlas_vfat_header_read_fn,void *,uint64_t,
    uint32_t,struct atlas_vfat_header_report *);
const char *atlas_vfat_header_description(int);
#endif
