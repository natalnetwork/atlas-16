#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "atlas_r12_lw_authority.h"
static const char token[]="278A4E6C98B1DF30";
static struct atlas_r12_lw_evidence good(void)
{
    struct atlas_r12_lw_evidence e={0};
    struct atlas_r12_token_state s={0};unsigned i;
    assert(atlas_r12_token_begin(&s,token));
    for(i=0;i<16;i++)assert(atlas_r12_token_byte(&s,token,token[i])==ATLAS_R12_WAIT);
    assert(atlas_r12_token_byte(&s,token,'\n')==ATLAS_R12_ACCEPT);
    assert(atlas_r12_boot_receipt_make(e.receipt,&s,token,ATLAS_R12_BOOT_REQUIRED,2,7));
    e.scope=AB_R8_ISOLATED_BITS;
    e.pinned_boot_chain=1;e.exact_fitted_map=1;e.mapping_guard_clean=1;e.active_table_walk_clean=1;
    e.operator_cold_cycle=1;e.operator_dap_disconnected=1;e.cold_manager_unconfigured=1;e.bridges_held_since_spl=1;
    e.peripheral_resets_stable=1;e.cpu1_held=1;e.etr_idle=1;e.fault_hold_prepared=1;e.owner_and_lease_held=1;
    return e;
}
int main(void)
{
    struct atlas_r12_lw_state s={0};struct atlas_r12_lw_evidence e=good();unsigned tests=0;
    __u32 f=0;
    assert(atlas_r12_lw_begin(&s,&e,token));tests++;
    assert(!atlas_r12_lw_begin(&s,&e,token));tests++;
    assert(atlas_r12_lw_facts(&s,&e,token,&f)&&f==ATLAS_LW_DIAG_EXTERNAL);tests++;
    e.scope=AB_R8_LW_ONLY_BITS;assert(atlas_r12_lw_facts(&s,&e,token,&f)&&f==ATLAS_LW_DIAG_EXTERNAL);tests++;
    atlas_r12_lw_fence(&s);
    assert(!atlas_r12_lw_facts(&s,&e,token,&f)&&f==0);tests++;
#define TEST_FIELD(n) do { \
  struct atlas_r12_lw_evidence a=good();struct atlas_r12_lw_state q={0}; \
  a.n=0;assert(!atlas_r12_lw_begin(&q,&a,token));assert(q.lost);tests++; \
  a=good();memset(&q,0,sizeof(q));assert(atlas_r12_lw_begin(&q,&a,token)); \
  a.n=0;assert(!atlas_r12_lw_facts(&q,&a,token,&f)&&f==0&&q.lost);tests++; \
  a.n=1;assert(!atlas_r12_lw_facts(&q,&a,token,&f));tests++; \
  a=good();memset(&q,0,sizeof(q));a.n=2;assert(!atlas_r12_lw_begin(&q,&a,token));tests++; \
} while(0)
    TEST_FIELD(pinned_boot_chain);TEST_FIELD(exact_fitted_map);TEST_FIELD(mapping_guard_clean);
    TEST_FIELD(active_table_walk_clean);TEST_FIELD(operator_cold_cycle);TEST_FIELD(operator_dap_disconnected);
    TEST_FIELD(cold_manager_unconfigured);TEST_FIELD(bridges_held_since_spl);TEST_FIELD(peripheral_resets_stable);
    TEST_FIELD(cpu1_held);TEST_FIELD(etr_idle);TEST_FIELD(fault_hold_prepared);
#undef TEST_FIELD
    for(unsigned i=0;i<ATLAS_R12_RECEIPT_LEN;i++){
        struct atlas_r12_lw_evidence a=good();struct atlas_r12_lw_state q={0};
        assert(atlas_r12_lw_begin(&q,&a,token));a.receipt[i]^=1;
        assert(!atlas_r12_lw_facts(&q,&a,token,&f)&&f==0);tests++;
    }
    e=good();memset(&s,0,sizeof s);e.scope=AB_R8_LW_ONLY_BITS;assert(!atlas_r12_lw_begin(&s,&e,token));tests++;
    e=good();memset(&s,0,sizeof s);assert(atlas_r12_lw_begin(&s,&e,token));e.scope=AB_R8_INVALID;assert(!atlas_r12_lw_facts(&s,&e,token,&f));tests++;
    e=good();memset(&s,0,sizeof s);e.owner_and_lease_held=0;assert(atlas_r12_lw_begin(&s,&e,token));assert(!atlas_r12_lw_facts(&s,&e,token,&f)&&f==0);tests++;
    e=good();memset(&s,0,sizeof s);assert(atlas_r12_lw_begin(&s,&e,token));assert(!atlas_r12_lw_facts(&s,&e,"A78A4E6C98B1DF30",&f));tests++;
    printf("PASS %u R12 authority evidence cases (synthetic only)\n",tests);
}
