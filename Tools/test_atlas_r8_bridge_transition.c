/* Host-only provider reference: no actual driver or bridge access. */
#include "atlas_hps_r8_bridge_transition.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
struct fixture {
    enum atlas_r8_bridge_scope scope;
    unsigned facts,reads,effects,revokes,fail_effect,stale_after,fail_observe,lose_after;
    enum atlas_r8_bridge_action last;
};
static int observe(void *p,enum atlas_r8_bridge_scope *s,__u32 *facts){
    struct fixture *f=p;f->reads++;*s=f->scope;*facts=f->facts;return f->fail_observe?-1:0;
}
static int effect(void *p,enum atlas_r8_bridge_action action){
    struct fixture *f=p;f->last=action;f->effects++;
    if(f->fail_effect)return -1;
    if(f->stale_after)return 0;
    if(f->lose_after)f->facts&=~AB_R8_CONTINUITY;
    switch(action){
    case AB_R8_OPEN_LW:f->scope=AB_R8_LW_ONLY_BITS;break;
    case AB_R8_OPEN_DDR:f->scope=AB_R8_LW_DDR_BITS;break;
    case AB_R8_CLOSE_DDR:f->scope=AB_R8_LW_ONLY_BITS;break;
    case AB_R8_CLOSE_LW:f->scope=AB_R8_ISOLATED_BITS;break;
    default:assert(0);
    }
    return 0;
}
static void revoke(void *p){((struct fixture*)p)->revokes++;}
static void reset(struct atlas_r8_bridge_session *s,struct fixture *f){
    memset(s,0,sizeof *s);memset(f,0,sizeof *f);f->scope=AB_R8_ISOLATED_BITS;f->facts=AB_R8_REQUIRED;
}
int main(void){
    struct atlas_r8_bridge_session s;struct fixture f;
    struct atlas_r8_bridge_ops o={&f,observe,effect,revoke};
    reset(&s,&f);assert(!atlas_r8_bridge_begin(&s,&o));assert(!f.effects);
    assert(atlas_r8_bridge_step(&s,AB_R8_LW_DDR_BITS)<0&&f.effects==0);
    assert(!atlas_r8_bridge_step(&s,AB_R8_LW_ONLY_BITS)&&f.last==AB_R8_OPEN_LW&&f.effects==1);
    assert(!atlas_r8_bridge_step(&s,AB_R8_LW_DDR_BITS)&&f.last==AB_R8_OPEN_DDR&&f.effects==2);
    assert(atlas_r8_bridge_step(&s,AB_R8_ISOLATED_BITS)<0&&f.effects==2);
    assert(!atlas_r8_bridge_step(&s,AB_R8_LW_ONLY_BITS)&&f.last==AB_R8_CLOSE_DDR&&f.effects==3);
    assert(!atlas_r8_bridge_step(&s,AB_R8_ISOLATED_BITS)&&f.last==AB_R8_CLOSE_LW&&f.effects==4);
    assert(!f.revokes);
    for(unsigned bit=1;bit<=AB_R8_REQUIRED;bit<<=1){
        if(!(AB_R8_REQUIRED&bit))continue;
        reset(&s,&f);assert(!atlas_r8_bridge_begin(&s,&o));f.facts&=~bit;
        assert(atlas_r8_bridge_step(&s,AB_R8_LW_ONLY_BITS)<0&&!f.effects);
    }
    reset(&s,&f);assert(!atlas_r8_bridge_begin(&s,&o));f.scope=AB_R8_OTHER;
    assert(atlas_r8_bridge_step(&s,AB_R8_LW_ONLY_BITS)<0&&f.revokes==1&&!f.effects);
    f.scope=AB_R8_ISOLATED_BITS;assert(atlas_r8_bridge_step(&s,AB_R8_LW_ONLY_BITS)<0&&f.revokes==1);
    reset(&s,&f);assert(!atlas_r8_bridge_begin(&s,&o));f.stale_after=1;
    assert(atlas_r8_bridge_step(&s,AB_R8_LW_ONLY_BITS)<0&&f.effects==1&&f.revokes==1);
    assert(atlas_r8_bridge_step(&s,AB_R8_LW_ONLY_BITS)<0&&f.effects==1);
    reset(&s,&f);assert(!atlas_r8_bridge_begin(&s,&o));f.fail_effect=1;
    assert(atlas_r8_bridge_step(&s,AB_R8_LW_ONLY_BITS)<0&&f.effects==1&&f.revokes==1);
    reset(&s,&f);assert(!atlas_r8_bridge_begin(&s,&o));f.lose_after=1;
    assert(atlas_r8_bridge_step(&s,AB_R8_LW_ONLY_BITS)<0&&f.effects==1&&f.revokes==1);
    reset(&s,&f);assert(!atlas_r8_bridge_begin(&s,&o));f.fail_observe=1;
    assert(atlas_r8_bridge_step(&s,AB_R8_LW_ONLY_BITS)<0&&!f.effects&&f.revokes==1);
    reset(&s,&f);assert(!atlas_r8_bridge_begin(&s,&o));assert(atlas_r8_bridge_begin(&s,&o)<0);
    puts("PASS ordered bridge transitions, every missing witness refused, effect failures fence without retry");
}
