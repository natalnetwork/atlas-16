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
    AVFH_UNSUPPORTED, AVFH_IO, AVFH_INVALID, AVFH_TRANSITION_MATCH, AVFH_ACTIVE_MATCH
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
/* Internal observation only: retain exact bytes of all four sectors of
 * one clean baseline. A subsequent observation must be identical except
 * for the designated primary boot state bit (0 -> 1). The caller must
 * supply independently bound exact reads (direct I/O for actual media)
 * and fence all writes until the entire transition is qualified. A MATCH
 * does NOT classify a dirty volume as clean or grant mount authority.
 * First mismatch, I/O failure or invalid check poisons the witness.
 * No write, mount, rollback, device identity or ownership here. */
typedef struct atlas_vfat_transition_witness atlas_vfat_transition_witness;
int atlas_vfat_transition_witness_open(atlas_vfat_header_read_fn,void *,uint64_t,
    uint32_t,atlas_vfat_transition_witness **);
int atlas_vfat_transition_witness_check(atlas_vfat_transition_witness *,
    atlas_vfat_header_read_fn,void *,int expected_primary_dirty);
/* One-way active mode, only after an exact dirty-stage observation.
 * Allocation entries after FAT[0..1] may change during real file writes.
 * Recheck exact primary/backup boot sectors (expected dirty bit only)
 * and original first two reserved FAT entries in both copies. This is
 * not a full FAT audit, power-loss proof, or write/mount permission.
 * Expected clean observation terminates active dirty checks. Sticky
 * refusal for invalid order, I/O or metadata drift; no downgrade. */
int atlas_vfat_transition_witness_begin_active(atlas_vfat_transition_witness *,
    atlas_vfat_header_read_fn,void *);
int atlas_vfat_transition_witness_check_active(atlas_vfat_transition_witness *,
    atlas_vfat_header_read_fn,void *,int expected_primary_dirty);
void atlas_vfat_transition_witness_close(atlas_vfat_transition_witness *);
const char *atlas_vfat_header_description(int);
#endif
