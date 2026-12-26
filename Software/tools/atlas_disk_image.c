/* Linux HPS media layer: explicit regular file image, never a raw device.
 * No create/truncate, no automatic retry after uncertain write. Cooperating
 * users hold flock; non-cooperating writers must not modify the image. */
#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif
#ifndef _FILE_OFFSET_BITS
#define _FILE_OFFSET_BITS 64
#endif

#include "atlas_disk_image.h"
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <unistd.h>

_Static_assert(sizeof(off_t) >= 8, "32-bit host needs large-file support");

static atlas_image_status image_size(const struct stat *st, uint64_t *sectors)
{
    if (!S_ISREG(st->st_mode)) return ATLAS_IMAGE_NOT_REGULAR;
    if (st->st_size <= 0 ||
        st->st_size % ATLAS_SECTOR_BYTES != 0 ||
        (uint64_t)st->st_size / ATLAS_SECTOR_BYTES > (UINT64_C(1) << 32))
        return ATLAS_IMAGE_SIZE;
    *sectors = (uint64_t)st->st_size / ATLAS_SECTOR_BYTES;
    return ATLAS_IMAGE_OK;
}

void atlas_image_close(atlas_disk_image *image)
{
    if (!image) return;
    if (image->fd >= 0) close(image->fd);
    *image = (atlas_disk_image)ATLAS_DISK_IMAGE_INIT;
}

atlas_image_status atlas_image_open(atlas_disk_image *image, const char *path, bool writable)
{
    if (!image || image->fd >= 0 || !path || !*path) return ATLAS_IMAGE_ARGUMENT;
    /* Inspect an O_PATH handle BEFORE opening with read/write permissions.
     * A device, symlink, directory or FIFO is never opened for media I/O.
     * Reopen by the pinned Linux procfd path and compare identity. */
    int anchor = open(path, O_PATH | O_NOFOLLOW | O_CLOEXEC);
    if (anchor < 0) return ATLAS_IMAGE_IO;
    struct stat identity, current;
    uint64_t sectors = 0;
    atlas_image_status result = ATLAS_IMAGE_IO;
    int fd = -1;
    if (fstat(anchor, &identity) != 0) goto out;
    result = image_size(&identity, &sectors);
    if (result != ATLAS_IMAGE_OK) goto out;
    char procfd[64];
    int n = snprintf(procfd, sizeof procfd, "/proc/self/fd/%d", anchor);
    if (n < 0 || (size_t)n >= sizeof procfd) { result = ATLAS_IMAGE_IO; goto out; }
    fd = open(procfd, (writable ? O_RDWR : O_RDONLY) | O_CLOEXEC);
    if (fd < 0 || fstat(fd, &current) != 0) { result = ATLAS_IMAGE_IO; goto out; }
    if (!S_ISREG(current.st_mode) || current.st_dev != identity.st_dev ||
        current.st_ino != identity.st_ino) { result = ATLAS_IMAGE_CHANGED; goto out; }
    int lock_result;
    do { lock_result = flock(fd, (writable ? LOCK_EX : LOCK_SH) | LOCK_NB); }
    while (lock_result < 0 && errno == EINTR);
    if (lock_result < 0) {
        result = errno == EWOULDBLOCK || errno == EAGAIN ? ATLAS_IMAGE_LOCKED : ATLAS_IMAGE_IO;
        goto out;
    }
    if (fstat(fd, &current) != 0) { result = ATLAS_IMAGE_IO; goto out; }
    uint64_t locked_sectors;
    result = image_size(&current, &locked_sectors);
    if (result != ATLAS_IMAGE_OK) goto out;
    if (sectors != locked_sectors) { result = ATLAS_IMAGE_CHANGED; goto out; }
    *image = (atlas_disk_image){ .fd = fd, .sectors = sectors, .writable = writable, .poisoned = false };
    fd = -1;
out:
    if (fd >= 0) close(fd);
    close(anchor);
    return result;
}

static atlas_image_status unchanged(const atlas_disk_image *image)
{
    struct stat current;
    uint64_t sectors;
    if (fstat(image->fd, &current) != 0) return ATLAS_IMAGE_IO;
    if (image_size(&current, &sectors) != ATLAS_IMAGE_OK || sectors != image->sectors)
        return ATLAS_IMAGE_CHANGED;
    return ATLAS_IMAGE_OK;
}

static atlas_image_status check_operation(atlas_disk_image *image, uint32_t lba, bool write)
{
    if (!image || image->fd < 0 || image->sectors == 0) return ATLAS_IMAGE_ARGUMENT;
    if (image->poisoned) return ATLAS_IMAGE_WRITE_UNCERTAIN;
    if (write && !image->writable) return ATLAS_IMAGE_READ_ONLY;
    if ((uint64_t)lba >= image->sectors) return ATLAS_IMAGE_BOUNDS;
    return unchanged(image);
}

atlas_image_status atlas_image_read(atlas_disk_image *image, uint32_t lba,
                                    uint8_t sector[ATLAS_SECTOR_BYTES])
{
    if (!sector) return ATLAS_IMAGE_ARGUMENT;
    memset(sector, 0, ATLAS_SECTOR_BYTES);
    atlas_image_status result = check_operation(image, lba, false);
    if (result != ATLAS_IMAGE_OK) return result;
    /* Stage data locally until the entire sector and size check passed. */
    uint8_t staging[ATLAS_SECTOR_BYTES];
    size_t transferred = 0;
    off_t base = (off_t)((uint64_t)lba * ATLAS_SECTOR_BYTES);
    while (transferred < sizeof staging) {
        size_t remaining = sizeof staging - transferred;
        ssize_t got = pread(image->fd, staging + transferred, remaining, base + (off_t)transferred);
        if (got < 0 && errno == EINTR) continue;
        if (got <= 0 || (size_t)got > remaining) return ATLAS_IMAGE_IO;
        transferred += (size_t)got;
    }
    result = unchanged(image);
    if (result == ATLAS_IMAGE_OK) memcpy(sector, staging, sizeof staging);
    return result;
}

atlas_image_status atlas_image_write(atlas_disk_image *image, uint32_t lba,
                                     const uint8_t sector[ATLAS_SECTOR_BYTES])
{
    if (!sector) return ATLAS_IMAGE_ARGUMENT;
    atlas_image_status result = check_operation(image, lba, true);
    if (result != ATLAS_IMAGE_OK) return result;
    size_t transferred = 0;
    off_t base = (off_t)((uint64_t)lba * ATLAS_SECTOR_BYTES);
    while (transferred < ATLAS_SECTOR_BYTES) {
        size_t remaining = ATLAS_SECTOR_BYTES - transferred;
        ssize_t wrote = pwrite(image->fd, sector + transferred, remaining, base + (off_t)transferred);
        if (wrote < 0 && errno == EINTR) continue;
        if (wrote <= 0 || (size_t)wrote > remaining) goto uncertain;
        transferred += (size_t)wrote;
    }
    int sync_result;
    do { sync_result = fdatasync(image->fd); } while (sync_result < 0 && errno == EINTR);
    if (sync_result != 0 || unchanged(image) != ATLAS_IMAGE_OK) goto uncertain;
    return ATLAS_IMAGE_OK;
uncertain:
    /* Partial / possibly durable media mutation, never auto-replay. Keep
     * session fail-closed until an explicit close/reopen and media review. */
    image->poisoned = true;
    return ATLAS_IMAGE_WRITE_UNCERTAIN;
}
