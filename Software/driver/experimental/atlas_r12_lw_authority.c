/* MIT — pure evidence gate. Never obtains raw evidence or performs I/O. */
#include "atlas_r12_lw_authority.h"
static int independent(const struct atlas_r12_lw_evidence *e,const char *token)
{
    return e&&atlas_r12_boot_receipt_validate(e->receipt,token)&&
        e->pinned_boot_chain==1&&e->exact_fitted_map==1&&
        e->mapping_guard_clean==1&&e->active_table_walk_clean==1&&
        e->operator_cold_cycle==1&&e->operator_dap_disconnected==1&&
        e->cold_manager_unconfigured==1&&e->bridges_held_since_spl==1&&
        e->peripheral_resets_stable==1&&e->cpu1_held==1&&e->etr_idle==1&&
        e->fault_hold_prepared==1;
}
int atlas_r12_lw_begin(struct atlas_r12_lw_state *s,const struct atlas_r12_lw_evidence *e,const char *token)
{
    unsigned i;
    if(!s||s->begun||s->lost)return 0;
    s->begun=1;
    if(!independent(e,token)||e->scope!=AB_R8_ISOLATED_BITS){s->lost=1;return 0;}
    for(i=0;i<ATLAS_R12_RECEIPT_LEN;i++)s->receipt[i]=e->receipt[i];
    return 1;
}
int atlas_r12_lw_facts(struct atlas_r12_lw_state *s,const struct atlas_r12_lw_evidence *e,const char *token,__u32 *facts)
{
    unsigned i;
    if(facts)*facts=0;
    if(!s||!s->begun||s->lost)return 0;
    if(!facts||!independent(e,token)||e->owner_and_lease_held!=1||
       (e->scope!=AB_R8_ISOLATED_BITS&&e->scope!=AB_R8_LW_ONLY_BITS))goto fail;
    for(i=0;i<ATLAS_R12_RECEIPT_LEN;i++)if(s->receipt[i]!=e->receipt[i])goto fail;
    *facts=ATLAS_LW_DIAG_EXTERNAL;return 1;
fail:
    s->lost=1;return 0;
}
void atlas_r12_lw_fence(struct atlas_r12_lw_state *s)
{
    if(s)s->lost=1;
}
