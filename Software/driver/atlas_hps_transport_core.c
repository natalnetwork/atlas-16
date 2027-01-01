/* MIT — portable kernel-side transport policy, no mapping or device IO. */
#include "atlas_hps_transport_core.h"
#include "atlas_hps_continuity_policy.h"
#include "atlas_hps_resource_map.h"
#ifdef __KERNEL__
#include <linux/string.h>
#else
#include <string.h>
#endif

/* These checks also compile inside the real 32-bit ARM kernel build. */
_Static_assert(sizeof(struct atlas_kio_word)==32,"word ABI");
_Static_assert(sizeof(struct atlas_kio_receipt)==104,"receipt ABI");
_Static_assert(sizeof(struct atlas_kio_receipt_request)==128,"request ABI");
_Static_assert(sizeof(struct atlas_kio_control)==16,"control ABI");
_Static_assert(__builtin_offsetof(struct atlas_kio_receipt_request,receipt)==8,"receipt offset");
_Static_assert(ATLAS_KIO_READ==0xc020a701ul,"read ioctl");
_Static_assert(ATLAS_KIO_WRITE==0x4020a702ul,"write ioctl");
_Static_assert(ATLAS_KIO_RECEIPT==0xc080a703ul,"receipt ioctl");
_Static_assert(ATLAS_KIO_REVOKE==0x4010a704ul,"revoke ioctl");

enum {UNINITIALIZED,NEW,OPEN,DEAD};
static int zero(const void *p,size_t n)
{
    const __u8 *b=p;__u8 all=0;
    for(size_t i=0;i<n;++i)all|=b[i];
    return all==0;
}
static int lost(struct atlas_kio_core *c)
{
    if(c->state==NEW||c->state==OPEN){c->state=DEAD;c->backend.revoke(c->backend.context);}
    return ATLAS_KIO_FAULT;
}
static int known(const struct atlas_kio_core *c,const struct atlas_kio_snapshot *s)
{
    const struct atlas_kio_receipt *r=&s->receipt;
    return (s->flags&ATLAS_KIO_REQUIRED)==ATLAS_KIO_REQUIRED&&
        !(s->flags&~(ATLAS_KIO_REQUIRED|ATLAS_KIO_FRESH_RESET))&&r->event&&
        !zero(r->exclusive_session,sizeof r->exclusive_session)&&
        !memcmp(r->kernel_boot,c->pins.kernel_boot,sizeof r->kernel_boot)&&
        !memcmp(r->bitstream,c->pins.bitstream,sizeof r->bitstream)&&
        !memcmp(r->qsys_map,c->pins.qsys_map,sizeof r->qsys_map);
}
static int sample(struct atlas_kio_core *c,struct atlas_kio_snapshot *s)
{
    memset(s,0,sizeof *s);
    return !c->backend.observe(c->backend.context,s)&&known(c,s);
}
static int current(struct atlas_kio_core *c,struct atlas_kio_snapshot *s)
{
    if(c->continuity&&atlas_continuity_probe(c->continuity)!=ATLAS_KIO_OK)return 0;
    if(c->continuity&&c->continuity->nonfresh)c->seen_nonfresh=1;
    if(!sample(c,s)||memcmp(&s->receipt,&c->receipt,sizeof c->receipt)||
       (c->seen_nonfresh&&(s->flags&ATLAS_KIO_FRESH_RESET)))return 0;
    if(!(s->flags&ATLAS_KIO_FRESH_RESET))c->seen_nonfresh=1;
    return 1;
}
static int initial_ports(struct atlas_kio_core *c)
{
    /* All are side-effect-free read-only initial registers. Exact
     * profile, held/drained/no active request, virgin sequence and
     * independent nonce/domain witnesses. Never issue a reset here. */
    static const struct {__u32 port,word,value;} fields[]={
        {ATLAS_KIO_AFSM,0,0x4d534641u},{ATLAS_KIO_AFSM,1,3},
        {ATLAS_KIO_AFSM,2,0x2032bu},{ATLAS_KIO_AFSM,3,1},
        {ATLAS_KIO_AFSM,10,0},{ATLAS_KIO_AFSM,11,0},{ATLAS_KIO_AFSM,17,0},
        {ATLAS_KIO_AFSM,18,7},{ATLAS_KIO_AFSM,19,15},
        {ATLAS_KIO_ATB2,0,0x41544232u},{ATLAS_KIO_ATB2,2,0x41544f32u}
    };
    for(unsigned round=0;round<2;++round)
        for(unsigned i=0;i<sizeof fields/sizeof *fields;++i){
            __u32 v=0;
            if(c->continuity&&fields[i].port==ATLAS_KIO_AFSM&&fields[i].word==1){
                if(c->backend.read32(c->backend.context,fields[i].port,fields[i].word,&v)||v!=c->profile)return 0;
            }else if(c->backend.read32(c->backend.context,fields[i].port,fields[i].word,&v)||v!=fields[i].value)return 0;
        }
    return 1;
}
int atlas_kio_core_init_profile(struct atlas_kio_core *c,const struct atlas_kio_pins *pins,const struct atlas_kio_backend *b,
    __u32 profile,struct atlas_continuity_policy *policy)
{
    if(!c||!pins||!b||!b->observe||!b->read32||!b->write32||!b->revoke||
       zero(pins->kernel_boot,16)||zero(pins->bitstream,32)||zero(pins->qsys_map,32))return ATLAS_KIO_INVALID;
    if(profile!=ATLAS_KIO_ADMIN_V3&&profile!=ATLAS_KIO_ADMIN_V4&&profile!=ATLAS_KIO_ADMIN_V5)return ATLAS_KIO_INVALID;
    if((profile==ATLAS_KIO_ADMIN_V3&&policy)||(profile>=ATLAS_KIO_ADMIN_V4&&(!policy||!zero(policy,sizeof *policy))))return ATLAS_KIO_INVALID;
    memset(c,0,sizeof *c);c->pins=*pins;c->backend=*b;c->state=NEW;c->continuity=policy;c->profile=profile;return ATLAS_KIO_OK;
}
int atlas_kio_core_init(struct atlas_kio_core *c,const struct atlas_kio_pins *pins,const struct atlas_kio_backend *b)
{return atlas_kio_core_init_profile(c,pins,b,ATLAS_KIO_ADMIN_V3,NULL);}
/* The private guard must revoke through the same sticky core so a
 * failed helper and outer dispatch never request two software revokes. */
static int continuity_observe(void *context,struct atlas_kio_snapshot *s)
{struct atlas_kio_core *c=context;return c->backend.observe(c->backend.context,s);}
static int continuity_read(void *context,__u32 p,__u32 w,__u32 *v)
{struct atlas_kio_core *c=context;return c->backend.read32(c->backend.context,p,w,v);}
static int continuity_write(void *context,__u32 p,__u32 w,__u32 v)
{struct atlas_kio_core *c=context;return c->backend.write32(c->backend.context,p,w,v);}
static void continuity_revoke(void *context){(void)lost(context);}
int atlas_kio_core_open(struct atlas_kio_core *c,const void *token)
{
    if(!c||!token)return ATLAS_KIO_INVALID;
    if(c->state!=NEW)return ATLAS_KIO_DENIED;
    struct atlas_kio_snapshot a,b;
    if(!sample(c,&a)||!(a.flags&ATLAS_KIO_FRESH_RESET)||!initial_ports(c)||
       !sample(c,&b)||a.flags!=b.flags||memcmp(&a.receipt,&b.receipt,sizeof a.receipt))return lost(c);
    c->receipt=a.receipt;
    if(c->continuity){
        const struct atlas_kio_backend guard={c,continuity_observe,continuity_read,continuity_write,continuity_revoke};
        if(atlas_continuity_bind_profile(c->continuity,&guard,&c->receipt,c->profile)!=ATLAS_KIO_OK)return lost(c);
    }
    c->file_token=token;c->state=OPEN;return ATLAS_KIO_OK;
}
static int range(__u32 w,__u32 first,__u32 last){return w>=first&&w<=last;}
static int allowed(const struct atlas_kio_core *c,__u32 port,__u32 word,int write)
{
    /* Deliberately omit ATB2 CLR: an uncertain loader transport is
     * permanently fenced, never recovered via a user-issued clear. */
    if(c->profile==ATLAS_KIO_ADMIN_V5&&port==ATLAS_KIO_AFSM&&word>=23)
        return write?range(word,25,27):(word==23||word==24||range(word,28,30));
    switch(port){
    case ATLAS_KIO_ATB2:
        return write?(range(word,16,28)||range(word,33,36)):(word<=15||range(word,30,32));
    case ATLAS_KIO_AFSM:
        return write?range(word,4,9):(word<=3||range(word,10,19));
    case ATLAS_KIO_AFSB:
        return write?(range(word,8,19)||range(word,32,62)):(word<=3||range(word,20,30)||range(word,32,172));
    case ATLAS_KIO_AFGE:
        return write?(range(word,8,14)||range(word,16,19)):(word<=3||range(word,20,27));
    case ATLAS_KIO_ADW1:
        return write?(word==2||word==15):(word<=1||range(word,3,14));
    default:return 0;
    }
}
static int same_file(const struct atlas_kio_core *c,const void *token)
{return c&&token&&c->state==OPEN&&c->file_token==token;}
static int transfer(struct atlas_kio_core *c,const void *token,struct atlas_kio_word *w,int write)
{
    __u32 value=w->value;
    if(!write)w->value=0;
    if(!same_file(c,token))return ATLAS_KIO_DENIED;
    if(w->abi!=ATLAS_KIO_ABI||!zero(w->reserved,sizeof w->reserved)||(!write&&value)||
       !allowed(c,w->port,w->word,write))return ATLAS_KIO_INVALID;
    if(c->profile==ATLAS_KIO_ADMIN_V5&&w->port==ATLAS_KIO_AFSM&&write&&range(w->word,25,27)){
        if(!c->continuity||!c->continuity->arm_issued)return ATLAS_KIO_DENIED;
        if(w->word==25 && !(value==0||value==9||range(value,32,126)||range(value,128,152)))return ATLAS_KIO_INVALID;
        if(w->word==26 && ((value>>24)!=0xa6u||(value&1023u)>=854u||((value>>10)&511u)>=480u||(!(value&0x800000u)&&(value&0x780000u))))return ATLAS_KIO_INVALID;
        if(w->word==27 && (!(value>>8)||(value>>8)==0xffffffu||((value&255u)!=1u&&(value&255u)!=2u)))return ATLAS_KIO_INVALID;
    }
    if(c->continuity&&!c->continuity->arm_issued&&w->port>=ATLAS_KIO_AFSB)return ATLAS_KIO_DENIED;
    if(c->continuity&&!c->continuity->arm_issued&&write&&w->port==ATLAS_KIO_AFSM&&
       (range(w->word,4,8)||(w->word==9&&(value&255u)==4u)))return ATLAS_KIO_DENIED;
    struct atlas_kio_snapshot before,after;
    if(!current(c,&before))return lost(c);
    if(c->continuity&&write&&w->port==ATLAS_KIO_AFSM&&w->word==9&&(value&255u)==3u){
        int arm=atlas_continuity_arm_for_manager(c->continuity,value);
        if(arm!=ATLAS_KIO_OK)return arm;
        if(!current(c,&before))return lost(c);
    }
    int rc=write?c->backend.write32(c->backend.context,w->port,w->word,value):
        c->backend.read32(c->backend.context,w->port,w->word,&value);
    if(rc||!current(c,&after))return lost(c);
    if(!write)w->value=value;
    return ATLAS_KIO_OK;
}
static int receipt(struct atlas_kio_core *c,const void *token,struct atlas_kio_receipt_request *r)
{
    int valid=r->abi==ATLAS_KIO_ABI&&!(r->flags&~ATLAS_KIO_REQUIRE_FRESH)&&
        zero(&r->receipt,sizeof r->receipt)&&zero(r->reserved,sizeof r->reserved);
    __u32 flags=r->flags;
    memset(r,0,sizeof *r);
    if(!same_file(c,token))return ATLAS_KIO_DENIED;
    if(!valid)return ATLAS_KIO_INVALID;
    struct atlas_kio_snapshot a,b;
    if(!current(c,&a)||!current(c,&b))return lost(c);
    if((flags&ATLAS_KIO_REQUIRE_FRESH)&&(!(a.flags&ATLAS_KIO_FRESH_RESET)||!(b.flags&ATLAS_KIO_FRESH_RESET)))return ATLAS_KIO_DENIED;
    r->abi=ATLAS_KIO_ABI;r->flags=flags;r->receipt=b.receipt;return ATLAS_KIO_OK;
}
int atlas_kio_core_dispatch(struct atlas_kio_core *c,const void *token,unsigned long op,void *buf,size_t sz)
{
    if(!buf)return ATLAS_KIO_INVALID;
    switch(op){
    case ATLAS_KIO_READ:case ATLAS_KIO_WRITE:
        if(sz!=sizeof(struct atlas_kio_word))return ATLAS_KIO_INVALID;
        return transfer(c,token,buf,op==ATLAS_KIO_WRITE);
    case ATLAS_KIO_RECEIPT:
        if(sz!=sizeof(struct atlas_kio_receipt_request))return ATLAS_KIO_INVALID;
        return receipt(c,token,buf);
    case ATLAS_KIO_REVOKE:{
        if(sz!=sizeof(struct atlas_kio_control))return ATLAS_KIO_INVALID;
        const struct atlas_kio_control *ctl=buf;
        if(!same_file(c,token))return ATLAS_KIO_DENIED;
        if(ctl->abi!=ATLAS_KIO_ABI||!zero(ctl->reserved,sizeof ctl->reserved))return ATLAS_KIO_INVALID;
        (void)lost(c);return ATLAS_KIO_OK;
    }
    default:return ATLAS_KIO_INVALID;
    }
}
int atlas_kio_core_user_call(struct atlas_kio_core *c,const void *token,int authorized,
    unsigned long cmd,const struct atlas_kio_copy *copy)
{
    union {
        struct atlas_kio_word word;
        struct atlas_kio_receipt_request receipt;
        struct atlas_kio_control control;
    } arg;
    size_t size=0;int output=0,rc;
    if(!same_file(c,token))return ATLAS_KIO_DENIED;
    if(authorized!=1){(void)lost(c);return ATLAS_KIO_DENIED;}
    if(!copy||!copy->from_user||!copy->to_user)return ATLAS_KIO_INVALID;
    switch(cmd){
    case ATLAS_KIO_READ:size=sizeof arg.word;output=1;break;
    case ATLAS_KIO_WRITE:size=sizeof arg.word;break;
    case ATLAS_KIO_RECEIPT:size=sizeof arg.receipt;output=1;break;
    case ATLAS_KIO_REVOKE:size=sizeof arg.control;break;
    default:return ATLAS_KIO_NOTTY;
    }
    memset(&arg,0,sizeof arg);
    if(copy->from_user(copy->context,&arg,size))return ATLAS_KIO_USER_FAULT;
    rc=atlas_kio_core_dispatch(c,token,cmd,&arg,size);
    if(rc==ATLAS_KIO_OK&&output&&copy->to_user(copy->context,&arg,size)){
        (void)lost(c);return ATLAS_KIO_USER_FAULT;
    }
    return rc;
}
void atlas_kio_core_shutdown(struct atlas_kio_core *c)
{if(c)(void)lost(c);}
void atlas_kio_core_reply_lost(struct atlas_kio_core *c,const void *token)
{if(same_file(c,token))(void)lost(c);}
void atlas_kio_core_close(struct atlas_kio_core *c,const void *token)
{if(same_file(c,token))(void)lost(c);}
