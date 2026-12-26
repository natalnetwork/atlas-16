#ifndef ATLAS_DDR_DIAG_HOST_H
#define ATLAS_DDR_DIAG_HOST_H
#include "atlas_sector_service.h" /* ordered abstract HPS word callbacks */

/* A trusted platform-specific boot/driver layer must supply verified facts.
 * These booleans are caller attestations, NOT an independent proof and
 * not permission to map physical memory. This API opens no device file. */
typedef struct {
    uint32_t byte_base,size_bytes;
    bool kernel_reserved,no_map,exclusive_owner,bridge_ready,firmware_clear,verified_bitstream;
} atlas_ddr_window_proof;
typedef enum {
    ATLAS_DDR_OK,ATLAS_DDR_ARGUMENT,ATLAS_DDR_PROOF_MISSING,ATLAS_DDR_ABI_MISMATCH,
    ATLAS_DDR_LINK_ERROR,ATLAS_DDR_BUSY,ATLAS_DDR_ARM_UNCERTAIN,ATLAS_DDR_START_UNCERTAIN,
    ATLAS_DDR_RUNNING,ATLAS_DDR_PASS,ATLAS_DDR_TEST_ERRORS,ATLAS_DDR_PROTOCOL_ERROR,
    ATLAS_DDR_REVOKE_UNCERTAIN,ATLAS_DDR_TIMEOUT,ATLAS_DDR_CANCELLED
} atlas_ddr_diag_result;
typedef struct {
    atlas_sector_bus bus;
    uint32_t line_base;
    unsigned phase;
    /* Keep actual Linux/firmware reservation until explicit revoke safe. */
    bool reservation_required;
} atlas_ddr_diag_session;
#define ATLAS_DDR_DIAG_SESSION_INIT {0}
typedef struct {
    uint32_t position,written,verified,errors,first_addr,first_data,last_addr,last_data,phases;
} atlas_ddr_diag_stats;
/* Read-only identity + stable fully disabled guard probe. No write
 * callback is required; result is not DDR ownership or access proof. */
typedef struct {uint32_t status,line_base;} atlas_ddr_probe_result;
atlas_ddr_diag_result atlas_ddr_diag_probe(atlas_sector_bus bus,atlas_ddr_probe_result *result);
/* Single owner/session. An ambiguous ARM/START is never automatically
 * replayed. A finite retry count only bounds polling, never memory release. */
atlas_ddr_diag_result atlas_ddr_diag_arm(atlas_ddr_diag_session *s,atlas_sector_bus bus,atlas_ddr_window_proof proof,unsigned polls);
atlas_ddr_diag_result atlas_ddr_diag_start(atlas_ddr_diag_session *s,unsigned polls);
atlas_ddr_diag_result atlas_ddr_diag_poll(atlas_ddr_diag_session *s,atlas_ddr_diag_stats *stats);
/* Optional progress/wait callback after each nonterminal poll. False
 * cancels polling; neither timeout nor cancellation releases ownership.
 * All terminal/uncertain paths leave an acquired session reserved until
 * the caller separately revokes (e.g. after reading the HDMI result).
 * No automatic re-arm/retry of uncertain writes. */
typedef bool (*atlas_ddr_watch)(void *context,const atlas_ddr_diag_stats *stats);
atlas_ddr_diag_result atlas_ddr_diag_execute(atlas_ddr_diag_session *s,atlas_sector_bus bus,atlas_ddr_window_proof proof,unsigned command_polls,unsigned scan_polls,atlas_ddr_watch watch,void *context,atlas_ddr_diag_stats *stats);
atlas_ddr_diag_result atlas_ddr_diag_revoke(atlas_ddr_diag_session *s,unsigned polls);
#endif
