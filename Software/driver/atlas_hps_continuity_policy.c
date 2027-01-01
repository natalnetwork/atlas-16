/* MIT: kernel-private AFSM v4 status/one-shot admission. No MMIO mapping. */
#include "atlas_hps_continuity_policy.h"
#ifdef __KERNEL__
#include <linux/string.h>
#else
#include <string.h>
#endif

enum {C_NEW,C_LIVE,C_FENCED};
static int nonzero(const void*p,size_t n){const __u8*b=p;__u8 x=0;for(size_t i=0;i<n;++i)x|=b[i];return x!=0;}
static int fence(struct atlas_continuity_policy*c){if(c->phase==C_LIVE){c->phase=C_FENCED;c->backend.revoke(c->backend.context);}return ATLAS_KIO_FAULT;}
static int witness(struct atlas_continuity_policy*c)
{
 struct atlas_kio_snapshot s;memset(&s,0,sizeof s);
 if(c->backend.observe(c->backend.context,&s)||memcmp(&s.receipt,&c->receipt,sizeof c->receipt)||
    (s.flags&ATLAS_KIO_REQUIRED)!=ATLAS_KIO_REQUIRED||(s.flags&~(ATLAS_KIO_REQUIRED|ATLAS_KIO_FRESH_RESET))||
    (c->nonfresh&&(s.flags&ATLAS_KIO_FRESH_RESET))||(!c->arm_issued&&!(s.flags&ATLAS_KIO_FRESH_RESET)))return 0;
 if(!(s.flags&ATLAS_KIO_FRESH_RESET))c->nonfresh=1;
 return 1;
}
static int read_word(struct atlas_continuity_policy*c,__u32 word,__u32*value)
{return c->backend.read32(c->backend.context,ATLAS_KIO_AFSM,word,value)==0;}
/* Status encodings are exact, not arbitrary bit masks. The ready bit
 * may change before arm, but earlier observed history cannot regress. */
static int status_rank(__u32 s)
{
 switch(s){case 0x407:return 0;case 7:return 1;case 15:return 2;case 31:return 3;
 case 0x11f:case 0x31f:return 4;default:return -1;}
}
static int sample(struct atlas_continuity_policy*c)
{
 __u32 identity=0,version=0,marker=0,status=0;
 if(c->phase!=C_LIVE||!witness(c)||!read_word(c,0,&identity)||identity!=0x4d534641u||
    !read_word(c,1,&version)||version!=c->profile||!read_word(c,20,&marker)||marker!=0x34474643u||
    !read_word(c,21,&status)||!witness(c))return 0;
 if(c->arm_issued){if(status!=0x1bfu)return 0;}
 else {int rank=status_rank(status);if(rank<0||(__u32)rank<c->rank)return 0;c->rank=(__u32)rank;}
 c->status=status;return 1;
}
int atlas_continuity_bind_profile(struct atlas_continuity_policy*c,const struct atlas_kio_backend*b,const struct atlas_kio_receipt*r,__u32 profile)
{
 if(profile!=4&&profile!=5)return ATLAS_KIO_INVALID;
 if(!c||c->phase!=C_NEW||!b||!r||!b->observe||!b->read32||!b->write32||!b->revoke||!r->event||
    !nonzero(r->kernel_boot,16)||!nonzero(r->bitstream,32)||!nonzero(r->qsys_map,32)||!nonzero(r->exclusive_session,16))return ATLAS_KIO_INVALID;
 memset(c,0,sizeof*c);c->backend=*b;c->receipt=*r;c->phase=C_LIVE;c->profile=profile;
 if(!sample(c)||c->status!=0x407u)return fence(c);
 return ATLAS_KIO_OK;
}
int atlas_continuity_bind(struct atlas_continuity_policy*c,const struct atlas_kio_backend*b,const struct atlas_kio_receipt*r)
{return atlas_continuity_bind_profile(c,b,r,4);}
int atlas_continuity_probe(struct atlas_continuity_policy*c)
{
 if(!c||c->phase!=C_LIVE)return ATLAS_KIO_DENIED;
 return sample(c)?ATLAS_KIO_OK:fence(c);
}
static int not_ready(const struct atlas_continuity_policy*c){return c->status!=0x31fu;}
int atlas_continuity_arm_for_manager(struct atlas_continuity_policy*c,__u32 command)
{
 __u32 seq=0;
 if(!c||c->phase!=C_LIVE)return ATLAS_KIO_DENIED;
 if((command&255u)!=3u||(command>>8)==0||(command>>8)==0xffffffu)return ATLAS_KIO_INVALID;
 if(!sample(c))return fence(c);
 if(!c->arm_issued&&not_ready(c))return ATLAS_KIO_DENIED;
 /* Do not arm for malformed or stale sequence, or use stale readiness.
  * Reads are bounded by the trusted backend; repeat independent sample
  * before the one protected write, not after a failed one. */
 if(!read_word(c,3,&seq)||!sample(c))return fence(c);
 if(seq!=(command>>8))return ATLAS_KIO_DENIED;
 if(c->arm_issued)return ATLAS_KIO_OK;
 if(not_ready(c))return ATLAS_KIO_DENIED;
 c->arm_issued=1;
 if(c->backend.write32(c->backend.context,ATLAS_KIO_AFSM,22,0x344d5241u))return fence(c);
 if(!sample(c)||c->status!=0x1bfu)return fence(c);
 return ATLAS_KIO_OK;
}
