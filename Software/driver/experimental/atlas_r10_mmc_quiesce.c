/* MIT — bounded final MMC disable policy; no real device access. */
#include "atlas_r10_mmc_quiesce.h"
#define BIT(n) (UINT32_C(1)<<(n))
static int same(const struct atlas_r10_mmc_sample *a,const struct atlas_r10_mmc_sample *b){
    return a->ctrl==b->ctrl&&a->status==b->status&&a->idsts==b->idsts&&a->cmd==b->cmd&&a->bmod==b->bmod;
}
static int pair(const struct atlas_r10_mmc_quiesce_ops *o,struct atlas_r10_mmc_sample *a,struct atlas_r10_mmc_sample *b){
    return o->observe(o->context,a)||o->observe(o->context,b)||!same(a,b);
}
int atlas_r10_mmc_quiesce(struct atlas_r10_mmc_quiesce_session *s,
    const struct atlas_r10_mmc_quiesce_ops *o,int pinned_images_verified,int no_further_mmc_commands){
    struct atlas_r10_mmc_sample a,b,expect;
    enum atlas_r10_mmc_state state;
    if(!s||s->started)return -1;
    s->started=1;
    if(!o||!o->context||!o->observe||!o->clear_enable||
       pinned_images_verified!=1||no_further_mmc_commands!=1)return -2;
    if(pair(o,&a,&b))return -3;
    state=atlas_r10_mmc_idle(&a,&b);
    if(state==ATLAS_MMC_IDLE_INTERNAL_DISABLED)return 0;
    if(state!=ATLAS_MMC_IDLE_INTERNAL_ENABLED)return -4;
    // No command or reset is issued. Both actual enable fields must be
    // clear, with exact otherwise unchanged stable observations between
    // the writes. The temporary mixed-enable state is never proof of idle.
    expect=a;expect.bmod&=~BIT(7);
    if(o->clear_enable(o->context,ATLAS_R10_MMC_BMOD,a.bmod,expect.bmod))return -5;
    if(pair(o,&a,&b)||!same(&a,&expect))return -6;
    expect.ctrl&=~BIT(25);
    if(o->clear_enable(o->context,ATLAS_R10_MMC_CTRL,a.ctrl,expect.ctrl))return -7;
    if(pair(o,&a,&b)||!same(&a,&expect)||atlas_r10_mmc_idle(&a,&b)!=ATLAS_MMC_IDLE_INTERNAL_DISABLED)return -8;
    return 0;
}
