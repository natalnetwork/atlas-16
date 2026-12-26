#ifndef ATLAS_DISK_IMAGE_H
#define ATLAS_DISK_IMAGE_H

#include <stdbool.h>
#include <stdint.h>

enum { ATLAS_SECTOR_BYTES = 512 };
typedef enum {
    ATLAS_IMAGE_OK = 0,
    ATLAS_IMAGE_ARGUMENT,
    ATLAS_IMAGE_NOT_REGULAR,
    ATLAS_IMAGE_SIZE,
    ATLAS_IMAGE_LOCKED,
    ATLAS_IMAGE_BOUNDS,
    ATLAS_IMAGE_READ_ONLY,
    ATLAS_IMAGE_CHANGED,
    ATLAS_IMAGE_IO,
    ATLAS_IMAGE_WRITE_UNCERTAIN
} atlas_image_status;

typedef struct {
    int fd;
    uint64_t sectors;
    bool writable;
    bool poisoned;
} atlas_disk_image;

#define ATLAS_DISK_IMAGE_INIT { .fd = -1 }

atlas_image_status atlas_image_open(atlas_disk_image *image, const char *path, bool writable);
void atlas_image_close(atlas_disk_image *image);
atlas_image_status atlas_image_read(atlas_disk_image *image, uint32_t lba,
                                    uint8_t sector[ATLAS_SECTOR_BYTES]);
atlas_image_status atlas_image_write(atlas_disk_image *image, uint32_t lba,
                                     const uint8_t sector[ATLAS_SECTOR_BYTES]);

#endif
