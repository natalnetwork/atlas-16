#ifndef ATLAS_NATIVE_DOC_WIRE_H
#define ATLAS_NATIVE_DOC_WIRE_H
#include "atlas_native_doc_ingest.h"
/* Private capture-only protocol carried in the existing AFSB whole
 * frame sizes (564/124). Distinct magic and role, NEVER an AFW opcode.
 * A real provider must independently witness exact authenticated ROM,
 * native PC/role, boot/lease/owner, version and protected slot lifetime.
 * No physical register mapping or direct CPU-local RAM access here. */
enum atlas_doc_wire_scope { DOC_WIRE_NONE,DOC_WIRE_CAPTURE,DOC_WIRE_RELEASE,DOC_WIRE_DELIVERED,DOC_WIRE_DRAINING };
enum atlas_doc_wire_phase { DOC_WIRE_EMPTY,DOC_WIRE_HALF,DOC_WIRE_SEALED,DOC_WIRE_RELEASE_REPLY,DOC_WIRE_REVOKED };
typedef struct {
    atlas_native_doc_record record;
    uint8_t scope;
} atlas_doc_wire_observed;
typedef struct {
    void *context;
    int (*observe)(void *,atlas_doc_wire_observed *);
} atlas_doc_wire_provider;
typedef struct atlas_doc_wire atlas_doc_wire;
uint16_t atlas_doc_wire_open(const atlas_fwr_ingress *,const atlas_fwr_receipt *,uint32_t epoch,const uint8_t expected_writer[32],const atlas_doc_wire_provider *,atlas_doc_wire **);
/* Strict capture-only exchange. 0 => complete canonical ADR1 response;
 * nonzero => fail closed/revoke, leave response untouched, no replay.
 * No file operation and no native release side effect. */
int atlas_doc_wire_exchange(atlas_doc_wire *,const void *,size_t,void *,size_t);
/* Sealed bytes become available ONLY after independently observed exact
 * native release response delivery and source scrub; not after forming
 * a reply. All calls single serialized trusted thread; no reentrancy. */
uint16_t atlas_doc_wire_take(atlas_doc_wire *,atlas_doc_capture **,atlas_doc_seal *,uint32_t *);
int atlas_doc_wire_phase_get(const atlas_doc_wire *);
void atlas_doc_wire_revoke(atlas_doc_wire *);
void atlas_doc_wire_close(atlas_doc_wire *);
#endif
