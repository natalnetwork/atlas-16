/* MIT — one-shot pinned image verification; no hardware in this core. */
#include "atlas_hps_image_core.h"
#ifdef __KERNEL__
#include <linux/string.h>
#else
#include <string.h>
#endif
enum {IMAGE_EMPTY,IMAGE_READY,IMAGE_TRIED,IMAGE_LOADED,IMAGE_FENCED};
static int zero(const __u8 *p){__u8 any=0;for(unsigned i=0;i<32;++i)any|=p[i];return any==0;}
int atlas_image_init(struct atlas_image_core *c,const __u8 pin[32],size_t n)
{
    if(!c||!pin||c->phase||!n||n>ATLAS_RBF_MAX||n%4||zero(pin))return -1;
    memcpy(c->pin,pin,32);c->size=n;c->phase=IMAGE_READY;return 0;
}
static int exact(const struct atlas_image_core *c,const struct atlas_image_ops *o,const __u8 *b,size_t n)
{
    __u8 digest[32]={0};
    return !o->sha256(o->context,b,n,digest)&&!memcmp(digest,c->pin,32);
}
void atlas_image_fence(struct atlas_image_core *c){if(c)c->phase=IMAGE_FENCED;}
int atlas_image_program(struct atlas_image_core *c,const struct atlas_image_ops *o,const __u8 *b,size_t n)
{
    if(!c||c->phase!=IMAGE_READY)return -1;
    c->phase=IMAGE_TRIED; /* consumed even if validation fails */
    if(!o||!o->sha256||!o->program||!o->safe||!o->operating||!b||n!=c->size||
       !exact(c,o,b,n)||o->safe(o->context)!=1||o->program(o->context,b,n)||o->safe(o->context)!=1||
       o->operating(o->context)!=1||!exact(c,o,b,n)||o->operating(o->context)!=1){
        atlas_image_fence(c);return -1;
    }
    c->phase=IMAGE_LOADED;return 0;
}
int atlas_image_observe(struct atlas_image_core *c,const struct atlas_image_ops *o,__u8 out[32])
{
    if(!out)return -1;
    memset(out,0,32);
    if(!c||c->phase!=IMAGE_LOADED)return -1;
    if(!o||!o->operating||o->operating(o->context)!=1){atlas_image_fence(c);return -1;}
    memcpy(out,c->pin,32);return 0;
}
int atlas_image_merge_witness(struct atlas_image_core *c,const struct atlas_image_ops *o,
    struct atlas_lifetime_evidence *e,int include_image)
{
    if(!e)return -1;
    if((e->flags&ALW_IMAGE)||!zero(e->bitstream)||(include_image!=0&&include_image!=1)||
       (include_image&&atlas_image_observe(c,o,e->bitstream))){
        memset(e,0,sizeof *e);atlas_image_fence(c);return -1;
    }
    if(include_image)e->flags|=ALW_IMAGE;
    return 0;
}
