#ifndef ATLAS_FILE_RPC_H
#define ATLAS_FILE_RPC_H

#include <stddef.h>
#include <stdint.h>

enum {
    ATLAS_FWR_REQUEST_BYTES=564, ATLAS_FWR_REPLY_BYTES=124,
    ATLAS_FWR_MAX_FILE=4*1024*1024, ATLAS_FWR_MAX_CHUNK=512,
    ATLAS_FWR_MAX_FILES=256
};
enum atlas_fwr_code {
    FWR_OK, FWR_BAD_FRAME, FWR_STALE_GRANT, FWR_STALE_TRANSACTION,
    FWR_STALE_GENERATION, FWR_BUSY, FWR_BAD_OWNER, FWR_BAD_RECEIPT,
    FWR_BAD_NAME, FWR_BAD_LENGTH, FWR_BAD_DIGEST, FWR_BAD_REPLACE,
    FWR_EXISTS, FWR_BAD_OFFSET, FWR_BAD_CHUNK, FWR_INCOMPLETE,
    FWR_TERMINAL, FWR_EXPIRED, FWR_UNCERTAIN, FWR_MANUAL_RECONCILIATION_REQUIRED,
    FWR_NO_UNCERTAIN, FWR_IN_PROGRESS, FWR_ID_EXHAUSTED, FWR_CLOCK_FAULT,
    FWR_DIGEST_MISMATCH, FWR_BLOCKED_WRITE, FWR_BLOCKED_READ, FWR_VERIFY_MISMATCH,
    FWR_WRITE_IO, FWR_READ_IO, FWR_ABORTED, FWR_BACKEND_FAILURE,
    FWR_BACKEND_OUTCOME_INVALID, FWR_COMMIT_STARTED, FWR_ALLOC, FWR_RECONCILED,
    FWR_HASH_FAULT, FWR_ACCESS, FWR_NO_SPACE, FWR_WRITE_PROTECTED,
    FWR_IMAGE_LOCKED, FWR_INVALID_IMAGE, FWR_INVALID_MARKER,
    FWR_INVALID_REQUEST, FWR_GENERATION_EXHAUSTED, FWR_INPUT, FWR_INVALID,
    FWR_IO, FWR_READ_TIMEOUT, FWR_WRITE_TIMEOUT
};
enum atlas_fwr_outcome {
    FWR_NONE, FWR_COMMITTED, FWR_UNCHANGED, FWR_UNKNOWN,
    FWR_PROPOSED_VISIBLE, FWR_PRIOR_VISIBLE, FWR_OTHER_GENERATION
};
enum atlas_fwr_phase {
    FWR_PHASE_NONE,
    FWR_PHASE_LOCK,
    FWR_PHASE_READ_CURRENT,
    FWR_PHASE_PREFLIGHT,
    FWR_PHASE_IMAGE_WRITE,
    FWR_PHASE_IMAGE_SYNCED,
    FWR_PHASE_IMAGE_READBACK,
    FWR_PHASE_IMAGE_SEAL,
    FWR_PHASE_IMAGE_VERIFIED,
    FWR_PHASE_GENERATION_LINKED,
    FWR_PHASE_GENERATION_DIR_SYNCED,
    FWR_PHASE_GENERATION_REOPEN,
    FWR_PHASE_POINTER_WRITE,
    FWR_PHASE_POINTER_SYNCED,
    FWR_PHASE_POINTER_READBACK,
    FWR_PHASE_POINTER_VERIFIED,
    FWR_PHASE_BEFORE_COMMIT,
    FWR_PHASE_PRIOR_RECHECK,
    FWR_PHASE_GENERATION_PRECOMMIT_RECHECK,
    FWR_PHASE_POINTER_COMMIT,
    FWR_PHASE_POINTER_REPLACED,
    FWR_PHASE_POINTER_DIR_SYNCED,
    FWR_PHASE_BEFORE_FINAL_READ,
    FWR_PHASE_RETAINED_RECEIPT,
    FWR_PHASE_READ_RETAINED,
    FWR_PHASE_REQUEST,
    FWR_PHASE_PREPARE
};
/* Host-only typed values. Native struct layout is never a wire ABI. */
typedef struct {
    uint64_t generation;
    uint32_t sectors;
    char image_name[58];
    uint8_t digest[32];
} atlas_fwr_receipt;
typedef struct { uint16_t count; char names[ATLAS_FWR_MAX_FILES][17]; atlas_fwr_receipt observed; } atlas_fwr_catalog;
typedef struct {
    uint16_t code;
    uint8_t outcome, phase, attempts, reserved;
    uint16_t os_errno;
    uint32_t lba; /* UINT32_MAX means absent */
    char affected[17];
    atlas_fwr_receipt receipt;
} atlas_fwr_result;
/* A trusted, independently authenticated transport supplies these fields.
 * Never construct this struct by decoding the untrusted guest packet. */
typedef struct { uint64_t boot, lease; uint16_t owner; } atlas_fwr_ingress;
typedef struct {
    void *context;
    /* Verify exact current receipt and return independently observed receipt
     * with its immutable bounded catalog; C compares exact identities. */
    uint16_t (*admit)(void *,const atlas_fwr_receipt *,atlas_fwr_catalog *);
    /* Serialize actual one-shot durable update. 0 => complete typed result;
     * nonzero => completion unknown. Callbacks must not re-enter server. */
    int (*save)(void *,const atlas_fwr_receipt *,const char *,int,const uint8_t *,uint32_t,atlas_fwr_result *);
    /* Verified read-only current receipt; never performs a write. */
    int (*inspect)(void *,atlas_fwr_result *);
} atlas_fwr_backend;
typedef struct atlas_fwr atlas_fwr;
atlas_fwr *atlas_fwr_create(const atlas_fwr_backend *,uint64_t boot,uint32_t idle_ms);
/* Only trusted shutdown, after preserving unresolved evidence externally.
 * This module has no durable epoch ledger. Never invoked by guest code. */
void atlas_fwr_destroy(atlas_fwr *);
uint16_t atlas_fwr_bind(atlas_fwr *,const atlas_fwr_ingress *,const atlas_fwr_receipt *,uint64_t now_ms,uint32_t *epoch);
/* Full logical frame, privately captured by the transport. An undersized
 * output buffer yields -1 without mutation; with sufficient output, all
 * guest faults are encoded in a canonical CRC-protected reply, return 0. */
int atlas_fwr_exchange(atlas_fwr *,const atlas_fwr_ingress *,uint64_t now_ms,const void *,size_t,void *,size_t);
/* Trusted control outside guest wire commands. */
uint16_t atlas_fwr_revoke(atlas_fwr *,const atlas_fwr_ingress *);
uint16_t atlas_fwr_expire(atlas_fwr *,uint64_t now_ms);
int atlas_fwr_reconcile(atlas_fwr *,void *,size_t);
/* Trusted read-only route admission: no live staged/terminal file. */
int atlas_fwr_capture_idle(atlas_fwr *,const atlas_fwr_ingress *);
#endif
