#ifndef ATLAS_R12_LW_AUTHORITY_H
#define ATLAS_R12_LW_AUTHORITY_H
#include "atlas_hps_lw_diag.h"
#include "atlas_r12_boot_receipt.h"
#ifndef ATLAS_LW_DIAG_EXTERNAL
#define ATLAS_LW_DIAG_EXTERNAL (ATLAS_LW_DIAG_REQUIRED & ~(ATLAS_LW_DIAG_OWNER|ATLAS_LW_DIAG_IMAGE))
#endif
/* Every field must come independently from the trusted same-boot
 * qualification worker. Operator fields describe a supervised
 * external physical procedure, not a claim made by the DTB alone. */
struct atlas_r12_lw_evidence {
    unsigned char receipt[ATLAS_R12_RECEIPT_LEN];
    enum atlas_r8_bridge_scope scope;
    unsigned pinned_boot_chain,exact_fitted_map,mapping_guard_clean,active_table_walk_clean;
    unsigned operator_cold_cycle,operator_dap_disconnected,cold_manager_unconfigured,bridges_held_since_spl;
    unsigned peripheral_resets_stable,cpu1_held,etr_idle,fault_hold_prepared,owner_and_lease_held;
};
struct atlas_r12_lw_state {
    unsigned begun,lost;
    unsigned char receipt[ATLAS_R12_RECEIPT_LEN];
};
int atlas_r12_lw_begin(struct atlas_r12_lw_state *,const struct atlas_r12_lw_evidence *,const char *);
int atlas_r12_lw_facts(struct atlas_r12_lw_state *,const struct atlas_r12_lw_evidence *,const char *,__u32 *);
void atlas_r12_lw_fence(struct atlas_r12_lw_state *);
#endif
