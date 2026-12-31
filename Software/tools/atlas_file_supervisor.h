#ifndef ATLAS_FILE_SUPERVISOR_H
#define ATLAS_FILE_SUPERVISOR_H
#include "atlas_file_durable.h"
/* Host-only, synchronous trusted transport boundary. No guest-callable
 * entry, device mappings, paths or implied physical CDC qualification.
 * A production adapter must serialize each command, return a coherent
 * accepted-edge snapshot, bound its waits and independently prove drain.
 * In particular, quiescent is NOT the guest's ACK or an arbitrary flag. */
enum atlas_sup_action {
    SUP_SNAPSHOT, SUP_ARM, SUP_CLAIM, SUP_READ, SUP_RESPONSE_BEGIN,
    SUP_WRITE, SUP_PUBLISH, SUP_REVOKE
};
enum atlas_sup_phase {
    SUP_IDLE, SUP_FILL, SUP_QUEUED, SUP_CLAIMED, SUP_RESPONSE,
    SUP_READY, SUP_FENCED
};
enum atlas_sup_code {
    SUP_OK, SUP_WAIT, SUP_DENIED, SUP_FAULT, SUP_NEEDS_RECOVERY,
    SUP_RESTART, SUP_INVALID
};
typedef struct {
    atlas_fwr_ingress tag;
    uint32_t id;
    uint16_t cpu_words,host_words,word;
    uint8_t phase,armed,request,read_valid,rejected,quiescent;
} atlas_sup_status;
typedef struct {
    void *context;
    /* 0 => coherent snapshot/result; any other value is ambiguous
     * transport loss, never retry a command. ARM is issued only after
     * durable admission and verified drain. Only the trusted adapter
     * may assert recovery. REVOKE is out-of-band and dominates guest. */
    int (*step)(void *,unsigned,const atlas_fwr_ingress *,uint32_t,
                uint16_t,atlas_sup_status *);
    /* Verify live independently authenticated boot/lease/owner and
     * exact original mount witness. 1 = live, all other values deny.
     * Witness is the admitted prior, not an echo from the file frame. */
    int (*live)(void *,const atlas_fwr_ingress *,const atlas_fwr_receipt *);
} atlas_sup_transport;
/* Optional bounded whole-frame implementation. A capture must return
 * the actual final coherent CLAIMED/282-word state, not synthetic
 * per-word snapshots; publish returns actual accepted READY/62-word
 * state before guest consumption. On uncertainty return nonzero;
 * supervisor revokes, never retries a storage mutation. */
typedef struct {
    void *context;
    int (*capture)(void *,const atlas_fwr_ingress *,uint32_t,
                   uint8_t input[ATLAS_FWR_REQUEST_BYTES],atlas_sup_status *);
    int (*publish)(void *,const atlas_fwr_ingress *,uint32_t,
                   const uint8_t output[ATLAS_FWR_REPLY_BYTES],atlas_sup_status *);
} atlas_sup_bulk;
typedef struct atlas_sup atlas_sup;
/* Optional distinct ADC1 capture-only route. The owner pins an independent
 * native scope witness; this callback is not the durable FWR backend and
 * can never receive AFW1 requests. All fields are trusted host API only. */
typedef struct {
    void *context;
    int (*bind)(void *,const atlas_fwr_ingress *,const atlas_fwr_receipt *,uint32_t);
    int (*exchange)(void *,const uint8_t input[ATLAS_FWR_REQUEST_BYTES],uint8_t output[ATLAS_FWR_REPLY_BYTES]);
    int (*idle)(void *);
    int (*release_reply)(void *);
    void (*revoke)(void *);
    /* After exact transport delivery has been independently checked,
     * consume the sole native sealed capture. Must NOT reenter supervisor.
     * On success writes <=1024 bytes and exact capture SHA256/length. */
    uint16_t (*consume)(void *,uint8_t bytes[1024],uint32_t *,uint8_t digest[32]);
} atlas_sup_doc_route;
/* Attach once before active transport. No ordinary FWR behavior change
 * when omitted. Caller keeps the route alive until supervisor destroy. */
int atlas_sup_set_doc_route(atlas_sup *,const atlas_sup_doc_route *);
/* Pinned privileged post-AFSB-drain gate for other independent ports.
 * Must not reenter supervisor. Exactly 1 permits journal reconciliation
 * or release; any other value retains the journal, fences the owner. */
int atlas_sup_set_finish_gate(atlas_sup *,void *,int (*)(void *));
/* Exact actual transport idle/readback after release reply, independently
 * required before the route may hand out sealed bytes. */
int atlas_sup_doc_delivery_idle(atlas_sup *);
/* Internal trusted request; supplies only destination and replace policy.
 * Context must match the attached route. The supervisor itself observes
 * delivery and invokes its pinned consume callback, never accepts bytes
 * from the caller. Uses existing durable FWR, not a second store. */
uint16_t atlas_sup_doc_save(atlas_sup *,void *route_context,const char *name,int replace,
    uint64_t now_ms,atlas_fwr_result *);
/* Externally opened exclusive journal and dedicated regular-image
 * backend remain owned by caller. Only one supervisor per journal boot.
 * All API calls on a single trusted serialized service thread;
 * callbacks must not reenter. Opening does not arm a transport. */
atlas_sup *atlas_sup_create(atlas_journal *,const atlas_durable_backend *,
                            const atlas_sup_transport *,uint32_t idle_ms);
atlas_sup *atlas_sup_create_bulk(atlas_journal *,const atlas_durable_backend *,
                                 const atlas_sup_transport *,const atlas_sup_bulk *,uint32_t idle_ms);
void atlas_sup_destroy(atlas_sup *);
int atlas_sup_bind(atlas_sup *,const atlas_fwr_ingress *,const atlas_fwr_receipt *,
                   uint64_t now_ms,uint32_t *epoch,uint16_t *fwr_code);
int atlas_sup_pump(atlas_sup *,uint64_t now_ms);
int atlas_sup_recover(atlas_sup *,uint8_t *classification,atlas_fwr_receipt *observed);
/* Actual revoke + separate drain/readback; pending journal requires
 * explicit read-only recover before finish. Never supplied by guest.
 * Required at startup even if journal is clear. */
int atlas_sup_finish(atlas_sup *);
/* Freeze trusted operations and capture exact consumed native IDLE
 * before independent grant withdrawal can fence the mailbox. This is
 * not drain proof or permission to clear durable evidence. Finish
 * must still independently revoke and prove all configured drains. */
int atlas_sup_prepare_finish(atlas_sup *);
/* Trusted outer withdrawal without durable release. Use on an ambiguous
 * independent grant/drain; only later actual finish/recovery may clear. */
int atlas_sup_withdraw(atlas_sup *);
#endif
