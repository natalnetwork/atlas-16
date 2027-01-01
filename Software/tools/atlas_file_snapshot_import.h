#ifndef ATLAS_FILE_SNAPSHOT_IMPORT_H
#define ATLAS_FILE_SNAPSHOT_IMPORT_H
#include "atlas_file_durable.h"
/* Host-only explicit creation from an independently captured snapshot.
 * Requires the already-bound, independently authenticated private
 * durable service. Caller serializes the whole operation over that
 * ingress. Never binds, releases, remounts or writes raw media. */
enum atlas_snapshot_import_code {
    ASI_COMMITTED, ASI_INVALID, ASI_SOURCE_DIGEST, ASI_REJECTED,
    ASI_STAGE_STOPPED, ASI_UNCHANGED, ASI_UNCERTAIN, ASI_ENTROPY_UNAVAILABLE
};
struct atlas_snapshot_import_result {
    int code;
    uint32_t frames;
    uint8_t last_reply[ATLAS_FWR_REPLY_BYTES];
};
/* Create only, no overwrite. A local copy of the input is hashed before
 * BEGIN; each existing AFW1 request is emitted exactly once. COMMIT is
 * never replayed, and terminal or unresolved evidence remains with
 * the caller's existing supervised finish/recovery flow. No new epoch
 * or physical owner is minted. Uses the caller's same CLOCK_MONOTONIC
 * milliseconds clock domain. */
int atlas_file_snapshot_import(atlas_durable *,const atlas_fwr_ingress *,uint32_t epoch,
    const char *name,const void *,size_t,const uint8_t digest[32],
    struct atlas_snapshot_import_result *);
const char *atlas_file_snapshot_import_description(int);
#endif
