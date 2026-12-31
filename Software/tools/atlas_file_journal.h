#ifndef ATLAS_FILE_JOURNAL_H
#define ATLAS_FILE_JOURNAL_H
#include "atlas_file_rpc.h"
/* Host-only durable admission ledger. No guest path, media device,
 * MMIO, implicit recovery, or permission to write real SD/FAT32.
 * Dedicated private (0700) Linux local POSIX directory and exclusive
 * lifetime lock; caller serializes access, including callbacks. */
enum atlas_journal_code {
    AJ_OK, AJ_INVALID, AJ_BUSY, AJ_IO, AJ_CORRUPT, AJ_EXHAUSTED,
    AJ_FENCE, AJ_STALE, AJ_MANUAL
};
enum atlas_journal_phase { AJ_CLEAR, AJ_PENDING, AJ_RESOLVED };
enum atlas_journal_observation { AJ_NONE, AJ_PRIOR, AJ_PROPOSED, AJ_OTHER };
enum atlas_journal_operation { AJ_BOOT=1, AJ_BEGIN, AJ_NOTE, AJ_RECONCILE, AJ_RELEASE, AJ_BOARD_RESET };
enum atlas_journal_checkpoint {
    AJ_TEMP_OPEN=1, AJ_TEMP_WRITTEN, AJ_TEMP_SYNCED, AJ_TEMP_VERIFIED,
    AJ_PRIOR_RECHECKED, AJ_REPLACED, AJ_DIRECTORY_VERIFIED
};
/* Optional instrumentation, only for controlled fault-injection tests.
 * Nonzero simulates a failed operation; never supplies authority. */
typedef int (*atlas_journal_hook)(void *,unsigned,unsigned);
typedef struct {
    uint64_t boot,serial,origin_boot,lease;
    uint16_t owner;
    uint8_t phase,outcome,replace;
    uint32_t length;
    char name[17];
    uint8_t digest[32];
    atlas_fwr_receipt prior,proposed,observed;
} atlas_journal_snapshot;
typedef struct atlas_journal atlas_journal;
/* create=1 only for a newly allocated empty private directory; never
 * repair/initialize a missing or corrupt marker on an existing store.
 * A successful open durably increments the boot epoch even when fenced. */
int atlas_journal_open(const char *trusted_directory,int create,atlas_journal_hook,void *,atlas_journal **);
/* Privileged path-free entry. The root FD is independently reopened
 * relative to itself and must be accepted by the exact-FD guard.
 * A failed guard fences the existing journal. Guard lifetime exceeds j. */
typedef int (*atlas_journal_guard)(void *,int root_fd);
int atlas_journal_open_guarded(int root_fd,int create,atlas_journal_hook,void *,
    atlas_journal_guard,void *,atlas_journal **);
void atlas_journal_close(atlas_journal *);
int atlas_journal_state(const atlas_journal *,atlas_journal_snapshot *);
/* A volatile RPC controller may be created at most once per opened
 * journal boot, even after destruction. Reopen for a new epoch. */
int atlas_journal_claim_service(atlas_journal *);
/* Optional board reset sidecar, bound under this journal's existing
 * exclusive lifetime lock to its actual durable boot. The callback
 * must be an independently protected platform provider, not a guest,
 * a caller-staged number, or an AFSM bit alone. A nonzero event is a
 * reset counter scoped to the current independently observed kernel
 * boot and exclusive platform configuration lifetime. */
typedef struct {
    uint64_t event;
    uint8_t kernel_boot[16],bitstream[32],qsys_map[32],exclusive_session[16];
} atlas_board_reset_receipt;
/* require_fresh=1 requires a newly observed coordinated reset, actual
 * AFSM v3 freshness/withdrawal/drain and protected exclusive lifecycle.
 * require_fresh=0 rechecks the SAME platform event/session after owner
 * admission; freshness need not stay true. 0 indicates verified receipt. */
typedef int (*atlas_board_reset_observe)(void *,int require_fresh,atlas_board_reset_receipt *);
/* Provision only with create=1 in a fresh boot-1 empty-intent journal.
 * Existing missing/corrupt or uncertain sidecars are never silently
 * initialized/repaired. No media/device/reset operation is performed.
 * Once bound, all journal liveness checks revalidate the same receipt
 * and on-disk binding; loss is sticky. Provider lifetime exceeds j. */
int atlas_journal_bind_board_reset(atlas_journal *,int create,
    const uint8_t expected_bitstream[32],const uint8_t expected_qsys_map[32],
    atlas_board_reset_observe,void *,uint64_t *generation);
int atlas_journal_board_reset_state(const atlas_journal *,uint64_t *generation);
/* Persist intent BEFORE calling the backing storage operation. Ingress
 * is independently qualified and MUST match the current durable boot. */
int atlas_journal_begin(atlas_journal *,const atlas_fwr_ingress *,const atlas_fwr_receipt *prior,
    const char *name,int replace,uint32_t length,const uint8_t digest[32],uint64_t *serial);
/* Exact independently generated next (or unchanged/no-op) image receipt.
 * It must be recorded before pointer replacement by a future backend
 * where possible; an unknown candidate cannot be invented later. */
int atlas_journal_note(atlas_journal *,uint64_t serial,const atlas_fwr_receipt *proposed);
/* Only independently verified, read-only current receipt. Other
 * generation leaves pending evidence intact, no automatic re-execution. */
int atlas_journal_reconcile(atlas_journal *,uint64_t serial,const atlas_fwr_receipt *observed,uint8_t *classification);
/* Host-only release after all transports drained and independently
 * observed receipt still equals the retained resolution. Never release
 * pending/other, never autoadmit. A fresh service bind is separate. */
int atlas_journal_release(atlas_journal *,uint64_t serial,const atlas_fwr_receipt *observed,int drained);
#endif
