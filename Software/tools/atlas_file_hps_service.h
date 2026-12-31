#ifndef ATLAS_FILE_HPS_SERVICE_H
#define ATLAS_FILE_HPS_SERVICE_H
#include "atlas_file_hps_grant.h"
#include "atlas_native_doc_route.h"
#include "atlas_native_doc_witness_client.h"
/* Privileged, serialized Linux regular-image service. Owns both pinned
 * directory witnesses, journal, guarded store and transport lifetimes.
 * Caller owns ordered relative IO callbacks and supplies independently
 * authenticated board ingress. No paths or identity are guest-controlled.
 * No physical MMIO, mount, eject, block-device or FAT32 operation here. */
typedef struct atlas_file_hps_service atlas_file_hps_service;
typedef struct {
    const char *journal_path,*volume_path;
    int create_journal; /* only explicit first use of empty internal dir */
    unsigned retries,poll_limit;
    uint32_t idle_ms;
    atlas_file_hps_io afsb,afge;
} atlas_file_hps_service_config;
int atlas_file_hps_service_open(const atlas_file_hps_service_config *,atlas_file_hps_service **);
/* Managed host profile: direct caller-supplied ingress bind is disabled.
 * The actual durable journal boot and locally consumed monotonic owner
 * lease are the only proposal source. The external independent board
 * provider must still establish/read back that exact owner and receipt;
 * this interface is NOT physical MMIO or permission to write one. */
typedef struct atlas_file_hps_owner_plan atlas_file_hps_owner_plan;
int atlas_file_hps_service_open_managed(const atlas_file_hps_service_config *,atlas_file_hps_service **);
/* Opt-in managed document-only service, source-only. The independently
 * authenticated native provider and exact Writer digest are pinned by
 * trusted host setup (not a guest frame). This API does not map ADW1 or
 * confer authority to program hardware, access real media or reset it. */
int atlas_file_hps_service_open_managed_doc(const atlas_file_hps_service_config *,const uint8_t writer[32],
    const atlas_doc_wire_provider *,atlas_file_hps_service **);
/* Service-owned exact ADW1 provider; no caller-supplied native sample.
 * The privileged lifetime callback must prove the same coordinated
 * reset generation, both ADW1 drain sides, and withdrawal. No physical
 * driver or new board mapping is provided by this source-only profile. */
int atlas_file_hps_service_open_managed_doc_adw1(const atlas_file_hps_service_config *,
    const atlas_doc_witness_io *,const atlas_doc_witness_lifetime_io *,atlas_file_hps_service **);
/* Additional opt-in durable board reset binding. The service remains
 * unadmitted until the checked life provider and actual journal boot
 * have been bound. The legacy fixture/profile remains unchanged. */
int atlas_file_hps_service_open_managed_doc_adw1_epoch(const atlas_file_hps_service_config *,
    const atlas_doc_witness_io *,const atlas_doc_witness_lifetime_io *,atlas_file_hps_service **);
/* AJ_* results. Requires independent protected receipt and current
 * actual v3 freshness, not arbitrary supplied generation. Uses the
 * configured first-use journal policy; no implicit sidecar creation. */
int atlas_file_hps_service_bind_board_reset(atlas_file_hps_service *,
    const uint8_t expected_bitstream[32],const uint8_t expected_qsys_map[32],
    atlas_board_reset_observe,void *,uint64_t *generation);
int atlas_file_hps_service_board_reset_state(atlas_file_hps_service *,uint64_t *generation);
/* Protected provider may withdraw the independent board owner at the
 * supervised finish/recover gate, only after ALL native ports drained.
 * Required to compose AFSM v3 where withdrawal is independent of AFGE.
 * Registration is once, before the durable board bind. No guest input. */
int atlas_file_hps_service_set_board_withdraw(atlas_file_hps_service *,void *,int (*)(void *));
/* Only current managed grant supplies ingress/prior/epoch. One job at
 * a time; the retained result blocks new owners and release leases. */
uint16_t atlas_file_hps_doc_select(atlas_file_hps_service *,uint64_t id,uint32_t version,const char *,int replace);
uint16_t atlas_file_hps_doc_run(atlas_file_hps_service *,uint64_t id,uint64_t now_ms);
uint16_t atlas_file_hps_doc_result(atlas_file_hps_service *,uint64_t id,atlas_doc_job_result *);
int atlas_file_hps_doc_ack(atlas_file_hps_service *,uint64_t id);
int atlas_file_hps_owner_prepare(atlas_file_hps_service *,uint16_t trusted_owner,atlas_file_hps_owner_plan **);
int atlas_file_hps_owner_view(const atlas_file_hps_owner_plan *,atlas_fwr_ingress *,atlas_fwr_receipt *);
int atlas_file_hps_owner_activate(atlas_file_hps_owner_plan **,uint64_t now_ms,uint32_t *epoch,uint16_t *fwr_code);
int atlas_file_hps_owner_cancel(atlas_file_hps_owner_plan **);

/* Host-only diagnostic durable state (AJ_* result); no guest pointer. */
int atlas_file_hps_service_state(atlas_file_hps_service *,atlas_journal_snapshot *);
/* Actual initial generation receipt is derived from the guarded store,
 * not passed by the guest or caller. Startup finish first. */
int atlas_file_hps_service_bind(atlas_file_hps_service *,const atlas_fwr_ingress *,
    uint64_t now_ms,uint32_t *epoch,uint16_t *fwr_code);
int atlas_file_hps_service_pump(atlas_file_hps_service *,uint64_t now_ms);
int atlas_file_hps_service_finish(atlas_file_hps_service *);
/* Host-only read-only gate for external release coordination. Requires
 * idle/clear internal journal and repeated actual STOP/drain status on
 * both relative ports, not a cached finish or guest flag. The owner
 * must serialize against new binds; 1 is only this present gate result. */
int atlas_file_hps_service_release_gate(void *);
/* Host-only release ownership: exclusive lease over this actual service
 * while an external exchange is being stopped/unmounted. No caller
 * supplied identity or drain boolean can acquire the lease. A loss is
 * sticky and an ambiguous end fences further binds until explicit
 * service teardown/re-admission. Serialized single trusted owner. */
typedef struct atlas_file_hps_release_lease atlas_file_hps_release_lease;
int atlas_file_hps_release_begin(atlas_file_hps_service *,atlas_file_hps_release_lease **);
int atlas_file_hps_release_check(void *);
int atlas_file_hps_release_end(atlas_file_hps_release_lease **,int verified);


int atlas_file_hps_service_recover(atlas_file_hps_service *,uint8_t *classification,atlas_fwr_receipt *);
/* Close only after actual drain of both interfaces. Explicit retain=1
 * permits closing with a verified drain and retained pending journal,
 * never release/replay or proof of media eject. On any failure handle
 * stays owned by caller. SUP_RESTART permits closing, requires new boot. */
int atlas_file_hps_service_close(atlas_file_hps_service **,int retain);
/* Process teardown only: best-effort revoke, no verified drain or
 * release, never use as safe eject. Persistent journal is retained. */
void atlas_file_hps_service_abandon(atlas_file_hps_service *);
#endif
