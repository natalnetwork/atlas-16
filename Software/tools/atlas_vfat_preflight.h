#ifndef ATLAS_VFAT_PREFLIGHT_H
#define ATLAS_VFAT_PREFLIGHT_H
#include "atlas_vfat_clean_header.h"
#include "atlas_vfat_offline_runner.h"
/* Dedicated trusted admin caller only; this read-only scope is not a
 * media release. Node is a direct /dev basename, never supplied by a
 * guest, config file on external media, symlink, or arbitrary path. */
typedef struct atlas_vfat_preflight atlas_vfat_preflight;
enum atlas_vfat_preflight_code {
    AVPF_HELD_SCOPE_ONLY, AVPF_INVALID, AVPF_BUSY, AVPF_CHANGED,
    AVPF_UNAVAILABLE, AVPF_HEADER_REFUSED, AVPF_OFFLINE_REFUSED, AVPF_TRANSITION_REFUSED, AVPF_RO_DETACHED
};
/* Pin one actual block-device node and obtain an exclusive O_RDONLY FD,
 * matching independent expected device ID and disk generation. All
 * whole-disk member mounts absent in the pinned private namespace;
 * no holders/slaves or swap. No mount, write, data repair or permission. */
int atlas_vfat_preflight_open(const char *,uint32_t,uint32_t,uint64_t,
    atlas_vfat_preflight **);
/* Re-observe exact held node, FD, disk generation, geometry, namespace
 * and whole-disk inventory. Failure is sticky. */
int atlas_vfat_preflight_check(atlas_vfat_preflight *);
/* Bounded read-only header check, bracketed by live scope checks.
 * Nonclear header fences handle, no report on refusal. CLEAR still
 * requires independent full off-line FS check and mount qualification. */
int atlas_vfat_preflight_header(atlas_vfat_preflight *,int *,
    struct atlas_vfat_header_report *);
/* Separately pins the trusted checker and runs read-only in a restricted
 * child. The full header and exact scope are freshly rechecked, and
 * failure is sticky. Success still grants no writable mount authority. */
int atlas_vfat_preflight_offline_check(atlas_vfat_preflight *,int,const uint8_t[32],
    unsigned,int *,struct atlas_vfat_offline_report *);
/* Provisional, detached read-only mount only. Fresh complete offline
 * check required. On attempt the old exclusive scope is consumed or
 * fenced; no automatic retry. No namespace attachment, RW transition,
 * filesystem write, device release, or detachable FD granted to caller.
 * Rechecks same inode/device/disk generation and full checker after
 * the read-only VFS claim. Requires trusted dedicated administrator and
 * qualified environment without competing nonexclusive raw writers. */
typedef struct atlas_vfat_provisional_ro atlas_vfat_provisional_ro;
int atlas_vfat_provisional_ro_open(atlas_vfat_preflight **,int,const uint8_t[32],
    unsigned,atlas_vfat_provisional_ro **);
int atlas_vfat_provisional_ro_check(atlas_vfat_provisional_ro *);
/* Copy one bounded root file block through the detached RO mount.
 * Never exports a file/mount descriptor, never attaches or writes.
 * Caller receives zero bytes on all failures; EOF is a successful
 * zero-length read. No guest input or directory traversal yet. */
enum atlas_vfat_ro_read_code {
    AVRR_OK, AVRR_INVALID, AVRR_NOT_FOUND, AVRR_NOT_REGULAR, AVRR_SCOPE_LOST, AVRR_IO, AVRR_LIMIT, AVRR_DIGEST, AVRR_HASH
};
#define ATLAS_VFAT_RO_READ_MAX 512u
int atlas_vfat_provisional_ro_read(atlas_vfat_provisional_ro *,const char *,
    uint64_t,void *,size_t,size_t *);
/* Capture exactly one bounded root file and SHA-256 for a later explicit
 * AtlasDOS transaction. No output bytes are modified on failure; count
 * and digest are zero. Optional independent expected digest may alias
 * returned digest. No guest authority or write path. */
#define ATLAS_VFAT_RO_CAPTURE_MAX (4u*1024u*1024u)
int atlas_vfat_provisional_ro_capture(atlas_vfat_provisional_ro *,const char *,
    const uint8_t expected[32],void *,size_t,size_t *,uint8_t digest[32]);
/* Admin-only bounded root catalog, same ASCII wildcard semantics as
 * AtlasOS DIR. Returned names are stable uppercase 8.3. Unsupported
 * types, long names, reserved recovery names and excess size are
 * counted, never silently presented as importable files. */
#define ATLAS_VFAT_RO_DIR_MAX 256u
#define ATLAS_VFAT_RO_SCAN_MAX 4096u
struct atlas_vfat_ro_entry {char name[13];uint32_t size;};
struct atlas_vfat_ro_dir_report {
    uint32_t examined,matched,directories,unsupported,too_large,recovery_artifacts;
};
/* Pure matcher: 1 match, 0 no match, -1 invalid name or mask. NULL mask
 * means all. No locale/path expansion. */
int atlas_vfat_ro_mask_match(const char *name,const char *mask);
int atlas_vfat_provisional_ro_list(atlas_vfat_provisional_ro *,const char *,
    struct atlas_vfat_ro_entry *,size_t,struct atlas_vfat_ro_dir_report *);
void atlas_vfat_provisional_ro_close(atlas_vfat_provisional_ro *);
void atlas_vfat_preflight_close(atlas_vfat_preflight *);
const char *atlas_vfat_preflight_description(int);
#endif
