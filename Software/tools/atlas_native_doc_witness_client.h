#ifndef ATLAS_NATIVE_DOC_WITNESS_CLIENT_H
#define ATLAS_NATIVE_DOC_WITNESS_CLIENT_H
#include "atlas_native_doc_wire.h"
#include "atlas_file_supervisor.h"
/* Private relative ADW1 read-only witness client. The caller supplies
 * authorized ordered full-width access and independently proven current
 * exact ROM/Writer identity, plus the same trusted AFSB transport used
 * by the serialized supervisor. No physical map or guest access here. */
typedef struct {
 void *context;
 int (*read32)(void *,unsigned,uint32_t *);
 int (*write32)(void *,unsigned,uint32_t);
 int (*code_live)(void *,const uint8_t expected_rom[32],const uint8_t expected_writer[32]);
} atlas_doc_witness_io;
typedef struct atlas_doc_witness_client atlas_doc_witness_client;
/* Independent privileged lifecycle witness (source-only contract):
 * read-only actual coordinated reset identity, both hardware drain
 * sides and grant withdrawal. fresh_reset is authoritative proof of
 * nonce-zero reset, not a software flag or guest/ACK observation. R8
 * has no mapped provider for these fields. */
typedef struct {
    uint64_t reset_generation;
    uint8_t host_drained,cpu_drained,withdrawn,fresh_reset;
} atlas_doc_witness_lifetime;
typedef struct {
    void *context;
    int (*observe)(void *,atlas_doc_witness_lifetime *);
} atlas_doc_witness_lifetime_io;
/* One client per pinned ingress and receipt; initialize only after a
 * coordinated witness transport reset. Nonce is never reused or reset
 * by this object; ambiguous access permanently poisons this client.
 * Caller owns transport, privileged I/O and lifetime of callbacks. */
atlas_doc_witness_client *atlas_doc_witness_client_create(const atlas_doc_witness_io *,
 const atlas_sup_transport *,const atlas_fwr_ingress *,const atlas_fwr_receipt *,unsigned poll_limit);
/* Managed client persists across grants in one hardware reset generation
 * and one durable boot. Initial creation must prove fresh coordinated
 * reset and joint drain; rebind requires independently witnessed drain
 * and withdrawal and strictly newer lease, preserving nonce high-water.
 * No caller can reset nonce or revive a poisoned client. */
atlas_doc_witness_client *atlas_doc_witness_client_create_managed(const atlas_doc_witness_io *,
 const atlas_sup_transport *,const atlas_doc_witness_lifetime_io *,const atlas_fwr_ingress *,const atlas_fwr_receipt *,unsigned poll_limit);
int atlas_doc_witness_client_rebind(atlas_doc_witness_client *,const atlas_fwr_ingress *,const atlas_fwr_receipt *);
/* Copy the exact pinned Writer digest for the owning route. */
void atlas_doc_witness_client_writer_digest(uint8_t out[32]);
int atlas_doc_witness_client_provider(atlas_doc_witness_client *,atlas_doc_wire_provider *);
void atlas_doc_witness_client_destroy(atlas_doc_witness_client *);
#endif
