#ifndef ATLAS_FILE_DURABLE_H
#define ATLAS_FILE_DURABLE_H
#include "atlas_file_journal.h"
/* DOS2i host-only adapter. Caller owns the already-open durable journal
 * and its dedicated storage configuration. No guest filesystem path,
 * physical device, MMIO or default trust. All inputs to BIND and
 * finish/revoke come from an independently trusted transport manager. */
typedef int (*atlas_durable_propose)(void *,const atlas_fwr_receipt *);
typedef struct {
    void *context;
    uint16_t (*admit)(void *,const atlas_fwr_receipt *,atlas_fwr_catalog *);
    /* The trusted backend must register the exact verified staged
     * receipt via proposal callback BEFORE making a new generation
     * current. Do not retain/reenter the sink after save returns.
     * The callback returns AJ_OK only after durable verification;
     * on any nonzero code the backing callback MUST NOT replace CURRENT.
     * No-op (same prior receipt) needs no proposal/publication. */
    int (*save)(void *,const atlas_fwr_receipt *,const char *,int,const uint8_t *,uint32_t,
                atlas_durable_propose,void *,atlas_fwr_result *);
    int (*inspect)(void *,atlas_fwr_result *);
} atlas_durable_backend;
typedef struct atlas_durable atlas_durable;
atlas_durable *atlas_durable_create(atlas_journal *,const atlas_durable_backend *,uint32_t idle_ms);
void atlas_durable_destroy(atlas_durable *);
uint16_t atlas_durable_bind(atlas_durable *,const atlas_fwr_ingress *,const atlas_fwr_receipt *,uint64_t now_ms,uint32_t *epoch);
int atlas_durable_exchange(atlas_durable *,const atlas_fwr_ingress *,uint64_t now_ms,const void *,size_t,void *,size_t);
/* Immediate trusted withdrawal. Does not release pending journal evidence. */
int atlas_durable_revoke(atlas_durable *,const atlas_fwr_ingress *);
/* Actual trusted read-only observation, persisted prior/proposed match;
 * unknown/other remains fenced. No write operation or replay. */
int atlas_durable_recover(atlas_durable *,uint8_t *classification,atlas_fwr_receipt *observed);
/* Only after separately verified transport drain/withdrawal. Null
 * ingress is valid only on recovered startup with no active bind.
 * It must never be driven by a guest RELEASE or guest flag alone. */
int atlas_durable_finish(atlas_durable *,const atlas_fwr_ingress *,int drained);
int atlas_durable_restart_required(atlas_durable *);
/* No active FWR stage or unresolved durable journal; trusted route check only. */
int atlas_durable_capture_idle(atlas_durable *,const atlas_fwr_ingress *);
#endif
