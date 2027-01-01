#ifndef ATLAS_FILE_ADMIN_CLIENT_H
#define ATLAS_FILE_ADMIN_CLIENT_H
#include "atlas_file_hps_service.h"
/* Serialized privileged transport only. Relative word callbacks must
 * be full-width, ordered and bounded. No physical map, root driver or
 * permission to access hardware is supplied. emergency() requests
 * independent withdrawal; it is NOT proof of drain or durable eject.
 * The hardware watchdog remains the fallback if communication fails. */
typedef struct {
    void *context;
    int (*read32)(void *,unsigned,uint32_t *);
    int (*write32)(void *,unsigned,uint32_t);
    void (*emergency)(void *);
} atlas_file_admin_io;
typedef struct atlas_file_admin atlas_file_admin;
int atlas_file_admin_open(const atlas_file_admin_io *,unsigned poll_limit,atlas_file_admin **);
/* Explicit v2 only; cannot auto-downgrade. Extra ADW drain/code bits
 * are sampled from actual status words, not inferred from requests. */
int atlas_file_admin_open_document(const atlas_file_admin_io *,unsigned poll_limit,atlas_file_admin **);
/* Explicit v3 only: accepts a virgin, withdrawn, drained relative device.
 * Volatile register observations are NOT durable reset-generation proof. */
int atlas_file_admin_open_document_lifetime(const atlas_file_admin_io *,unsigned poll_limit,atlas_file_admin **);
/* Explicit v4 only, on a protected transport selected by its pinned QMR2
 * profile. START_MANAGER is the existing typed command; the kernel,
 * never this client, owns the private arm register. */
int atlas_file_admin_open_document_continuity(const atlas_file_admin_io *,unsigned poll_limit,atlas_file_admin **);
int atlas_file_admin_open_document_hid(const atlas_file_admin_io *,unsigned poll_limit,atlas_file_admin **);
enum {
    ATLAS_ADMIN_HOST_NONCE_FRESH=1u,ATLAS_ADMIN_CPU_NONCE_FRESH=2u,
    ATLAS_ADMIN_RESET_FRESH=4u,ATLAS_ADMIN_OWNER_WITHDRAWN=8u
};
typedef struct {
    uint32_t board_status,document_status,lifetime_status;
} atlas_file_admin_lifetime_status;
/* Two matching typed samples; no writes, no minted epoch, no access grant.
 * On failure out is zero. Actual device reset/driver/journal binding
 * remains the independent protected backend's responsibility. */
int atlas_file_admin_observe_lifetime(atlas_file_admin *,atlas_file_admin_lifetime_status *);
int atlas_file_admin_claim_loader(atlas_file_admin *);
int atlas_file_admin_heartbeat(atlas_file_admin *);
int atlas_file_admin_start_manager(atlas_file_admin *);
/* Actual opaque managed plan only. No raw owner-publish API. This does
 * not consume or activate the plan; caller must use DOS2aq's separate
 * activation with both real live witnesses and guarded receipt. */
int atlas_file_admin_publish_owner(atlas_file_admin *,const atlas_file_hps_owner_plan *);
/* Board owner identity only, NOT sufficient for service raw.live(). */
int atlas_file_admin_observe_owner(atlas_file_admin *,const atlas_fwr_ingress *);
int atlas_file_admin_stop_owner(atlas_file_admin *);
int atlas_file_admin_stop_manager(atlas_file_admin *);
/* STOP_ALL is the legacy readback-qualified command. V4 permanently
 * fences on released CPU reset, so use the explicit request below. */
int atlas_file_admin_stop_all(atlas_file_admin *);
/* V4 only. Verify manager/owner withdrawn and all five drains first,
 * then request independent terminal revoke exactly once. SUP_OK means
 * request issued, NOT physical isolation or durable shutdown proven. */
int atlas_file_admin_request_continuity_shutdown(atlas_file_admin *);
void atlas_file_admin_destroy(atlas_file_admin *);
#endif
