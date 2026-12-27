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
} atlas_ddr_full_session;
#define ATLAS_DDR_FULL_SESSION_INIT {0}

/* Read-only, stable closed ATD1 proof; does not authorize writes. */
atlas_ddr_diag_result atlas_ddr_full_probe(atlas_sector_bus bus);

atlas_ddr_diag_result atlas_ddr_full_arm(atlas_ddr_full_session *s,atlas_sector_bus bus,atlas_ddr_window_proof proof,unsigned polls);
atlas_ddr_diag_result atlas_ddr_full_start(atlas_ddr_full_session *s,unsigned polls);
atlas_load_result atlas_ddr_full_load(atlas_ddr_full_session *s,const uint16_t *words,size_t count,bool release);
atlas_ddr_diag_result atlas_ddr_full_revoke(atlas_ddr_full_session *s,unsigned polls);
#endif
