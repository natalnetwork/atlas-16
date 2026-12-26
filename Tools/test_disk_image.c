#define _GNU_SOURCE
#define _FILE_OFFSET_BITS 64
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#include "../Software/tools/atlas_disk_image.h"

static unsigned checks;
#define CHECK(expr) do { ++checks; if (!(expr)) { \
    fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #expr); exit(1); } } while (0)

/* Interpose actual IO selectively. Production compilation uses native
 * syscalls; this fixture checks short/EINTR/error paths deterministically. */
static int read_mode, write_mode, sync_mode, read_calls, write_calls, sync_calls;
static ssize_t fixture_pread(int fd, void *b, size_t n, off_t off)
{
    ++read_calls;
    if (read_mode == 1) {
        if (read_calls == 1) { errno = EINTR; return -1; }
        if (n > 37) n = 37;
    } else if (read_mode == 2) {
        if (read_calls == 1 && n > 51) n = 51;
        else { errno = EIO; return -1; }
    } else if (read_mode == 3) return 0;
    return pread(fd, b, n, off);
}
static ssize_t fixture_pwrite(int fd, const void *b, size_t n, off_t off)
{
    ++write_calls;
    if (write_mode == 1) {
        if (write_calls == 1) { errno = EINTR; return -1; }
        if (n > 23) n = 23;
    } else if (write_mode == 2) {
        if (write_calls == 1 && n > 51) n = 51;
        else { errno = EIO; return -1; }
    } else if (write_mode == 3) return 0;
    return pwrite(fd, b, n, off);
}
static int fixture_fdatasync(int fd)
{
    ++sync_calls;
    if (sync_mode == 1 && sync_calls == 1) { errno = EINTR; return -1; }
    if (sync_mode == 2) { errno = EIO; return -1; }
    return fdatasync(fd);
}
#define pread fixture_pread
#define pwrite fixture_pwrite
#define fdatasync fixture_fdatasync
#include "../Software/tools/atlas_disk_image.c"
#undef pread
#undef pwrite
#undef fdatasync

static int all_zero(const uint8_t *b)
{
    for (unsigned i = 0; i < ATLAS_SECTOR_BYTES; ++i) if (b[i]) return 0;
    return 1;
}
static void path_join(char path[1024], const char *dir, const char *name)
{
    int n = snprintf(path, 1024, "%s/%s", dir, name);
    CHECK(n > 0 && n < 1024);
}
static void make_file(const char *p, off_t size)
{
    int fd = open(p, O_CREAT | O_EXCL | O_RDWR, 0600);
    CHECK(fd >= 0);
    CHECK(ftruncate(fd, size) == 0);
    CHECK(close(fd) == 0);
}
static void reset_faults(void)
{
    read_mode = write_mode = sync_mode = 0;
    read_calls = write_calls = sync_calls = 0;
}
int main(int argc, char **argv)
{
    CHECK(argc == 2);
    char path[1024], bad[1024], link[1024], fifo[1024], empty[1024], large[1024], absent[1024];
    path_join(path, argv[1], "image.bin");
    path_join(bad, argv[1], "misaligned.bin");
    path_join(link, argv[1], "image-symlink");
    path_join(fifo, argv[1], "fifo");
    path_join(empty, argv[1], "empty.bin");
    path_join(large, argv[1], "last-lba.bin");
    path_join(absent, argv[1], "must-not-create.bin");
    make_file(path, 1536); make_file(bad, 513); make_file(empty, 0);
    CHECK(symlink(path, link) == 0);
    CHECK(mkfifo(fifo, 0600) == 0);
    atlas_disk_image image = ATLAS_DISK_IMAGE_INIT, other = ATLAS_DISK_IMAGE_INIT;
    uint8_t data[512], got[512], zero[512] = {0};
    for (unsigned i = 0; i < sizeof data; ++i) data[i] = (uint8_t)(i ^ (i >> 8) ^ 0xa5);
    CHECK(atlas_image_open(&image, absent, true) == ATLAS_IMAGE_IO);
    CHECK(access(absent, F_OK) == -1 && errno == ENOENT);
    CHECK(atlas_image_open(&image, bad, true) == ATLAS_IMAGE_SIZE);
    CHECK(atlas_image_open(&image, empty, true) == ATLAS_IMAGE_SIZE);
    CHECK(atlas_image_open(&image, link, true) == ATLAS_IMAGE_NOT_REGULAR);
    CHECK(atlas_image_open(&image, fifo, true) == ATLAS_IMAGE_NOT_REGULAR);
    CHECK(atlas_image_open(&image, argv[1], true) == ATLAS_IMAGE_NOT_REGULAR);
    CHECK(atlas_image_open(&image, path, false) == ATLAS_IMAGE_OK);
    CHECK(image.sectors == 3 && !image.writable);
    CHECK(atlas_image_open(&other, path, false) == ATLAS_IMAGE_OK);
    atlas_image_close(&other);
    CHECK(atlas_image_open(&other, path, true) == ATLAS_IMAGE_LOCKED);
    CHECK(atlas_image_open(&image, path, true) == ATLAS_IMAGE_ARGUMENT);
    CHECK(atlas_image_read(&image, 2, got) == ATLAS_IMAGE_OK && all_zero(got));
    CHECK(atlas_image_write(&image, 1, data) == ATLAS_IMAGE_READ_ONLY);
    CHECK(write_calls == 0);
    memset(got, 0xff, sizeof got);
    CHECK(atlas_image_read(&image, 3, got) == ATLAS_IMAGE_BOUNDS && all_zero(got));
    CHECK(atlas_image_read(&image, UINT32_MAX, got) == ATLAS_IMAGE_BOUNDS);
    atlas_image_close(&image); atlas_image_close(&image);
    CHECK(atlas_image_read(&image, 0, got) == ATLAS_IMAGE_ARGUMENT && all_zero(got));
    CHECK(atlas_image_open(&image, path, true) == ATLAS_IMAGE_OK);
    CHECK(atlas_image_open(&other, path, false) == ATLAS_IMAGE_LOCKED);
    reset_faults(); write_mode = sync_mode = 1;
    CHECK(atlas_image_write(&image, 2, data) == ATLAS_IMAGE_OK);
    CHECK(write_calls > 20 && sync_calls == 2);
    reset_faults(); read_mode = 1;
    CHECK(atlas_image_read(&image, 2, got) == ATLAS_IMAGE_OK);
    CHECK(read_calls > 10 && memcmp(got, data, sizeof got) == 0);
    reset_faults();
    CHECK(atlas_image_read(&image, 0, got) == ATLAS_IMAGE_OK && all_zero(got));
    CHECK(atlas_image_read(&image, 1, got) == ATLAS_IMAGE_OK && all_zero(got));
    CHECK(atlas_image_write(&image, 3, data) == ATLAS_IMAGE_BOUNDS);
    CHECK(write_calls == 0);
    read_mode = 2; read_calls = 0;
    CHECK(atlas_image_read(&image, 2, got) == ATLAS_IMAGE_IO && all_zero(got));
    read_mode = 3; read_calls = 0;
    CHECK(atlas_image_read(&image, 2, got) == ATLAS_IMAGE_IO && all_zero(got));
    reset_faults(); write_mode = 2;
    CHECK(atlas_image_write(&image, 1, data) == ATLAS_IMAGE_WRITE_UNCERTAIN);
    CHECK(write_calls == 2 && sync_calls == 0 && image.poisoned);
    CHECK(atlas_image_write(&image, 1, data) == ATLAS_IMAGE_WRITE_UNCERTAIN && write_calls == 2);
    atlas_image_close(&image);
    reset_faults();
    CHECK(atlas_image_open(&image, path, true) == ATLAS_IMAGE_OK);
    CHECK(atlas_image_read(&image, 2, got) == ATLAS_IMAGE_OK && memcmp(got, data, sizeof got) == 0);
    CHECK(atlas_image_read(&image, 1, got) == ATLAS_IMAGE_OK);
    CHECK(memcmp(got, data, 51) == 0 && memcmp(got + 51, zero, sizeof got - 51) == 0);
    sync_mode = 2;
    CHECK(atlas_image_write(&image, 0, data) == ATLAS_IMAGE_WRITE_UNCERTAIN && image.poisoned);
    CHECK(sync_calls == 1);
    atlas_image_close(&image);
    reset_faults();
    CHECK(atlas_image_open(&image, path, true) == ATLAS_IMAGE_OK);
    write_mode = 3;
    CHECK(atlas_image_write(&image, 0, data) == ATLAS_IMAGE_WRITE_UNCERTAIN);
    CHECK(write_calls == 1);
    atlas_image_close(&image);
    reset_faults();
    CHECK(atlas_image_open(&image, path, true) == ATLAS_IMAGE_OK);
    /* Non-cooperating size change, despite advisory lock, should fail
     * preflight and never extend the smaller image back to original size. */
    CHECK(truncate(path, 1024) == 0);
    CHECK(atlas_image_write(&image, 2, data) == ATLAS_IMAGE_CHANGED && write_calls == 0);
    CHECK(atlas_image_read(&image, 1, got) == ATLAS_IMAGE_CHANGED && all_zero(got));
    atlas_image_close(&image);
    struct stat st; CHECK(stat(path, &st) == 0 && st.st_size == 1024);
    /* Max address range with a sparse file: no actual 2 TiB allocation. */
    make_file(large, (off_t)(UINT64_C(1) << 41));
    CHECK(atlas_image_open(&image, large, true) == ATLAS_IMAGE_OK);
    CHECK(image.sectors == (UINT64_C(1) << 32));
    CHECK(atlas_image_write(&image, UINT32_MAX, data) == ATLAS_IMAGE_OK);
    CHECK(atlas_image_read(&image, UINT32_MAX, got) == ATLAS_IMAGE_OK);
    CHECK(memcmp(got, data, sizeof got) == 0);
    CHECK(atlas_image_read(&image, 0, got) == ATLAS_IMAGE_OK && memcmp(got, zero, sizeof got) == 0);
    atlas_image_close(&image);
    CHECK(truncate(large, (off_t)(UINT64_C(1) << 41) + 512) == 0);
    CHECK(atlas_image_open(&image, large, false) == ATLAS_IMAGE_SIZE);
    printf("PASS disk image %u checks, regular-only, bounds, lock, short IO, uncertain writes\n", checks);
    return 0;
}
