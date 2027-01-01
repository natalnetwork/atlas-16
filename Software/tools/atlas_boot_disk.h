#ifndef ATLAS_BOOT_DISK_H
#define ATLAS_BOOT_DISK_H
#include "atlas_disk_image.h"

/* Source-only immutable boot-media preparation. No physical device or
 * provider authority is supplied by opening this in-memory snapshot. */
enum { ATLAS_BOOT_DISK_MAX_SECTORS = 32768, ATLAS_BOOT_DISK_SHA_BYTES = 32 };
typedef enum {
    ATLAS_BOOT_DISK_OK = 0,
    ATLAS_BOOT_DISK_ARGUMENT,
    ATLAS_BOOT_DISK_SOURCE,
    ATLAS_BOOT_DISK_SIZE,
    ATLAS_BOOT_DISK_DIGEST,
    ATLAS_BOOT_DISK_SEAL
} atlas_boot_disk_status;

/* Exact caller-selected SHA-256, copied from an explicitly selected regular
 * read-only image, bounded to 16 MiB. On success out is a read-only sealed
 * memfd and may be closed via atlas_image_close. Never falls back to the
 * mutable original or supplies an implicit physical transport. */
atlas_boot_disk_status atlas_boot_disk_open(atlas_disk_image *out,
    const char *path, const uint8_t expected[ATLAS_BOOT_DISK_SHA_BYTES]);
#endif
