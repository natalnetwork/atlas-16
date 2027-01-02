#define _GNU_SOURCE
#include "atlas_sd_internal_journal.h"
#include "atlas_sd_layout_live.h"
#include "atlas_sd_boot_card.h"
#include "atlas_sd_boot_receipt.h"
#include "atlas_internal_journal_scope.h"
#include "atlas_vfat_intent.h"
#include <fcntl.h>
#include <linux/fs.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>
struct atlas_sd_internal_journal {
    int diskfd,lost,card_bound;
    uint8_t cid[16];
    struct atlas_sd_device disk;
    uint64_t diskseq,bytes,required_bytes;
    struct atlas_sd_layout_result pinned;
    atlas_internal_journal_scope *journal;
};
static int same_device(struct atlas_sd_device a,struct atlas_sd_device b){
    return a.major==b.major&&a.minor==b.minor;
}
static int observe(atlas_sd_internal_journal *s,struct atlas_sd_layout_result *out,uint64_t *bytes){
    uint64_t a=0,b=0;
    int flags=fcntl(s->diskfd,F_GETFL);
    if(flags<0||(flags&O_ACCMODE)!=O_RDONLY||
       (s->card_bound&&!atlas_sd_cid_match(s->diskfd,s->disk,s->diskseq,s->cid))||
       ioctl(s->diskfd,BLKGETSIZE64,&a)||!a||a%512||(s->required_bytes&&a!=s->required_bytes)||
       !atlas_sd_layout_capture(s->diskfd,s->disk,s->diskseq,out)||
       ioctl(s->diskfd,BLKGETSIZE64,&b)||a!=b||
       out->diskseq!=s->diskseq||!out->internal.major||!out->exchange.major||
       same_device(out->internal,out->exchange)||same_device(out->internal,s->disk)||
       same_device(out->exchange,s->disk)||
       (s->card_bound&&!atlas_sd_cid_match(s->diskfd,s->disk,s->diskseq,s->cid)))return 0;
    *bytes=a;
    return 1;
}
static int pinned(atlas_sd_internal_journal *s){
    struct atlas_sd_layout_result now={0};uint64_t bytes=0;
    return observe(s,&now,&bytes)&&bytes==s->bytes&&now.diskseq==s->pinned.diskseq&&
        same_device(now.internal,s->pinned.internal)&&same_device(now.exchange,s->pinned.exchange);
}
int atlas_sd_internal_journal_check(atlas_sd_internal_journal *s){
    if(!s)return AVI_INTENT_INVALID;
    if(s->lost)return AVI_INTENT_LOST;
    if(!pinned(s)||atlas_internal_journal_scope_check(s->journal)!=AVI_INTENT_OK||!pinned(s)){
        s->lost=1;return AVI_INTENT_LOST;
    }
    return AVI_INTENT_OK;
}
void atlas_sd_internal_journal_close(atlas_sd_internal_journal *s){
    if(!s)return;
    atlas_internal_journal_scope_close(s->journal);
    if(s->diskfd>=0)close(s->diskfd);
    free(s);
}
static int open_scope(int diskfd,struct atlas_sd_device disk,uint64_t seq,const uint8_t *cid,uint64_t required_bytes,uint64_t mountid,atlas_sd_internal_journal **out){
    if(!out)return AVI_INTENT_INVALID;
    *out=NULL;
    if(diskfd<0||!disk.major||!seq||!mountid)return AVI_INTENT_INVALID;
    atlas_sd_internal_journal *s=calloc(1,sizeof *s);
    if(!s)return AVI_INTENT_IO;
    s->diskfd=fcntl(diskfd,F_DUPFD_CLOEXEC,3);s->disk=disk;s->diskseq=seq;s->required_bytes=required_bytes;
    if(cid){s->card_bound=1;memcpy(s->cid,cid,16);}
    if(s->diskfd<0||!observe(s,&s->pinned,&s->bytes)||
       atlas_internal_journal_scope_open(mountid,s->pinned.internal.major,s->pinned.internal.minor,&s->journal)!=AVI_INTENT_OK||
       atlas_sd_internal_journal_check(s)!=AVI_INTENT_OK){
        atlas_sd_internal_journal_close(s);return AVI_INTENT_LOST;
    }
    *out=s;return AVI_INTENT_OK;
}
int atlas_sd_internal_journal_open(int diskfd,struct atlas_sd_device disk,uint64_t seq,uint64_t mountid,atlas_sd_internal_journal **out){
    return open_scope(diskfd,disk,seq,NULL,0,mountid,out);
}
int atlas_sd_internal_journal_open_card(int diskfd,struct atlas_sd_device disk,uint64_t seq,const uint8_t cid[16],uint64_t mountid,atlas_sd_internal_journal **out){
    if(!out)return AVI_INTENT_INVALID;
    *out=NULL;if(!cid)return AVI_INTENT_INVALID;
    return open_scope(diskfd,disk,seq,cid,0,mountid,out);
}
int atlas_sd_internal_journal_open_receipt(int diskfd,struct atlas_sd_device disk,uint64_t seq,const uint8_t *wire,size_t bytes,const uint8_t nonce[16],const uint8_t kernel[32],const uint8_t dtb[32],uint64_t mountid,atlas_sd_internal_journal **out){
    if(!out)return AVI_INTENT_INVALID;
    *out=NULL;struct asbr_card card;
    if(!asbr_validate(wire,bytes,nonce,kernel,dtb,&card))return AVI_INTENT_INVALID;
    return open_scope(diskfd,disk,seq,card.cid,card.sectors*UINT64_C(512),mountid,out);
}
static int failed(struct atlas_vfat_retained_status *out,int code){
    *out=(struct atlas_vfat_retained_status){AVRS_VERSION,(uint32_t)code,0,AVRS_OUTCOME_UNKNOWN|AVRS_DO_NOT_RETRY};
    return code;
}
int atlas_sd_internal_journal_status(atlas_sd_internal_journal *s,struct atlas_vfat_retained_status *out){
    if(!out)return AVI_INTENT_INVALID;
    failed(out,AVI_INTENT_INVALID);
    if(!s)return AVI_INTENT_INVALID;
    if(atlas_sd_internal_journal_check(s)!=AVI_INTENT_OK)return failed(out,AVI_INTENT_LOST);
    struct atlas_vfat_retained_status result={0};
    int rc=atlas_internal_journal_scope_status(s->journal,&result);
    if(rc==AVI_INTENT_LOST||atlas_sd_internal_journal_check(s)!=AVI_INTENT_OK){
        s->lost=1;return failed(out,AVI_INTENT_LOST);
    }
    if(rc<AVI_INTENT_OK||rc>AVI_INTENT_NOT_FOUND)return failed(out,AVI_INTENT_CORRUPT);
    if(rc!=AVI_INTENT_OK)return failed(out,rc);
    if(result.version!=AVRS_VERSION||result.code!=AVI_INTENT_OK||
       (result.profile!=AVI_PROFILE_CREATE&&result.profile!=AVI_PROFILE_REPLACE)||
       result.flags!=(AVRS_OUTCOME_UNKNOWN|AVRS_DO_NOT_RETRY|AVRS_RETAINED_PRESENT))
        return failed(out,AVI_INTENT_CORRUPT);
    *out=result;return AVI_INTENT_OK;
}
