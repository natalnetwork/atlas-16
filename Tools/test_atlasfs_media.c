/* Reference Python image through the production read-only C media layer.
 * Only temporary regular files supplied by the test are opened. */
#include <stdio.h>
#include <stdint.h>
#include "../Software/tools/atlas_disk_image.h"

int main(int argc, char **argv)
{
    if (argc != 2) return 1;
    atlas_disk_image image = ATLAS_DISK_IMAGE_INIT;
    if (atlas_image_open(&image, argv[1], false) != ATLAS_IMAGE_OK) return 2;
    uint8_t bytes[ATLAS_SECTOR_BYTES];
    if (image.writable || image.sectors > 32767 || image.sectors < 2) return 3;
    for (uint32_t lba=0; lba<image.sectors; ++lba) {
        if (atlas_image_read(&image, lba, bytes) != ATLAS_IMAGE_OK) return 4;
        if (fwrite(bytes, 1, sizeof bytes, stdout) != sizeof bytes) return 5;
    }
    if (atlas_image_read(&image, (uint32_t)image.sectors, bytes) != ATLAS_IMAGE_BOUNDS) return 6;
    if (atlas_image_write(&image, 0, bytes) != ATLAS_IMAGE_READ_ONLY) return 7;
    atlas_image_close(&image);
    return 0;
}
