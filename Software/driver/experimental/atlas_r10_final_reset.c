/* MIT — one-shot final reset policy, never direct hardware I/O. */
#include "atlas_r10_final_reset.h"
#define SD (UINT32_C(1)<<22)
#define REQUIRED_LIVE ((UINT32_C(1)<<29)|(UINT32_C(1)<<16)|(UINT32_C(1)<<8)|(UINT32_C(1)<<6))
static int same(const struct atlas_r10_reset_sample *a,const struct atlas_r10_reset_sample *b){
    return a->per==b->per&&a->per2==b->per2&&a->bridge==b->bridge&&a->ports==b->ports;
}
static int pair(const struct atlas_r10_final_reset_ops *o,struct atlas_r10_reset_sample *a,struct atlas_r10_reset_sample *b){
    return o->observe(o->context,a)||o->observe(o->context,b)||!same(a,b);
}
int atlas_r10_final_reset(struct atlas_r10_final_reset_session *s,
    const struct atlas_r10_final_reset_ops *o,int pinned_images_verified,int no_further_mmc_commands){
    struct atlas_r10_reset_sample a,b,expected;
    if(!s||s->started)return -1;
    s->started=1;
    if(!o||!o->context||!o->observe||!o->mmc_quiesce||!o->set_mmc_reset||
       pinned_images_verified!=1||no_further_mmc_commands!=1)return -2;
    if(pair(o,&a,&b))return -3;
    // Other masters already held by SPL. Never reassert an unexpected
    // release, never reset the live SDR/UART/timer/watchdog or a bridge.
    if((a.per&(ATLAS_R10_PER_MASTER_MASK&~SD))!=(ATLAS_R10_PER_MASTER_MASK&~SD)||
       (a.per&(SD|REQUIRED_LIVE))||(a.per2&0xffu)!=0xffu||a.bridge!=7u||a.ports!=0u)return -4;
    expected=a;
    if(o->mmc_quiesce(o->context))return -5;
    if(pair(o,&a,&b)||!same(&a,&expected))return -6;
    expected.per|=SD;
    if(o->set_mmc_reset(o->context,a.per,expected.per))return -7;
    if(pair(o,&a,&b)||!same(&a,&expected)||!atlas_r10_peripheral_reset_observed(&a,&b))return -8;
    return 0;
}
