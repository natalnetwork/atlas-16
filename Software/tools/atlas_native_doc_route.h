#ifndef ATLAS_NATIVE_DOC_ROUTE_H
#define ATLAS_NATIVE_DOC_ROUTE_H
#include "atlas_native_doc_wire.h"
#include "atlas_file_supervisor.h"
/* Host-only adapter. One serialized service thread; no physical access.
 * Route owned by caller, remains alive until supervisor destroyed. */
typedef struct atlas_native_doc_route atlas_native_doc_route;
atlas_native_doc_route *atlas_native_doc_route_create(const uint8_t expected_writer[32],const atlas_doc_wire_provider *);
int atlas_native_doc_route_attach(atlas_native_doc_route *,atlas_sup *);
uint16_t atlas_native_doc_route_take(atlas_native_doc_route *,atlas_doc_capture **,atlas_doc_seal *,uint32_t *);
/* Trusted host-selected filename and replace policy, never guest MMIO.
 * Requires exact native delivery (not just release ACK). The detached
 * capture is consumed once a save is attempted. Durable completion or
 * failure is witnessed; UNKNOWN must never be automatically replayed. */
uint16_t atlas_native_doc_route_save(atlas_native_doc_route *,const char *name,int replace,uint64_t now_ms,atlas_fwr_result *);
/* Opt-in job-only route: enable before attach, no mixed legacy/guest AFW.
 * Trusted control supplies exact grant, prior, epoch, native version and
 * destination before capture. The monotonically increasing request ID
 * is scoped to the lifetime of this route (not a durable boot ledger). */
typedef struct {
    uint64_t id;
    atlas_fwr_ingress ingress;
    atlas_fwr_receipt prior;
    uint32_t epoch,version;
    char name[17];
    uint8_t replace;
    atlas_fwr_result result;
} atlas_doc_job_result;
int atlas_native_doc_route_enable_jobs(atlas_native_doc_route *);
/* Trusted outer owner may pin its own complete finish operation before
 * attach. This is not a guest flag; only the outer owner can perform
 * its additional independent grant/IO/journal drain checks. */
int atlas_native_doc_route_enable_jobs_with_finish(atlas_native_doc_route *,void *context,int (*finish)(void *));
int atlas_native_doc_job_pending(const atlas_native_doc_route *);
int atlas_native_doc_job_terminal(const atlas_native_doc_route *);
uint16_t atlas_native_doc_job_select(atlas_native_doc_route *,uint64_t id,const atlas_fwr_ingress *,
    const atlas_fwr_receipt *,uint32_t epoch,uint32_t version,const char *,int replace);
/* May poll INCOMPLETE (no durable attempt). All terminal results retained;
 * neither a repeated run nor a different ID can replay a write. */
uint16_t atlas_native_doc_job_run(atlas_native_doc_route *,uint64_t id,uint64_t now_ms);
/* Read-only result retrieval. The original outcome (even UNKNOWN) is not
 * rewritten by recovery. No result is delivered for a mismatched ID. */
uint16_t atlas_native_doc_job_result(atlas_native_doc_route *,uint64_t id,atlas_doc_job_result *);
/* Exact terminal acknowledgement may clear only after supervisor finish
 * proves independent drain and journal resolution. Recovery is separate. */
int atlas_native_doc_job_ack(atlas_native_doc_route *,uint64_t id);
void atlas_native_doc_route_destroy(atlas_native_doc_route *);
#endif
