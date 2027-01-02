// SPDX-License-Identifier: GPL-2.0-only
/* Separate continuation policy; leaves the physically tested R9 protocol
 * source untouched. Actual scope and image ownership supplied elsewhere. */
#include "atlas_hps_gp_epoch.h"
static int good_ops(const struct atlas_gp_ops *o){
    return o&&o->context&&o->safe&&o->read_gpo&&o->read_gpi&&o->write_gpo&&o->pause;
}
static int same_ops(const struct atlas_gp_ops *a,const struct atlas_gp_ops *b){
    return good_ops(b)&&a->context==b->context&&a->safe==b->safe&&
           a->read_gpo==b->read_gpo&&a->read_gpi==b->read_gpi&&
           a->write_gpo==b->write_gpo&&a->pause==b->pause;
}
static int safe(const struct atlas_gp_ops *o){return o->safe(o->context)==1;}
static int read_checked(const struct atlas_gp_ops *o,int (*rd)(void *,__u32 *),__u32 *v){
    return safe(o)&&!rd(o->context,v)&&safe(o);
}
static int delay_checked(const struct atlas_gp_ops *o){
    return safe(o)&&!o->pause(o->context)&&safe(o);
}
static __u32 reply(unsigned req){
    return ATLAS_GP_SIGNATURE|(req?ATLAS_GP_ACK:0)|ATLAS_GP_HELD_PROFILE;
}
static int lose(struct atlas_gp_epoch *e){if(e)e->lost=1;return -1;}
int atlas_gp_epoch_begin(struct atlas_gp_epoch *e,const struct atlas_gp_ops *o){
    struct atlas_gp_result r;
    if(!e)return -1;
    if(e->lost||e->begun||!good_ops(o))return lose(e);
    if(atlas_gp_observe(o,&r)||r.samples!=3||
       r.flags[0]!=ATLAS_GP_HELD_PROFILE||r.flags[1]!=ATLAS_GP_HELD_PROFILE||
       r.flags[2]!=ATLAS_GP_HELD_PROFILE)return lose(e);
    e->ops=*o;e->last_request=1;e->begun=1;
    return 0;
}
int atlas_gp_epoch_next(struct atlas_gp_epoch *e,const struct atlas_gp_ops *o){
    __u32 v,w;unsigned i,n,req;
    if(!e)return -1;
    if(e->lost||!e->begun||e->last_request>1||!same_ops(&e->ops,o))return lose(e);
    req=e->last_request;
    if(!read_checked(o,o->read_gpo,&v)||v!=req||
       !read_checked(o,o->read_gpi,&v)||v!=reply(req))return lose(e);
    for(i=0;i<3;i++){
        req^=1u;
        if(!safe(o)||o->write_gpo(o->context,req)||!safe(o)||
           !read_checked(o,o->read_gpo,&v)||v!=req)return lose(e);
        for(n=0;n<ATLAS_GP_MAX_POLLS;n++){
            if(!delay_checked(o)||!read_checked(o,o->read_gpi,&v))return lose(e);
            if(v==reply(req^1u))continue;
            if(v!=reply(req)||!delay_checked(o)||
               !read_checked(o,o->read_gpi,&w)||w!=v||
               !read_checked(o,o->read_gpo,&w)||w!=req)return lose(e);
            break;
        }
        if(n==ATLAS_GP_MAX_POLLS)return lose(e);
    }
    if(!safe(o))return lose(e);
    e->last_request=req;
    return 0;
}
