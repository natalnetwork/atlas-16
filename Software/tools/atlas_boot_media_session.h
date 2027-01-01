#ifndef ATLAS_BOOT_MEDIA_SESSION_H
#define ATLAS_BOOT_MEDIA_SESSION_H
#include "atlas_boot_disk.h"
#include "atlas_boot_sector_guard.h"

/* Source-only composition. The independently qualified provider must
 * supply the typed lower bus, live boot epoch and fresh session ID.
 * No /dev/mem, physical mapping, hardware grant or reset is performed.
 * Use ATLAS_BOOT_MEDIA_INIT once; the structure is noncopyable while
 * running, single-threaded, and cannot be rearmed after stop or fault. */
typedef enum {
    ATLAS_BOOT_MEDIA_NEW=0, ATLAS_BOOT_MEDIA_RUNNING,
    ATLAS_BOOT_MEDIA_FAULTED, ATLAS_BOOT_MEDIA_STOPPED
} atlas_boot_media_stage;
typedef struct {
    atlas_disk_image disk;
    atlas_boot_sector_guard guard;
    atlas_sector_service service;
    atlas_boot_media_stage stage;
    atlas_boot_disk_status image_status;
    atlas_service_result last_result;
    bool owns_disk;
    bool image_attempted; /* image_status meaningful only after an attempt */
} atlas_boot_media_session;
#define ATLAS_BOOT_MEDIA_INIT { .disk = ATLAS_DISK_IMAGE_INIT }

atlas_service_result atlas_boot_media_begin(atlas_boot_media_session *m,
    atlas_sector_bus lower, void *fence_context, atlas_boot_sector_fence fence,
    uint64_t epoch, uint32_t session, const char *path,
    const uint8_t expected[ATLAS_BOOT_DISK_SHA_BYTES]);
/* A per-sector READ_ONLY or BOUNDS result is recoverable only when
 * stage remains RUNNING. FAULTED is sticky and last_result is retained. */
atlas_service_result atlas_boot_media_poll(atlas_boot_media_session *m);
/* Local shutdown only: closes the sealed descriptor and forbids any
 * further transactions. Does not claim FPGA drain, reset or release;
 * the independent provider must fence and retire the hardware. */
void atlas_boot_media_stop(atlas_boot_media_session *m);
#endif
