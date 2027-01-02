#ifndef ATLAS_APP_STATE_CAPTURE_H
#define ATLAS_APP_STATE_CAPTURE_H
#include "atlas_document_capture.h"
#include "atlas_app_state_codec.h"

typedef struct {
    uint16_t code;
    uint8_t codec_status,kind;
    atlas_doc_seal seal;
} atlas_app_capture_result;

/* Typed host-only adapter to an existing admitted document capture.
 * The independent authority provider must establish CURRENT ingress,
 * generation receipt, exact executable and coherent committed state.
 * This routine does not acquire, authenticate or read native state,
 * permit MMIO, return raw words or perform file operations.
 *
 * Serialized call; input buffers immutable for call duration. Validate
 * current scope before processing model, with the same sticky revoke
 * on mismatch as generic capture. On model refusal no ticket is
 * issued. On busy the existing snapshot is untouched. Only success
 * returns a typed kind and seal of validated canonical bytes; reader
 * and release use the original capture lifetime checks.
 */
atlas_app_capture_result atlas_app_state_capture_seal(atlas_doc_capture *,
    const atlas_fwr_ingress *,const atlas_fwr_receipt *,
    const void *,size_t,const void *,size_t);
#endif
