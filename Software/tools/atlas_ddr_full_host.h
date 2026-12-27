#ifndef ATLAS_DDR_FULL_HOST_H
#define ATLAS_DDR_FULL_HOST_H
#include "atlas_ddr_diag_host.h"
#include "atlas_hps_loader.h"

/* Standalone full-board profile session, NOT the DDR1 diagnostic profile.
 * The native transport and proof of actual exclusive memory are platform
 * responsibilities. This abstraction never opens any physical device. */
typedef struct {
    atlas_sector_bus bus;
    uint32_t line_base;
    unsigned phase;
    bool reservation_required;
    bool guest_running;
    bool exchange_claimed;
    uint64_t run_epoch;
} atlas_ddr_full_session;
#define ATLAS_DDR_FULL_SESSION_INIT {0}

/* Read-only, stable closed ATD1 proof; does not authorize writes. */
atlas_ddr_diag_result atlas_ddr_full_probe(atlas_sector_bus bus);

atlas_ddr_diag_result atlas_ddr_full_arm(atlas_ddr_full_session *s,atlas_sector_bus bus,atlas_ddr_window_proof proof,unsigned polls);
atlas_ddr_diag_result atlas_ddr_full_start(atlas_ddr_full_session *s,unsigned polls);
atlas_load_result atlas_ddr_full_load(atlas_ddr_full_session *s,const uint16_t *words,size_t count,bool release);
/* Live, ordered permission check for the current released guest only. A
 * failed check invalidates the run until an explicit fresh ROM load. */
bool atlas_ddr_full_guest_active(atlas_ddr_full_session *s);
atlas_ddr_diag_result atlas_ddr_full_revoke(atlas_ddr_full_session *s,unsigned polls);
#endif
