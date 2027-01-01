/* MIT — ordered bridge policy; no hardware operations here. */
#include "atlas_hps_r8_bridge_transition.h"
static void fence(struct atlas_r8_bridge_session *s)
{
 if(!s->fenced){s->fenced=1;s->ops.revoke(s->ops.context);}
}
int atlas_r8_bridge_begin(struct atlas_r8_bridge_session *s,const struct atlas_r8_bridge_ops *o)
{
 enum atlas_r8_bridge_scope scope=AB_R8_INVALID;__u32 facts=0;
 if(!s||s->initialized||s->fenced||!o||!o->context||!o->observe||!o->effect||!o->revoke)return -1;
 if(o->observe(o->context,&scope,&facts)||scope!=AB_R8_ISOLATED_BITS||facts!=AB_R8_REQUIRED)return -1;
 s->ops=*o;s->scope=scope;s->initialized=1;return 0;
}
int atlas_r8_bridge_step(struct atlas_r8_bridge_session *s,enum atlas_r8_bridge_scope next)
{
 enum atlas_r8_bridge_scope actual=AB_R8_INVALID;__u32 facts=0;
 enum atlas_r8_bridge_action action=AB_R8_NO_ACTION;
 if(!s||!s->initialized||s->fenced)return -1;
 if(s->scope==AB_R8_ISOLATED_BITS&&next==AB_R8_LW_ONLY_BITS)action=AB_R8_OPEN_LW;
 else if(s->scope==AB_R8_LW_ONLY_BITS&&next==AB_R8_LW_DDR_BITS)action=AB_R8_OPEN_DDR;
 else if(s->scope==AB_R8_LW_DDR_BITS&&next==AB_R8_LW_ONLY_BITS)action=AB_R8_CLOSE_DDR;
 else if(s->scope==AB_R8_LW_ONLY_BITS&&next==AB_R8_ISOLATED_BITS)action=AB_R8_CLOSE_LW;
 if(action==AB_R8_NO_ACTION)return -1;
 if(s->ops.observe(s->ops.context,&actual,&facts)||actual!=s->scope||
    (facts&AB_R8_CRITICAL)!=AB_R8_CRITICAL||(facts&~AB_R8_REQUIRED)){
     fence(s);return -1;
 }
 /* Ordinary lack of quiescence is not authorization to force reset. */
 if(facts!=AB_R8_REQUIRED)return -1;
 if(s->ops.effect(s->ops.context,action)){
     fence(s);return -1;
 }
 actual=AB_R8_INVALID;facts=0;
 if(s->ops.observe(s->ops.context,&actual,&facts)||actual!=next||facts!=AB_R8_REQUIRED){
     fence(s);return -1;
 }
 s->scope=next;return 0;
}
