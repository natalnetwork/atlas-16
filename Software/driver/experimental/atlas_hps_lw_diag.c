// SPDX-License-Identifier: GPL-2.0-only
/* Experimental one-shot LW-only control-plane diagnostic policy.
 * No MMIO/window access, never a full bridge transition authority. */
#include "atlas_hps_lw_diag.h"
static int observed(struct atlas_lw_diag *d){
    enum atlas_r8_bridge_scope scope=AB_R8_INVALID;__u32 facts=0;
    return !d->ops.observe(d->ops.context,&scope,&facts)&&
           scope==d->scope&&facts==ATLAS_LW_DIAG_REQUIRED;
}
static int gp_safe(void *p){
    struct atlas_lw_diag *d=p;
    return observed(d)&&d->ops.gp.safe(d->ops.gp.context)==1;
}
static int gp_out(void *p,__u32 *v){struct atlas_lw_diag *d=p;return d->ops.gp.read_gpo(d->ops.gp.context,v);}
static int gp_in(void *p,__u32 *v){struct atlas_lw_diag *d=p;return d->ops.gp.read_gpi(d->ops.gp.context,v);}
static int gp_write(void *p,__u32 v){struct atlas_lw_diag *d=p;return d->ops.gp.write_gpo(d->ops.gp.context,v);}
static int gp_pause(void *p){struct atlas_lw_diag *d=p;return d->ops.gp.pause(d->ops.gp.context);}
static int fail(struct atlas_lw_diag *d){
    if(!d->failed){d->failed=1;d->ops.fence(d->ops.context);}
    return -1;
}
int atlas_lw_diag_once(struct atlas_lw_diag *d,const struct atlas_lw_diag_ops *o){
    struct atlas_gp_ops g;
    if(!d||d->used)return -1;
    d->used=1;
    if(!o||!o->context||!o->observe||!o->effect||!o->fence||
       o->gp.context!=o->context||!o->gp.safe||!o->gp.read_gpi||
       !o->gp.read_gpo||!o->gp.write_gpo||!o->gp.pause){d->failed=1;return -1;}
    d->ops=*o;d->scope=AB_R8_ISOLATED_BITS;
    g=(struct atlas_gp_ops){d,gp_safe,gp_out,gp_in,gp_write,gp_pause};
    if(!observed(d)||atlas_gp_epoch_begin(&d->epoch,&g)||!observed(d))
        return fail(d);
    if(d->ops.effect(d->ops.context,ATLAS_LW_DIAG_OPEN))return fail(d);
    d->scope=AB_R8_LW_ONLY_BITS;
    if(!observed(d)||atlas_gp_epoch_next(&d->epoch,&g)||
       !observed(d)||atlas_gp_epoch_next(&d->epoch,&g)||!observed(d))
        return fail(d);
    if(d->ops.effect(d->ops.context,ATLAS_LW_DIAG_CLOSE))return fail(d);
    d->scope=AB_R8_ISOLATED_BITS;
    if(!observed(d)||atlas_gp_epoch_next(&d->epoch,&g)||!observed(d))
        return fail(d);
    d->completed=1;return 0;
}
