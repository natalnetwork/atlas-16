/* Bounded no-aperture bridge-toggle diagnostic policy only. */
#include "atlas_hps_lw_diag.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
struct f {
    enum atlas_r8_bridge_scope scope;
    __u32 facts,gpo,gpi;
    unsigned actions,checks,gpchecks,gpwrites,fences;
    unsigned fail_check,fail_gp,fail_action,stale_action,wrong_after,fact_loss_at,scope_loss_at,profile_loss_after;
    unsigned seen_open,seen_close;
};
static int observe(void *p,enum atlas_r8_bridge_scope *s,__u32 *facts){
    struct f *f=p;++f->checks;
    if(f->checks==f->fact_loss_at)f->facts&=~ATLAS_LW_DIAG_NO_APERTURE;
    if(f->checks==f->scope_loss_at)f->scope=AB_R8_LW_DDR_BITS;
    *s=f->scope;*facts=f->facts;
    if(f->checks==f->fail_check)return -1;
    return 0;
}
static int safe(void *p){
    struct f *f=p;return ++f->gpchecks!=f->fail_gp;
}
static int rd_out(void *p,__u32 *v){*v=((struct f*)p)->gpo;return 0;}
static int rd_in(void *p,__u32 *v){*v=((struct f*)p)->gpi;return 0;}
static int wr(void *p,__u32 v){struct f *f=p;assert(v==(f->gpo^1u));f->gpo=v;f->gpwrites++;return 0;}
static int pause_cb(void *p){struct f *f=p;f->gpi=ATLAS_GP_SIGNATURE|(f->gpo<<23)|(ATLAS_GP_HELD_PROFILE^(f->profile_loss_after&&f->actions==f->profile_loss_after?1u:0u));return 0;}
static int effect(void *p,enum atlas_lw_diag_action a){
    struct f *f=p;f->actions++;
    if(a==ATLAS_LW_DIAG_OPEN){assert(f->scope==AB_R8_ISOLATED_BITS&&!f->seen_open);f->seen_open++;}
    else{assert(a==ATLAS_LW_DIAG_CLOSE&&f->scope==AB_R8_LW_ONLY_BITS&&f->seen_open==1&&!f->seen_close);f->seen_close++;}
    if(f->actions==f->fail_action)return -1;
    if(f->actions==f->stale_action)return 0;
    f->scope=a==ATLAS_LW_DIAG_OPEN?AB_R8_LW_ONLY_BITS:AB_R8_ISOLATED_BITS;
    if(f->actions==f->wrong_after)f->scope=AB_R8_LW_DDR_BITS;
    return 0;
}
static void fence(void *p){((struct f*)p)->fences++;}
static struct atlas_lw_diag_ops ops(struct f *f){
    return (struct atlas_lw_diag_ops){.context=f,.observe=observe,.effect=effect,.fence=fence,
           .gp={f,safe,rd_out,rd_in,wr,pause_cb}};
}
static void reset(struct f *f,struct atlas_lw_diag *d){
    memset(f,0,sizeof *f);memset(d,0,sizeof *d);
    f->scope=AB_R8_ISOLATED_BITS;f->facts=ATLAS_LW_DIAG_REQUIRED;
}
static void rejected(struct f *f,struct atlas_lw_diag *d,struct atlas_lw_diag_ops *o){
    unsigned n=f->actions,g=f->gpwrites;
    assert(f->fences==1&&atlas_lw_diag_once(d,o)!=0&&f->actions==n&&f->gpwrites==g&&f->fences==1);
}
int main(void){
    struct f f;struct atlas_lw_diag d;struct atlas_lw_diag_ops o=ops(&f);
    reset(&f,&d);assert(!atlas_lw_diag_once(&d,&o));assert(f.actions==2&&f.scope==AB_R8_ISOLATED_BITS&&f.seen_open==1&&f.seen_close==1&&!f.fences);
    assert(f.gpwrites==12);unsigned checks=f.checks,gp=f.gpchecks,n=1;assert(checks==195&&gp==188);
    assert(atlas_lw_diag_once(&d,&o)!=0&&f.actions==2&&f.gpwrites==12&&!f.fences);
    for(unsigned bit=1;bit<=ATLAS_LW_DIAG_REQUIRED;bit<<=1){
        if(!(bit&ATLAS_LW_DIAG_REQUIRED))continue;
        reset(&f,&d);f.facts&=~bit;assert(atlas_lw_diag_once(&d,&o)!=0&&f.actions==0&&f.gpwrites==0);rejected(&f,&d,&o);n++;
    }
    reset(&f,&d);f.facts|=1u<<31;assert(atlas_lw_diag_once(&d,&o)!=0&&f.actions==0);rejected(&f,&d,&o);n++;
    for(int sc=AB_R8_INVALID;sc<=AB_R8_LW_DDR_BITS;sc++){
        if(sc==AB_R8_ISOLATED_BITS)continue;
        reset(&f,&d);f.scope=(enum atlas_r8_bridge_scope)sc;
        assert(atlas_lw_diag_once(&d,&o)!=0&&f.actions==0);rejected(&f,&d,&o);n++;
    }
    for(unsigned i=1;i<=checks;i++){
        reset(&f,&d);f.fail_check=i;assert(atlas_lw_diag_once(&d,&o)!=0);rejected(&f,&d,&o);n++;
    }
    for(unsigned i=1;i<=checks;i++){
        reset(&f,&d);f.fact_loss_at=i;assert(atlas_lw_diag_once(&d,&o)!=0);rejected(&f,&d,&o);n++;
        reset(&f,&d);f.scope_loss_at=i;assert(atlas_lw_diag_once(&d,&o)!=0);rejected(&f,&d,&o);n++;
    }
    for(unsigned i=1;i<=gp;i++){
        reset(&f,&d);f.fail_gp=i;assert(atlas_lw_diag_once(&d,&o)!=0);rejected(&f,&d,&o);n++;
    }
    for(unsigned i=1;i<=2;i++){
        reset(&f,&d);f.fail_action=i;assert(atlas_lw_diag_once(&d,&o)!=0&&f.actions==i);rejected(&f,&d,&o);n++;
        reset(&f,&d);f.stale_action=i;assert(atlas_lw_diag_once(&d,&o)!=0&&f.actions==i);rejected(&f,&d,&o);n++;
        reset(&f,&d);f.wrong_after=i;assert(atlas_lw_diag_once(&d,&o)!=0&&f.actions==i);rejected(&f,&d,&o);n++;
        reset(&f,&d);f.profile_loss_after=i;assert(atlas_lw_diag_once(&d,&o)!=0&&f.actions==i);rejected(&f,&d,&o);n++;
    }
    printf("PASS %u one-shot LW diagnostic groups; %u independent observations and %u GP callbacks, no real bridge/aperture action\n",n,checks,gp);
}
