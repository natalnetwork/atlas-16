/* MIT — source-only ordered and rollback-safe resource ownership. */
#include "atlas_hps_r8_window_lease.h"
static const struct atlas_kio_resource exact[5]={
 {1,0xff240000u,256},{2,0xff240880u,128},{3,0xff240400u,1024},
 {4,0xff240800u,128},{5,0xff240900u,128}
};
static void withdraw(struct atlas_r8_window_lease *l)
{
 for(unsigned i=ATLAS_KIO_MAP_WINDOWS;i>0;--i){
  struct atlas_r8_window_slot *s=&l->slots[i-1];
  if(s->mapping){l->ops.unmap(l->ops.context,&s->resource,s->mapping);s->mapping=0;}
  if(s->reserved){l->ops.release(l->ops.context,&s->resource,s->reserved);s->reserved=0;}
 }
 l->live=0;
}
int atlas_r8_window_open(struct atlas_r8_window_lease *l,const struct atlas_kio_resource *r,size_t n,const struct atlas_r8_window_ops *o)
{
 __u32 seen=0;
 if(!l||l->attempted||l->live||!r||n!=ATLAS_KIO_MAP_WINDOWS||!o||!o->context||
    !o->eligible||!o->reserve||!o->map||!o->unmap||!o->release)return -1;
 for(unsigned i=0;i<ATLAS_KIO_MAP_WINDOWS;++i){
  const struct atlas_kio_resource *x=&r[i];unsigned p=x->port;
  if(!p||p>ATLAS_KIO_MAP_WINDOWS||(seen&(1u<<(p-1)))||
     x->base!=exact[p-1].base||x->span!=exact[p-1].span)return -1;
  seen|=1u<<(p-1);
 }
 if(seen!=31||o->eligible(o->context))return -1;
 l->ops=*o;l->attempted=1;
 for(unsigned i=0;i<ATLAS_KIO_MAP_WINDOWS;++i){
  struct atlas_r8_window_slot *s=&l->slots[i];
  s->resource=exact[i];s->reserved=0;s->mapping=0;
  if(o->reserve(o->context,&s->resource,&s->reserved)||!s->reserved||
     o->map(o->context,&s->resource,&s->mapping)||!s->mapping){
     withdraw(l);return -1;
  }
 }
 if(o->eligible(o->context)){withdraw(l);return -1;}
 l->live=1;return 0;
}
int atlas_r8_window_close(struct atlas_r8_window_lease *l)
{
 if(!l||!l->attempted||!l->live||l->ops.eligible(l->ops.context))return -1;
 withdraw(l);return 0;
}
