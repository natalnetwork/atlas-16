#ifndef ATLAS_FILE_ADMIN_LIFETIME_BRIDGE_H
#define ATLAS_FILE_ADMIN_LIFETIME_BRIDGE_H
#include "atlas_file_admin_client.h"
/* The independent protected platform provider owns configuration,
 * actual reset, current kernel boot, and exclusive MMIO lifecycle.
 * revoke requests independent emergency withdrawal, not drain proof.
 * This adapter cannot supply or implement that platform authority. */
typedef struct {
    void *context;
    atlas_board_reset_observe observe;
    void (*revoke)(void *);
} atlas_board_platform_io;
typedef struct atlas_file_admin_lifetime_bridge atlas_file_admin_lifetime_bridge;
/* Admin (explicit v3), provider and bridge lifetimes outlive service.
 * Serialized, no physical mapping, no user/caller-selected epoch. */
int atlas_file_admin_lifetime_bridge_create(atlas_file_admin *,const atlas_board_platform_io *,
    atlas_file_admin_lifetime_bridge **);
int atlas_file_admin_lifetime_bridge_io(atlas_file_admin_lifetime_bridge *,atlas_doc_witness_lifetime_io *);
/* After exact ROM, loader, manager and virgin observations; before the
 * first native service operation. Bind to the actual durable boot and
 * install independent withdrawal only at the supervised finish gate.
 * AJ_* result. Nonzero never conveys permission. */
int atlas_file_admin_lifetime_bridge_bind(atlas_file_admin_lifetime_bridge *,atlas_file_hps_service *,
    const uint8_t expected_bitstream[32],const uint8_t expected_qsys_map[32],uint64_t *generation);
/* Service must be closed/abandoned first. No best-effort drain claim. */
void atlas_file_admin_lifetime_bridge_destroy(atlas_file_admin_lifetime_bridge *);
#endif
