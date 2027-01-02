#ifndef ATLAS_DOCUMENT_CAPTURE_H
#define ATLAS_DOCUMENT_CAPTURE_H
#include "atlas_file_rpc.h"
/* Private, serialized host memory reference. All current identity/receipt
 * arguments MUST be supplied by an independently authenticated live
 * provider, never parsed from guest frames. No MMIO/media authorization.
 * One object belongs to one admitted owner and exact current generation.
 * A mismatched live identity permanently revokes this object. */
typedef struct atlas_doc_capture atlas_doc_capture;
typedef struct { uint64_t snapshot; uint32_t length; uint8_t digest[32]; } atlas_doc_seal;
/* Status-only check using the independent current provider fields.
 * Mismatch retains the existing permanent revoke semantics. */
uint16_t atlas_doc_capture_check_live(atlas_doc_capture *,const atlas_fwr_ingress *,const atlas_fwr_receipt *);
uint16_t atlas_doc_capture_open(const atlas_fwr_ingress *,const atlas_fwr_receipt *,atlas_doc_capture **);
uint16_t atlas_doc_capture_begin(atlas_doc_capture *,const atlas_fwr_ingress *,const atlas_fwr_receipt *,uint32_t length,uint64_t *snapshot);
uint16_t atlas_doc_capture_append(atlas_doc_capture *,const atlas_fwr_ingress *,const atlas_fwr_receipt *,uint64_t snapshot,uint32_t offset,const void *,size_t bytes);
uint16_t atlas_doc_capture_seal(atlas_doc_capture *,const atlas_fwr_ingress *,const atlas_fwr_receipt *,uint64_t snapshot,atlas_doc_seal *);
uint16_t atlas_doc_capture_read(atlas_doc_capture *,const atlas_fwr_ingress *,const atlas_fwr_receipt *,uint64_t snapshot,uint32_t offset,void *,size_t bytes);
uint16_t atlas_doc_capture_release(atlas_doc_capture *,const atlas_fwr_ingress *,const atlas_fwr_receipt *,uint64_t snapshot);
void atlas_doc_capture_revoke(atlas_doc_capture *);
void atlas_doc_capture_close(atlas_doc_capture *);
#endif
