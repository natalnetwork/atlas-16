#ifndef ATLAS_NATIVE_DOC_INGEST_H
#define ATLAS_NATIVE_DOC_INGEST_H
#include "atlas_document_capture.h"
/* Private trusted-provider contract, not a wire ABI or physical mapping.
 * inspect must observe the actual independently authenticated current
 * boot/lease/owner/receipt and exact verified executable identity; the
 * source marker/version/lock must come from an exclusive native save
 * lifetime. No guest can supply this record or callback. */
typedef struct {
    atlas_fwr_ingress ingress;
    atlas_fwr_receipt receipt;
    uint8_t writer_digest[32];
    uint32_t version;
    uint16_t active_mode,active_bank,marker,frozen,exclusive,scrubbed;
    uint16_t owner,mode,bank,length;
} atlas_native_doc_record;
typedef struct {
    void *context;
    int (*inspect)(void *,atlas_native_doc_record *);
    /* Exactly two 256-word reads at offsets 0,256 in the fixed protected
       snapshot slot; offset is not a guest/physical address. */
    int (*read_words)(void *,uint32_t,uint16_t,uint16_t,uint16_t *);
    /* Owner/version-bound release with zero scrub before marker clear.
       A subsequent independent inspect must confirm it. */
    int (*release)(void *,uint32_t);
} atlas_native_doc_provider;
typedef struct atlas_native_doc_ingest atlas_native_doc_ingest;
uint16_t atlas_native_doc_ingest_open(const atlas_fwr_ingress *,const atlas_fwr_receipt *,const uint8_t expected_writer[32],const atlas_native_doc_provider *,atlas_native_doc_ingest **);
/* Returns detached private sealed capture on success only. Source slot
 * is released, but host data is immutable and bound to original receipt.
 * Must not recreate a session to bypass native high-water; provider owns
 * nonwrapping version lifetime across all sessions in a boot/owner. */
uint16_t atlas_native_doc_ingest_take(atlas_native_doc_ingest *,atlas_doc_capture **,atlas_doc_seal *,uint32_t *version);
void atlas_native_doc_ingest_close(atlas_native_doc_ingest *);
#endif
