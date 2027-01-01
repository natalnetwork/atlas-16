// SPDX-License-Identifier: GPL-2.0-only
/* Bounded one-shot observation protocol, no bridge or fabric-window access. */
#include "atlas_hps_gp_observer.h"
static int safe(const struct atlas_gp_ops *o){return o->safe(o->context)==1;}
static int read_checked(const struct atlas_gp_ops *o,int (*read)(void *,__u32 *),__u32 *v)
{return safe(o)&&!read(o->context,v)&&safe(o);}
static int pause_checked(const struct atlas_gp_ops *o)
{return safe(o)&&!o->pause(o->context)&&safe(o);}
int atlas_gp_observe(const struct atlas_gp_ops *o,struct atlas_gp_result *r)
{
 struct atlas_gp_result result={{0,0,0},0};__u32 v,w,req;unsigned i,n;
 if(!r)return -1;
 *r=result;
 if(!o||!o->context||!o->safe||!o->read_gpi||!o->read_gpo||!o->write_gpo||!o->pause)return -1;
 /* Fresh configuration only. Never infer live liveness from old GP state. */
 if(!read_checked(o,o->read_gpo,&v)||v||!read_checked(o,o->read_gpi,&v)||v)return -1;
 for(i=0;i<3;i++){
  req=(i&1u)^1u;
  if(!safe(o)||o->write_gpo(o->context,req)||!safe(o)||!read_checked(o,o->read_gpo,&v)||v!=req)return -1;
  for(n=0;n<ATLAS_GP_MAX_POLLS;n++){
   if(!pause_checked(o)||!read_checked(o,o->read_gpi,&v))return -1;
   if(!v&&i==0)continue;
   if((v&0xff000000u)!=ATLAS_GP_SIGNATURE)return -1;
   if(!!(v&ATLAS_GP_ACK)!=req)continue;
   if(!pause_checked(o)||!read_checked(o,o->read_gpi,&w)||w!=v||!read_checked(o,o->read_gpo,&w)||w!=req)return -1;
   result.flags[i]=v&ATLAS_GP_FLAG_MASK;result.samples++;
   break;
  }
  if(n==ATLAS_GP_MAX_POLLS)return -1;
 }
 if(!safe(o))return -1;
 *r=result;return 0;
}
