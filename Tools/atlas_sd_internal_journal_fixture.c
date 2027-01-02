/* Host fault oracle with synthetic independent observations; no block device. */
#define _GNU_SOURCE
#include "atlas_sd_internal_journal.h"
#include "atlas_sd_boot_receipt.h"
#include "atlas_sd_layout_live.h"
#include "atlas_internal_journal_scope.h"
#include "atlas_vfat_intent.h"
#include <assert.h>
#include <fcntl.h>
#include <linux/fs.h>
#include <stdarg.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
struct atlas_internal_journal_scope {int active;};
static unsigned captures,checks,statuses,opens,closes,queries,fail_capture,fail_check,drift_capture,drift_kind,drift_query,fail_query;
static uint64_t capacity=UINT64_C(124721823744);
static struct atlas_sd_device disk={254,0},internal={254,3},exchange={254,4};
static int open_fail,status_loss,status_invalid;
static unsigned cid_checks,fail_cid;
static const uint8_t CARD[16]={1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16};
static int same(struct atlas_sd_device a,struct atlas_sd_device b){return a.major==b.major&&a.minor==b.minor;}
static int fake_ioctl(int fd,unsigned long request,uint64_t *bytes){
    assert(fd>=3&&request==BLKGETSIZE64&&bytes);
    ++queries;if(queries==fail_query)return -1;
    *bytes=capacity+(queries==drift_query?512:0);return 0;
}
int __wrap_ioctl(int fd,unsigned long request,...){
    va_list a;va_start(a,request);uint64_t *bytes=va_arg(a,uint64_t*);va_end(a);
    return fake_ioctl(fd,request,bytes);
}
int __wrap___ioctl_time64(int fd,unsigned long request,...){
    va_list a;va_start(a,request);uint64_t *bytes=va_arg(a,uint64_t*);va_end(a);
    return fake_ioctl(fd,request,bytes);
}
int atlas_sd_layout_capture(int fd,struct atlas_sd_device selected,uint64_t seq,struct atlas_sd_layout_result *result){
    ++captures;memset(result,0,sizeof *result);
    int flags=fcntl(fd,F_GETFL);
    if(flags<0||(flags&O_ACCMODE)!=O_RDONLY||!same(selected,disk)||seq!=7||captures==fail_capture)return 0;
    *result=(struct atlas_sd_layout_result){internal,exchange,seq};
    if(captures==drift_capture){
        if(drift_kind==1)result->internal.minor+=2;
        if(drift_kind==2)result->exchange.minor++;
        if(drift_kind==3)result->diskseq++;
    }
    return 1;
}
int atlas_sd_cid_match(int fd,struct atlas_sd_device selected,uint64_t seq,const uint8_t cid[16]){
    ++cid_checks;int flags=fcntl(fd,F_GETFL);
    return flags>=0&&(flags&O_ACCMODE)==O_RDONLY&&same(selected,disk)&&seq==7&&cid&&
        !memcmp(cid,CARD,16)&&cid_checks!=fail_cid;
}
int atlas_internal_journal_scope_open(uint64_t id,uint32_t maj,uint32_t min,atlas_internal_journal_scope **out){
    ++opens;*out=NULL;
    if(open_fail||id!=23||maj!=internal.major||min!=internal.minor)return AVI_INTENT_LOST;
    *out=calloc(1,sizeof **out);assert(*out);(*out)->active=1;return AVI_INTENT_OK;
}
int atlas_internal_journal_scope_check(atlas_internal_journal_scope *s){
    ++checks;return s&&s->active&&checks!=fail_check?AVI_INTENT_OK:AVI_INTENT_LOST;
}
int atlas_internal_journal_scope_status(atlas_internal_journal_scope *s,struct atlas_vfat_retained_status *out){
    ++statuses;assert(s&&s->active);
    *out=(struct atlas_vfat_retained_status){1,AVI_INTENT_OK,AVI_PROFILE_CREATE,7};
    if(status_loss){out->code=AVI_INTENT_LOST;return AVI_INTENT_LOST;}
    if(status_invalid==1){out->profile=99;return AVI_INTENT_OK;}
    if(status_invalid==2)return -7;
    return AVI_INTENT_OK;
}
void atlas_internal_journal_scope_close(atlas_internal_journal_scope *s){if(s){++closes;free(s);}}
static void reset(void){captures=checks=statuses=opens=closes=queries=fail_capture=fail_check=drift_capture=drift_kind=drift_query=fail_query=0;open_fail=status_loss=status_invalid=0;cid_checks=fail_cid=0;capacity=UINT64_C(124721823744);}
static void lost_status(atlas_sd_internal_journal *b){
    struct atlas_vfat_retained_status r;memset(&r,0xff,sizeof r);
    assert(atlas_sd_internal_journal_status(b,&r)==AVI_INTENT_LOST&&r.version==1&&r.code==AVI_INTENT_LOST&&r.profile==0&&r.flags==3);
}
static atlas_sd_internal_journal *fresh(int fd){atlas_sd_internal_journal *s=NULL;int rc=atlas_sd_internal_journal_open(fd,disk,7,23,&s);if(rc)fprintf(stderr,"open rc=%d queries=%u captures=%u opens=%u checks=%u\n",rc,queries,captures,opens,checks);assert(rc==AVI_INTENT_OK&&s);return s;}
int main(void){
    char path[]="/tmp/atlas-sd-internal-fixture-XXXXXX";int f=mkstemp(path);assert(f>=0);int fd=open(path,O_RDONLY|O_CLOEXEC);assert(fd>=0);assert(!unlink(path));
    atlas_sd_internal_journal *s=(void*)1;
    reset();assert(atlas_sd_internal_journal_open(f,disk,7,23,&s)!=AVI_INTENT_OK&&!s&&!opens);
    assert(atlas_sd_internal_journal_open(fd,(struct atlas_sd_device){254,1},7,23,&s)!=AVI_INTENT_OK&&!s);
    assert(atlas_sd_internal_journal_open(fd,disk,8,23,&s)!=AVI_INTENT_OK&&!s);
    assert(atlas_sd_internal_journal_open(fd,disk,7,24,&s)!=AVI_INTENT_OK&&!s);
    assert(atlas_sd_internal_journal_open(fd,disk,7,23,NULL)==AVI_INTENT_INVALID);
    reset();open_fail=1;assert(atlas_sd_internal_journal_open(fd,disk,7,23,&s)!=AVI_INTENT_OK&&!s);
    reset();s=fresh(fd);struct atlas_vfat_retained_status r;assert(atlas_sd_internal_journal_status(s,&r)==AVI_INTENT_OK&&r.profile==AVI_PROFILE_CREATE&&r.flags==7);
    atlas_sd_internal_journal_close(s);assert(opens==closes);
    for(unsigned i=1;i<=2;i++){
        reset();s=fresh(fd);status_invalid=(int)i;
        assert(atlas_sd_internal_journal_status(s,&r)==AVI_INTENT_CORRUPT&&r.version==1&&r.code==AVI_INTENT_CORRUPT&&r.profile==0&&r.flags==3);
        atlas_sd_internal_journal_close(s);assert(opens==closes);
    }
    for(unsigned mode=0;mode<9;mode++){
        reset();s=fresh(fd);
        if(mode==0)fail_capture=captures+1;
        if(mode==1){drift_capture=captures+1;drift_kind=1;}
        if(mode==2){drift_capture=captures+1;drift_kind=2;}
        if(mode==3){drift_capture=captures+1;drift_kind=3;}
        if(mode==4)capacity+=512;
        if(mode==5)fail_query=queries+1;
        if(mode==6)fail_check=checks+1;
        if(mode==7)status_loss=1;
        if(mode==8)fail_capture=captures+3; /* after the pre-status checks */
        lost_status(s);unsigned before=statuses;
        fail_capture=fail_check=drift_capture=drift_query=fail_query=0;status_loss=0;
        assert(atlas_sd_internal_journal_check(s)==AVI_INTENT_LOST);lost_status(s);assert(statuses==before);
        atlas_sd_internal_journal_close(s);assert(opens==closes);
    }
    reset();uint8_t badcard[16];memcpy(badcard,CARD,16);badcard[0]^=1;
    assert(atlas_sd_internal_journal_open_card(fd,disk,7,badcard,23,&s)!=AVI_INTENT_OK&&!s&&!opens);
    assert(atlas_sd_internal_journal_open_card(fd,disk,7,NULL,23,&s)==AVI_INTENT_INVALID&&!s);
    reset();assert(atlas_sd_internal_journal_open_card(fd,disk,7,CARD,23,&s)==AVI_INTENT_OK&&s&&cid_checks>=6);
    unsigned before=cid_checks;assert(atlas_sd_internal_journal_status(s,&r)==AVI_INTENT_OK&&r.profile==AVI_PROFILE_CREATE&&cid_checks>=before+8);
    fail_cid=cid_checks+2;lost_status(s);before=statuses;fail_cid=0;lost_status(s);assert(statuses==before);
    atlas_sd_internal_journal_close(s);assert(opens==closes);
    reset();uint8_t receipt[ASBR_WIRE_BYTES],nonce[16]={1},kernel[32]={2},dtb[32]={3};
    struct asbr_observation obs={0,1,512,1,capacity/512,{0x01020304,0x05060708,0x090a0b0c,0x0d0e0f10}};
    struct asbr_state wirestate={0};for(unsigned i=0;i<4;i++)assert(asbr_observe(&wirestate,i,&obs));
    assert(asbr_make(&wirestate,receipt,sizeof receipt,nonce,kernel,dtb,ASBR_REQUIRED));
    assert(atlas_sd_internal_journal_open_receipt(fd,disk,7,receipt,sizeof receipt,nonce,kernel,dtb,23,&s)==AVI_INTENT_OK&&s);
    capacity+=512;lost_status(s);atlas_sd_internal_journal_close(s);assert(opens==closes);
    reset();nonce[0]^=1;assert(atlas_sd_internal_journal_open_receipt(fd,disk,7,receipt,sizeof receipt,nonce,kernel,dtb,23,&s)!=AVI_INTENT_OK&&!s&&!opens);nonce[0]^=1;
    capacity+=512;assert(atlas_sd_internal_journal_open_receipt(fd,disk,7,receipt,sizeof receipt,nonce,kernel,dtb,23,&s)!=AVI_INTENT_OK&&!s&&!opens);
    reset();receipt[32]^=1;assert(atlas_sd_internal_journal_open_receipt(fd,disk,7,receipt,sizeof receipt,nonce,kernel,dtb,23,&s)!=AVI_INTENT_OK&&!s&&!opens);
    reset();s=fresh(fd);assert(!close(fd));assert(atlas_sd_internal_journal_check(s)==AVI_INTENT_OK);
    atlas_sd_internal_journal_close(s);assert(opens==closes);assert(!close(f));
    puts("PASS composite SD journal host oracle: capacity, parent, partitions, pre/post/status loss and owned duplicate; no access grant");
    puts("PASS optional SD CID before/after scope, wrong CID and sticky CID loss");
    return 0;
}
