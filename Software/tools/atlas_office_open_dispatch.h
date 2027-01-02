#ifndef ATLAS_OFFICE_OPEN_DISPATCH_H
#define ATLAS_OFFICE_OPEN_DISPATCH_H
#include "atlas_native_office_dialog_choice.h"
#include "atlas_office_open_route.h"
/* Source-only trusted serialized controller, no guest-callable entry.
 * The observer independently qualifies exact ADPH1, original completed
 * notice/ticket, rearm, active app and live separately bound grant.
 * It must not simply echo the proposal or caller data. */
typedef struct {
    atlas_office_intent_notice notice;
    uint32_t ticket;
    atlas_fwr_ingress ingress;
    atlas_fwr_receipt receipt;
    uint32_t epoch,version;
    uint16_t session,freeze;
    uint8_t clean,result_closed,rearmed,notice_pending,grant_live;
} atlas_office_open_dispatch_context;
typedef struct {
    void *context;
    /* 1 coherent post-rearm proof; 0 independently known not ready;
     * other values ambiguous. No side effect or callback recursion. */
    int (*observe)(void *,const uint8_t rom_sha256[32],atlas_office_open_dispatch_context *);
    /* Withdraw separately bound grant on ambiguity/failed launch. */
    void (*revoke)(void *);
} atlas_office_open_dispatch_io;
typedef struct atlas_office_open_dispatch atlas_office_open_dispatch;
/* Borrow existing choice binder and OPEN route; caller owns lifetimes. */
atlas_office_open_dispatch *atlas_office_open_dispatch_create(atlas_office_dialog_choice *,atlas_office_open_route *,const atlas_office_open_dispatch_io *);
atlas_office_open_dispatch *atlas_office_open_dispatch_create_aon1_fixture(atlas_office_dialog_choice *,atlas_office_open_route *,const atlas_office_open_dispatch_io *);
/* Consumes binder result internally; no externally supplied name/plan. */
uint16_t atlas_office_open_dispatch_resolve(atlas_office_open_dispatch *,uint32_t serial,uint32_t ticket);
/* After independent proof only, spend retained plan and select actual
 * existing OPEN job. ID derived from exact serial:ticket. */
uint16_t atlas_office_open_dispatch_launch(atlas_office_open_dispatch *,uint32_t serial,uint32_t ticket,uint64_t *job_id);
/* Fixed AON1 fixture only: atomic selection plus the actual twice-
 * observed typed offer. Both outputs are zero on failure. Not a
 * storage grant or a native guest API. */
uint16_t atlas_office_open_dispatch_launch_offer_aon1_fixture(atlas_office_open_dispatch *,uint32_t serial,uint32_t ticket,
    uint64_t *job_id,atlas_office_open_dispatch_context *offer);
/* AOG1 source-only relative bus, not physical MMIO. The dispatcher
 * itself selects and exports the exact job; callers cannot supply words.
 * A failed/ambiguous post-selection transport revokes the grant and
 * returns a zero job ID. Its terminal job is independently identifiable
 * by the original (serial << 32) | ticket for cleanup; never retry. */
typedef struct {
    void *context;
    int (*read32)(void *,unsigned,uint32_t *);
    int (*write32)(void *,unsigned,uint32_t);
} atlas_office_open_offer_io;
uint16_t atlas_office_open_dispatch_launch_window_aon1_fixture(atlas_office_open_dispatch *,uint32_t serial,uint32_t ticket,
    const atlas_office_open_offer_io *,unsigned poll_limit,uint64_t *job_id);
void atlas_office_open_dispatch_destroy(atlas_office_open_dispatch *);
#endif
