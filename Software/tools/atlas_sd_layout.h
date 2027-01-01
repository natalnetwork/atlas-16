#ifndef ATLAS_SD_LAYOUT_H
#define ATLAS_SD_LAYOUT_H
#include <stddef.h>
#include <stdint.h>
/* Pure consistency check for the proposed R9 data layout, not authority to
 * access a disk. The privileged provisioner must independently bind these
 * observations to the actual boot disk (raw descriptor and kernel sysfs).
 * Never accepts a guest-supplied path, label or guessed partition device. */
struct atlas_sd_device { uint32_t major,minor; };
struct atlas_sd_layout_part {
    uint32_t index;
    struct atlas_sd_device device,parent;
    uint64_t start,size; /* 512-byte sectors */
};
struct atlas_sd_layout_evidence {
    uint64_t total_sectors,diskseq;
    uint32_t sector_bytes,part_count;
    struct atlas_sd_device disk;
    struct atlas_sd_layout_part parts[4]; /* exactly indices 1 through 4 */
};
struct atlas_sd_layout_result {
    struct atlas_sd_device internal,exchange;
    uint64_t diskseq;
};
/* Returns 1 for matching evidence and 0 otherwise. Result erased on failure.
 * No mount, read/write/format or journal admission occurs here. */
int atlas_sd_layout_check(const unsigned char *,size_t,
                          const struct atlas_sd_layout_evidence *,
                          struct atlas_sd_layout_result *);
#endif
