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
/* One client per pinned ingress and receipt; initialize only after a
 * coordinated witness transport reset. Nonce is never reused or reset
 * by this object; ambiguous access permanently poisons this client.
 * Caller owns transport, privileged I/O and lifetime of callbacks. */
atlas_doc_witness_client *atlas_doc_witness_client_create(const atlas_doc_witness_io *,
 const atlas_sup_transport *,const atlas_fwr_ingress *,const atlas_fwr_receipt *,unsigned poll_limit);
int atlas_doc_witness_client_provider(atlas_doc_witness_client *,atlas_doc_wire_provider *);
void atlas_doc_witness_client_destroy(atlas_doc_witness_client *);
#endif
