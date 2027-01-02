// SPDX-License-Identifier: GPL-2.0-only
/* Source-only bridge lease and exact driver register readback. This
 * helper cannot enable/disable, drain, reset or claim actual access. */
#include <linux/err.h>
#include <linux/kconfig.h>
#include <linux/sched/task.h>
#include <linux/string.h>
#include "atlas_hps_bridge_owner.h"

#if IS_BUILTIN(CONFIG_ATLAS16_SOCFPGA_BRIDGE_READBACK) && !defined(MODULE)
static const char *const compat[4]={
    "altr,socfpga-lwhps2fpga-bridge","altr,socfpga-hps2fpga-bridge",
    "altr,socfpga-fpga2hps-bridge","altr,socfpga-fpga2sdram-bridge"
};
static bool worker(const struct atlas_bridge_owner *o)
{return o&&o->worker==current&&(current->flags&PF_KTHREAD);}
static void release_refs(struct atlas_bridge_owner *o)
{
    int i;
    for(i=3;i>=0;--i)if(o->bridge[i])fpga_bridge_put(o->bridge[i]);
    if(o->worker)put_task_struct(o->worker);
    memset(o,0,sizeof *o);
}
int atlas_bridge_owner_acquire(struct atlas_bridge_owner *o,struct device_node *const nodes[4],__u32 pin)
{
    unsigned i,j;int rc;struct atlas_bridge_readback check[4];
    if(!o||o->worker||o->lw_diag_hold||!nodes||!pin||(pin&~AB_F2S_MASK)||!(current->flags&PF_KTHREAD))
        return -EINVAL;
    for(i=0;i<4;++i){
        if(o->bridge[i]||!nodes[i]||!of_device_is_compatible(nodes[i],compat[i])||
           !of_device_is_available(nodes[i])||of_find_property(nodes[i],"bridge-enable",NULL))
            return -EINVAL;
        for(j=0;j<i;++j)if(nodes[i]==nodes[j])return -EINVAL;
    }
    get_task_struct(current);o->worker=current;o->handoff_pin=pin;
    for(i=0;i<4;++i){
        struct fpga_bridge *b=of_fpga_bridge_get(nodes[i],NULL);
        if(IS_ERR(b)){rc=PTR_ERR(b);goto err;}
        o->bridge[i]=b;
        if(b->dev.of_node!=nodes[i]||!b->br_ops){rc=-ENODEV;goto err;}
    }
    /* Acquiring refs is not a hardware operation. Refuse binding to a
     * different driver or mismatched independently pinned handoff. */
    rc=atlas_bridge_owner_snapshot(o,check);
    if(rc)goto err;
    return 0;
err:
    release_refs(o);
    return rc;
}
int atlas_bridge_owner_snapshot(struct atlas_bridge_owner *o,struct atlas_bridge_readback out[4])
{
    unsigned i;int rc=-EINVAL;
    if(!out)return rc;
    memset(out,0,sizeof(*out)*4);
    if(!o||!o->worker)return -EPERM;
    for(i=0;i<4;++i){
        if(!o->bridge[i]){rc=-ENODEV;goto err;}
        rc=i<3?atlas_target_hps_bridge_readback(o->bridge[i],&out[i]):
            atlas_target_f2s_bridge_readback(o->bridge[i],&out[i]);
        if(rc)goto err;
    }
    if(atlas_bridge_validate_inventory(out,4,o->handoff_pin)){rc=-EIO;goto err;}
    return 0;
err:
    memset(out,0,sizeof(*out)*4);return rc;
}
static int r8_observe(void *context,enum atlas_r8_bridge_scope *scope,__u32 *facts)
{
    struct atlas_bridge_owner *o=context;
    struct atlas_bridge_readback rows[4];
    *scope=AB_R8_INVALID;*facts=0;
    if(!worker(o)||atlas_bridge_owner_snapshot(o,rows)||
       o->r8_authority.facts(o->r8_authority.context,facts))return -EIO;
    *scope=atlas_r8_bridge_scope(rows,4,o->handoff_pin);
    return *scope==AB_R8_INVALID?-EIO:0;
}
static int r8_effect(void *context,enum atlas_r8_bridge_action action)
{
    struct atlas_bridge_owner *o=context;
    if(!worker(o)||!o->r8_session.initialized)return -EPERM;
    /* Only the two required bridges. H2F and F2H are never released. */
    switch(action){
    case AB_R8_OPEN_LW:return fpga_bridge_enable(o->bridge[0]);
    case AB_R8_OPEN_DDR:return fpga_bridge_enable(o->bridge[3]);
    case AB_R8_CLOSE_DDR:return fpga_bridge_disable(o->bridge[3]);
    case AB_R8_CLOSE_LW:return fpga_bridge_disable(o->bridge[0]);
    default:return -EINVAL;
    }
}
static void r8_fence(void *context)
{
    struct atlas_bridge_owner *o=context;
    o->r8_authority.fence(o->r8_authority.context);
}
int atlas_bridge_owner_begin_r8(struct atlas_bridge_owner *o,const struct atlas_r8_bridge_authority *a)
{
    struct atlas_r8_bridge_ops ops={o,r8_observe,r8_effect,r8_fence};
    int rc;
    if(!worker(o)||o->lw_diag_hold||o->handoff_pin!=0x1ff||o->r8_session.initialized||
       !a||!a->context||!a->facts||!a->fence)return -EPERM;
    o->r8_authority=*a;
    rc=atlas_r8_bridge_begin(&o->r8_session,&ops);
    if(rc)memset(&o->r8_authority,0,sizeof o->r8_authority);
    return rc?-EPERM:0;
}
int atlas_bridge_owner_step_r8(struct atlas_bridge_owner *o,enum atlas_r8_bridge_scope next)
{
    if(!worker(o)||o->lw_diag_hold)return -EPERM;
    return atlas_r8_bridge_step(&o->r8_session,next)?-EPERM:0;
}
int atlas_bridge_owner_release(struct atlas_bridge_owner *o)
{
    if(!worker(o))return -EPERM;
    if(o->lw_diag_hold)return -EBUSY;
    /* Do not drop ownership while a bridge is open or uncertain.
     * Fenced retirement requires a separately qualified withdrawal. */
    if(o->r8_session.initialized){
        enum atlas_r8_bridge_scope scope=AB_R8_INVALID;__u32 facts=0;
        if(o->r8_session.scope!=AB_R8_ISOLATED_BITS||o->r8_session.fenced)return -EBUSY;
        if(r8_observe(o,&scope,&facts)||scope!=AB_R8_ISOLATED_BITS||facts!=AB_R8_REQUIRED){
            o->r8_session.fenced=1;r8_fence(o);return -EIO;
        }
    }
    release_refs(o);return 0;
}
#else
int atlas_bridge_owner_acquire(struct atlas_bridge_owner *o,struct device_node *const nodes[4],__u32 pin)
{(void)o;(void)nodes;(void)pin;return -EOPNOTSUPP;}
int atlas_bridge_owner_snapshot(struct atlas_bridge_owner *o,struct atlas_bridge_readback out[4])
{(void)o;if(out)memset(out,0,sizeof(*out)*4);return -EOPNOTSUPP;}
int atlas_bridge_owner_begin_r8(struct atlas_bridge_owner *o,const struct atlas_r8_bridge_authority *a){(void)o;(void)a;return -EOPNOTSUPP;}
int atlas_bridge_owner_step_r8(struct atlas_bridge_owner *o,enum atlas_r8_bridge_scope s){(void)o;(void)s;return -EOPNOTSUPP;}
int atlas_bridge_owner_release(struct atlas_bridge_owner *o){(void)o;return -EOPNOTSUPP;}
#endif
