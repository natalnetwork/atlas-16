/* MIT — boot-scoped authority policy. No real device accesses here. */
#include "atlas_hps_lifetime_core.h"
#ifdef __KERNEL__
#include <linux/string.h>
#else
#include <string.h>
#endif

static int zero(const void *p,size_t n)
{
    const __u8 *b=p;__u8 any=0;
    for(size_t i=0;i<n;++i)any|=b[i];
    return any==0;
}
static int current(const struct atlas_lifetime_core *a,const struct atlas_lifetime_ticket *t)
{
    return a&&t&&a->initialized&&a->phase!=AL_IDLE&&t->event&&
        t->event==a->receipt.event&&t->owner==a->provider.context;
}
int atlas_lifetime_init(struct atlas_lifetime_core *a,const __u8 boot[16])
{
    if(!a||!boot||a->initialized||zero(boot,16))return -1;
    memset(a,0,sizeof *a);memcpy(a->boot,boot,16);a->initialized=1;
    return 0;
}
int atlas_lifetime_claim(struct atlas_lifetime_core *a,const struct atlas_lifetime_provider *p,
    const __u8 image[32],const __u8 map[32],const __u8 session[16],struct atlas_lifetime_ticket *out)
{
    if(!out)return -1;
    memset(out,0,sizeof *out);
    if(!a||!a->initialized||a->phase!=AL_IDLE||a->last_event==(__u64)-1||
       !p||!p->context||!p->observe||!p->read32||!p->write32||!p->revoke||
       !image||!map||!session||zero(image,32)||zero(map,32)||zero(session,16))return -1;
    a->provider=*p;a->receipt.event=++a->last_event;
    memcpy(a->receipt.kernel_boot,a->boot,16);memcpy(a->receipt.bitstream,image,32);
    memcpy(a->receipt.qsys_map,map,32);memcpy(a->receipt.exclusive_session,session,16);
    a->bound=0;a->nonfresh=0;a->phase=AL_CLAIMED;
    out->owner=p->context;out->event=a->receipt.event;return 0;
}
void atlas_lifetime_fence(struct atlas_lifetime_core *a,const struct atlas_lifetime_ticket *t)
{
    if(current(a,t)&&a->phase!=AL_FENCED){
        a->phase=AL_FENCED;
        a->provider.revoke(a->provider.context);
    }
}
static int fail(struct atlas_lifetime_core *a,const struct atlas_lifetime_ticket *t)
{atlas_lifetime_fence(a,t);return -1;}
static int witness(struct atlas_lifetime_core *a,struct atlas_lifetime_evidence *e)
{
    memset(e,0,sizeof *e);
    return !a->provider.observe(a->provider.context,e)&&
        !memcmp(e->qsys_map,a->receipt.qsys_map,32);
}
static int image_matches(const struct atlas_lifetime_core *a,const struct atlas_lifetime_evidence *e)
{return !memcmp(e->bitstream,a->receipt.bitstream,32);}
static int exact(struct atlas_lifetime_core *a,__u32 flags)
{
    struct atlas_lifetime_evidence e;
    for(unsigned i=0;i<2;++i)
        if(!witness(a,&e)||e.flags!=flags||((flags&ALW_IMAGE)&&!image_matches(a,&e)))return 0;
    return 1;
}
int atlas_lifetime_step(struct atlas_lifetime_core *a,const struct atlas_lifetime_ticket *t,enum atlas_lifetime_phase next)
{
    __u32 flags=0;
    if(!current(a,t)||a->phase==AL_FENCED)return -1;
    switch(next){
    case AL_ASSERTED:if(a->phase==AL_CLAIMED)flags=ALW_RESET;break;
    case AL_CONFIGURED:if(a->phase==AL_ASSERTED)flags=ALW_CONFIG;break;
    case AL_LIVE:if(a->phase==AL_CONFIGURED)flags=ALW_LIVE|ALW_VIRGIN;break;
    default:break;
    }
    if(!flags||!exact(a,flags))return fail(a,t);
    a->phase=next;return 0;
}
int atlas_lifetime_verify_asserted(struct atlas_lifetime_core *a,const struct atlas_lifetime_ticket *t)
{
    if(!current(a,t)||a->phase!=AL_ASSERTED)return -1;
    if(!exact(a,ALW_RESET))return fail(a,t);
    return 0;
}
int atlas_lifetime_bind(struct atlas_lifetime_core *a,const struct atlas_lifetime_ticket *t,struct atlas_kio_pins *pins)
{
    if(!pins)return -1;
    memset(pins,0,sizeof *pins);
    if(!current(a,t)||a->phase!=AL_LIVE||a->bound)return -1;
    if(!exact(a,ALW_LIVE|ALW_VIRGIN))return fail(a,t);
    memcpy(pins->kernel_boot,a->boot,16);memcpy(pins->bitstream,a->receipt.bitstream,32);
    memcpy(pins->qsys_map,a->receipt.qsys_map,32);a->bound=1;return 0;
}
static int available(const struct atlas_lifetime_core *a,const struct atlas_lifetime_ticket *t)
{return current(a,t)&&a->phase==AL_LIVE&&a->bound==1;}
int atlas_lifetime_observe(struct atlas_lifetime_core *a,const struct atlas_lifetime_ticket *t,struct atlas_kio_snapshot *s)
{
    struct atlas_lifetime_evidence e;int fresh;
    if(!s)return -1;
    memset(s,0,sizeof *s);
    if(!available(a,t))return -1;
    if(!witness(a,&e)||!image_matches(a,&e)||
       (e.flags&~ALW_VIRGIN)!=ALW_LIVE)return fail(a,t);
    fresh=!!(e.flags&ALW_VIRGIN);
    if(a->nonfresh&&fresh)return fail(a,t);
    if(!fresh)a->nonfresh=1;
    s->receipt=a->receipt;s->flags=ATLAS_KIO_REQUIRED|(fresh?ATLAS_KIO_FRESH_RESET:0);return 0;
}
/* Only callable by the protected transport, which already bounds
 * register direction/word. The outer mutex prevents a concurrent
 * software fence/owner transition during this bounded effect. A physical
 * asynchronous loss must be independently latched and will be detected
 * by the bracketing transport observations. Never replay a failed MMIO. */
int atlas_lifetime_read(struct atlas_lifetime_core *a,const struct atlas_lifetime_ticket *t,__u32 port,__u32 word,__u32 *out)
{
    __u32 v=0;
    if(!out)return -1;
    *out=0;
    if(!available(a,t))return -1;
    if(a->provider.read32(a->provider.context,port,word,&v))return fail(a,t);
    *out=v;return 0;
}
int atlas_lifetime_write(struct atlas_lifetime_core *a,const struct atlas_lifetime_ticket *t,__u32 port,__u32 word,__u32 v)
{
    if(!available(a,t))return -1;
    if(a->provider.write32(a->provider.context,port,word,v))return fail(a,t);
    return 0;
}
int atlas_lifetime_detach(struct atlas_lifetime_core *a,const struct atlas_lifetime_ticket *t)
{
    if(!current(a,t)||a->phase!=AL_FENCED||a->bound!=1)return -1;
    a->bound=2;return 0;
}
int atlas_lifetime_retire(struct atlas_lifetime_core *a,const struct atlas_lifetime_ticket *t)
{
    if(!current(a,t)||a->phase!=AL_FENCED||a->bound==1||!exact(a,ALW_WITHDRAW))return -1;
    /* Do not reset the boot identity or counter. Even a failed claim
     * consumes an event. No owner may return until separately witnessed
     * isolation and drain (not merely asserted reset). */
    memset(&a->provider,0,sizeof a->provider);memset(&a->receipt,0,sizeof a->receipt);
    a->bound=0;a->nonfresh=0;a->phase=AL_IDLE;return 0;
}
