#ifndef ATLAS_VFAT_INTENT_H
#define ATLAS_VFAT_INTENT_H
#include "atlas_vfat_recovery_digest.h"
/* Immutable host-only evidence for ONE external replacement. Dedicated
 * independently admitted private local POSIX directory, never the external
 * vfat volume. Caller supplies an independently scoped volume receipt and
 * nonzero unique transaction ID; neither is an authorization credential.
 * No automatic repair, deletion, record reuse or execution from readback. */
struct atlas_vfat_intent {
    uint8_t transaction[16],volume_receipt[32];
    char name[13];
    struct atlas_vfat_content_identity old,new_content;
};
/* Distinct no-replace creation profile: absence of the target is NOT
 * represented as an empty old file. The wire has ATVFI2 magic. */
struct atlas_vfat_new_intent {
    uint8_t transaction[16],volume_receipt[32];
    char name[13];
    struct atlas_vfat_content_identity new_content;
};
enum atlas_vfat_intent_code {
    AVI_INTENT_OK,AVI_INTENT_INVALID,AVI_INTENT_BUSY,AVI_INTENT_LOST,
    AVI_INTENT_IO,AVI_INTENT_EXISTS,AVI_INTENT_CORRUPT,AVI_INTENT_MISMATCH,
    AVI_INTENT_UNCERTAIN,AVI_INTENT_NOT_FOUND
};
/* Success only after file and directory fsync, exact independent reopen
 * and a final live guard. A partial/uncertain record is never cleaned up
 * or overwritten; caller must NOT mutate external media on any failure. */
int atlas_vfat_intent_create_guarded(int,atlas_vfat_exchange_guard_fn,void *,const struct atlas_vfat_intent *);
/* Read-only reopening: exact independently expected transaction and
 * volume receipt; no metadata update and zero output on every failure.
 * Does not establish that the earlier filesystem flush reached media. */
int atlas_vfat_intent_read_guarded(int,atlas_vfat_exchange_guard_fn,void *,const uint8_t[16],const uint8_t[32],struct atlas_vfat_intent *);
/* Shared durable storage discipline; creation and replacement readers
 * refuse each other's record profiles and never consume/replay records. */
int atlas_vfat_new_intent_create_guarded(int,atlas_vfat_exchange_guard_fn,void *,const struct atlas_vfat_new_intent *);
int atlas_vfat_new_intent_read_guarded(int,atlas_vfat_exchange_guard_fn,void *,const uint8_t[16],const uint8_t[32],struct atlas_vfat_new_intent *);
/* Diagnostic-only summary for an independently admitted INTERNAL journal
 * directory, including after a changed boot. It intentionally never returns
 * the transaction ID or volume receipt and cannot establish external media
 * identity. Not proof of commit, rollback or permission to replay. All output
 * is zero on failure. No external device, mount or file I/O is performed. */
enum atlas_vfat_intent_profile {AVI_PROFILE_REPLACE=1,AVI_PROFILE_CREATE=2};
struct atlas_vfat_intent_summary {
    uint32_t profile;
    char name[13];
    uint32_t old_size,new_size;
    uint8_t old_digest[32],new_digest[32];
};
int atlas_vfat_intent_summary_guarded(int,atlas_vfat_exchange_guard_fn,void *,struct atlas_vfat_intent_summary *);
#endif
