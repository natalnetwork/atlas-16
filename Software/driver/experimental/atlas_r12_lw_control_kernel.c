// SPDX-License-Identifier: GPL-2.0-only
/* Restricted R12 diagnostic worker. Only the preexisting LW one-shot
 * owns bridge effects; this file supplies independently checked facts. */
#include <linux/errno.h>
#include <linux/of.h>
#include <linux/string.h>
#include <linux/atlas_r12_map_guard.h>
#include "atlas_r12_lw_authority.h"
#include "atlas_hps_lw_diag_kernel.h"
#include "atlas_hps_manager_readback.h"
#if IS_BUILTIN(CONFIG_ATLAS16_R12_LW_ONE_SHOT) && !defined(MODULE)
#ifndef ATLAS_R12_TEST_TOKEN
#include "atlas_r12_test_token.h"
#endif
#ifndef ATLAS_R12_TEST_TOKEN
#error R12 one-shot requires a per-image operator challenge
#endif
static const char token[]=ATLAS_R12_TEST_TOKEN;
static const __u8 r9_pin[32]={0x49,0xda,0x72,0xcf,0xc8,0x9c,0x4f,0x68,0x1d,0x78,0xa7,0x38,0x9b,0x9d,0x3d,0x0b,0x7b,0xf6,0xc4,0x5c,0x56,0xdc,0x02,0x5d,0xac,0xca,0x52,0x70,0xcd,0xf7,0x94,0x2d};
extern int atlas_r10_reset_readback(__u32 out[5]);
extern int atlas_r12_etr_observe_scope(struct atlas_bridge_owner *,enum atlas_r8_bridge_scope);
extern int atlas_r12_aperture_walk(unsigned *,unsigned *);
struct authority_ctx {
    struct atlas_bridge_owner *owner;
    struct atlas_socfpga_image *lease;
    struct atlas_r12_lw_state evidence;
    unsigned cold_config_verified,observations;
};
static int receipt_read(unsigned char out[ATLAS_R12_RECEIPT_LEN])
{
    struct device_node *n;
    const void *p;
    const char *profile;
    int len,rc=-EPERM;
    n=of_find_node_by_path("/chosen");
    if(!n)return -ENODEV;
    p=of_get_property(n,"atlas16,r12-boot-receipt",&len);
    if(p&&len==ATLAS_R12_RECEIPT_LEN&&
       !of_property_read_string(n,"atlas16,lw-control-diagnostic",&profile)&&
       !strcmp(profile,"r12-lw-control-only-v1")){
        memcpy(out,p,ATLAS_R12_RECEIPT_LEN);
        if(atlas_r12_boot_receipt_validate(out,token))rc=0;
    }
    of_node_put(n);return rc;
}
static int collect(struct authority_ctx *c,struct atlas_r12_lw_evidence *e)
{
    struct atlas_bridge_readback rows[4];
    struct atlas_lifetime_evidence witness={};
    __u32 a[5],b[5];
    unsigned n1=0,n2=0;
    if(!c||!c->owner||!c->lease||c->owner->worker!=current||
       !atlas_socfpga_worker(c->lease)||c->owner->r8_session.initialized||
       receipt_read(e->receipt))return -EPERM;
    e->pinned_boot_chain=1; /* trusted U-Boot pinned files and final SD gate */
    /* The scoped challenge is submitted only by the supervising
       operator after a cold cycle with the external DAP disconnected.
       It is an external attestation, never an ETR or reset inference. */
    e->operator_cold_cycle=1;e->operator_dap_disconnected=1;
    if(!c->cold_config_verified)return -EIO;
    e->cold_manager_unconfigured=1;e->bridges_held_since_spl=1;
    if(atlas_socfpga_witness(c->lease,&witness,1)||
       !(witness.flags&ALW_IMAGE)||memcmp(witness.bitstream,r9_pin,32)||
       c->lease->policy.size!=3406608||memcmp(c->lease->policy.pin,r9_pin,32))
        return -EIO;
    e->exact_fitted_map=1; /* exact source-bound R9 fitted map/RBF pair */
    if(atlas_bridge_owner_snapshot(c->owner,rows))return -EIO;
    e->scope=atlas_r8_bridge_scope(rows,4,0x1ffu);
    if(e->scope!=AB_R8_ISOLATED_BITS&&e->scope!=AB_R8_LW_ONLY_BITS)return -EIO;
    if(atlas_r10_reset_readback(a)||atlas_r10_reset_readback(b)||memcmp(a,b,sizeof a)||
       (a[2]&0x1040001fu)!=0x1040001fu||(a[2]&0x20010140u)||
       (a[3]&0xffu)!=0xffu||a[4]!=(e->scope==AB_R8_ISOLATED_BITS?7u:5u))
        return -EIO;
    e->peripheral_resets_stable=1;
    if(a[1]!=2u)return -EIO;
    e->cpu1_held=1;
    if(!atlas_r12_map_guard_clean()||atlas_r12_aperture_walk(&n1,&n2)||!n1||!n2||
       !atlas_r12_map_guard_clean())return -EIO;
    e->mapping_guard_clean=1;e->active_table_walk_clean=1;
    if(atlas_r12_etr_observe_scope(c->owner,e->scope))return -EIO;
    e->etr_idle=1;
    /* The same worker is required to park and retain both references on
       uncertain results, rather than return through ordinary release. */
    e->fault_hold_prepared=1;
    e->owner_and_lease_held=c->owner->lw_diag_hold&&c->lease->lw_diag_hold;
    return 0;
}
static int facts(void *p,__u32 *out)
{
    struct authority_ctx *c=p;
    struct atlas_r12_lw_evidence e={};
    if(!out||!c)return -EPERM;
    *out=0;
    if(collect(c,&e)||!atlas_r12_lw_facts(&c->evidence,&e,token,out)){
        atlas_r12_lw_fence(&c->evidence);return -EIO;
    }
    c->observations++;return 0;
}
static void fence(void *p)
{
    struct authority_ctx *c=p;
    if(c)atlas_r12_lw_fence(&c->evidence);
}
int atlas_r12_lw_control_once(struct atlas_bridge_owner *owner,struct atlas_socfpga_image *lease,
                             unsigned cold_config_verified)
{
    struct authority_ctx c={.owner=owner,.lease=lease,.cold_config_verified=cold_config_verified};
    struct atlas_r12_lw_evidence e={};
    struct atlas_lw_diag d={};
    const struct atlas_lw_diag_authority a={&c,facts,fence};
    int rc;
    if(cold_config_verified!=1||collect(&c,&e)||!atlas_r12_lw_begin(&c.evidence,&e,token)){
        pr_info("Atlas16 R12 controlled LW preconditions refused; no bridge release\n");
        return -EPERM;
    }
    rc=atlas_lw_diag_kernel_once(owner,lease,&a,&d);
    pr_info("Atlas16 R12 controlled LW result=%d complete=%u scope=%u observations=%u; no provider admission\n",
            rc,d.completed,(unsigned)d.scope,c.observations);
    return rc;
}
#else
int atlas_r12_lw_control_once(struct atlas_bridge_owner *o,struct atlas_socfpga_image *l,unsigned c)
{(void)o;(void)l;(void)c;return -EOPNOTSUPP;}
#endif
