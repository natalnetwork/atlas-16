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
int atlas_file_admin_stop_all(atlas_file_admin *);
void atlas_file_admin_destroy(atlas_file_admin *);
#endif
