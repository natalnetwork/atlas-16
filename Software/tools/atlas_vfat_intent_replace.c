#define _GNU_SOURCE
#include "atlas_vfat_intent_replace.h"
#include "atlas_vfat_exchange_internal.h"
#include "atlas_vfat_recovery_internal.h"
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>
#include <openssl/crypto.h>
#include <openssl/evp.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
struct volume_binding {
    atlas_vfat_volume_observe_fn observer;void *observer_ctx;
    atlas_vfat_exchange_guard_fn internal_guard;void *internal_ctx;int internal_fd;
    uint8_t receipt[32];int captured;
    int record_fd;struct stat record_stat;
};
static int zero(const void *p,size_t n){const uint8_t *b=p;for(size_t i=0;i<n;i++)if(b[i])return 0;return 1;}
static int hash(const void *p,size_t n,uint8_t digest[32]){unsigned k=0;return EVP_Digest(p,n,digest,&k,EVP_sha256(),NULL)==1&&k==32;}
static struct atlas_vfat_exchange_result result(int code,int error,int phase){return (struct atlas_vfat_exchange_result){code,error,phase};}
static int record_same(const struct stat *a,const struct stat *b){
    return a->st_dev==b->st_dev&&a->st_ino==b->st_ino&&a->st_size==b->st_size&&a->st_nlink==b->st_nlink&&
        a->st_mode==b->st_mode&&a->st_uid==b->st_uid&&a->st_mtim.tv_sec==b->st_mtim.tv_sec&&a->st_mtim.tv_nsec==b->st_mtim.tv_nsec&&
        a->st_ctim.tv_sec==b->st_ctim.tv_sec&&a->st_ctim.tv_nsec==b->st_ctim.tv_nsec;
}
static int record_current(struct volume_binding *b){
    struct stat pinned,named;
    return b->record_fd>=0&&!fstat(b->record_fd,&pinned)&&record_same(&b->record_stat,&pinned)&&
        !fstatat(b->internal_fd,"INTENT.AVI",&named,AT_SYMLINK_NOFOLLOW)&&record_same(&pinned,&named);
}
static int pin_record(struct volume_binding *b){
    b->record_fd=openat(b->internal_fd,"INTENT.AVI",O_PATH|O_CLOEXEC|O_NOFOLLOW);
    if(b->record_fd<0)return 0;
    struct stat st;if(fstat(b->record_fd,&st)||!S_ISREG(st.st_mode)||st.st_nlink!=1||(st.st_mode&07777)!=0600||st.st_uid!=geteuid()||st.st_size!=184)return 0;
    b->record_stat=st;return record_current(b);
}
static int same_intent(const struct atlas_vfat_intent *a,const struct atlas_vfat_intent *b){
    return !memcmp(a->transaction,b->transaction,16)&&!memcmp(a->volume_receipt,b->volume_receipt,32)&&!memcmp(a->name,b->name,13)&&
        a->old.size==b->old.size&&!CRYPTO_memcmp(a->old.digest,b->old.digest,32)&&a->new_content.size==b->new_content.size&&!CRYPTO_memcmp(a->new_content.digest,b->new_content.digest,32);
}
static int receipt_guard(void *ctx,int fd){
    struct volume_binding *b=ctx;uint8_t observed[32]={0};
    if(b->internal_guard(b->internal_ctx,b->internal_fd))return ESTALE;
    int e=b->observer(b->observer_ctx,fd,observed);
    if(e||zero(observed,32))return e?e:ESTALE;
    if(!b->captured){memcpy(b->receipt,observed,32);b->captured=1;}
    else if(CRYPTO_memcmp(observed,b->receipt,32))return ESTALE;
    if(b->record_fd>=0&&!record_current(b))return ESTALE;
    return 0;
}
static int failure_code(int code){switch(code){
    case AVI_INTENT_INVALID:return AVX_INVALID;case AVI_INTENT_LOST:return AVX_LOST;
    case AVI_INTENT_EXISTS:return AVX_EXISTS;case AVI_INTENT_BUSY:return AVX_BUSY;
    case AVI_INTENT_UNCERTAIN:case AVI_INTENT_CORRUPT:return AVX_RECOVERY;
    case AVI_INTENT_MISMATCH:return AVX_VERIFY;case AVI_INTENT_NOT_FOUND:return AVX_NOT_FOUND;
    default:return AVX_IO;
}}
/* Copy both buffers before invoking any callback; effects of even a
 * caller-side concurrent mutation after capture cannot change intent. */
int atlas_vfat_intent_replace_guarded(atlas_vfat_exchange *v,const char *name,const void *old,size_t old_n,
    const void *new_data,size_t new_n,int root,atlas_vfat_exchange_guard_fn guard,void *guard_ctx,
    const uint8_t transaction[16],atlas_vfat_volume_observe_fn observer,void *observer_ctx,
    struct atlas_vfat_intent_replace_result *out){
    if(!out)return AVX_INVALID;
    memset(out,0,sizeof *out);out->intent_code=AVI_INTENT_INVALID;out->exchange=result(AVX_INVALID,EINVAL,AVX_VALIDATE);
    if(!v||root<0||!guard||!observer||!transaction||zero(transaction,16)||!name||strlen(name)>12||(!old&&old_n)||(!new_data&&new_n))return AVX_INVALID;
    if(old_n>AVX_MAX_FILE||new_n>AVX_MAX_FILE){out->exchange=result(AVX_LIMIT,0,AVX_VALIDATE);return AVX_LIMIT;}
    struct volume_binding b={.observer=observer,.observer_ctx=observer_ctx,.internal_guard=guard,.internal_ctx=guard_ctx,.internal_fd=root,.record_fd=-1};
    struct atlas_vfat_intent in={0};memcpy(in.transaction,transaction,16);memcpy(in.name,name,strlen(name));
    /* Explicit intent names are canonical uppercase, matching the ledger. */
    uint8_t *o=malloc(old_n?old_n:1),*n=malloc(new_n?new_n:1);
    if(!o||!n){free(o);free(n);out->intent_code=AVI_INTENT_IO;out->exchange=result(AVX_IO,ENOMEM,AVX_VALIDATE);return AVX_IO;}
    if(old_n)memcpy(o,old,old_n);
    if(new_n)memcpy(n,new_data,new_n);
    in.old.size=(uint32_t)old_n;in.new_content.size=(uint32_t)new_n;
    if(!hash(o,old_n,in.old.digest)||!hash(n,new_n,in.new_content.digest)){
        out->intent_code=AVI_INTENT_IO;out->exchange=result(AVX_IO,EIO,AVX_VALIDATE);goto done;
    }
    out->exchange=atlas_vfat_exchange_observe_extra(v,root,receipt_guard,&b);
    if(out->exchange.code){out->intent_code=out->exchange.code==AVX_INVALID?AVI_INTENT_INVALID:AVI_INTENT_LOST;goto done;}
    memcpy(in.volume_receipt,b.receipt,32);
    out->intent_code=atlas_vfat_intent_create_guarded(root,guard,guard_ctx,&in);
    if(out->intent_code){out->exchange=result(failure_code(out->intent_code),0,AVX_VALIDATE);goto done;}
    out->intent_persisted=1;
    struct atlas_vfat_intent confirmed;
    if(!pin_record(&b)||atlas_vfat_intent_read_guarded(root,guard,guard_ctx,in.transaction,in.volume_receipt,&confirmed)!=AVI_INTENT_OK||!same_intent(&in,&confirmed)||!record_current(&b)){
        out->exchange=result(AVX_RECOVERY,ESTALE,AVX_VALIDATE);goto done;
    }
    out->exchange=atlas_vfat_exchange_observe_extra(v,root,receipt_guard,&b);
    if(out->exchange.code)goto done;
    out->replacement_started=1;
    out->exchange=atlas_vfat_exchange_replace_extra(v,in.name,o,old_n,n,new_n,receipt_guard,&b);
done:
    if(b.record_fd>=0)close(b.record_fd);
    OPENSSL_cleanse(o,old_n?old_n:1);OPENSSL_cleanse(n,new_n?new_n:1);free(o);free(n);return out->exchange.code;
}
struct observation_binding {atlas_vfat_exchange_guard_fn external_guard;void *external_ctx;struct volume_binding *volume;};
static int observation_guard(void *ctx,int fd){
    struct observation_binding *o=ctx;int e=o->external_guard(o->external_ctx,fd);return e?e:receipt_guard(o->volume,fd);
}
int atlas_vfat_intent_inspect_guarded(int external,atlas_vfat_exchange_guard_fn eguard,void *ectx,
    atlas_vfat_volume_observe_fn observer,void *observer_ctx,int internal,atlas_vfat_exchange_guard_fn iguard,void *ictx,
    const uint8_t transaction[16],struct atlas_vfat_intent_observation *out){
    if(!out)return AVX_INVALID;
    memset(out,0,sizeof *out);out->intent_code=AVI_INTENT_INVALID;out->exchange=result(AVX_INVALID,EINVAL,AVX_VALIDATE);
    if(external<0||internal<0||!eguard||!iguard||!observer||!transaction||zero(transaction,16))return AVX_INVALID;
    struct stat e,i;if(fstat(external,&e)||fstat(internal,&i)||(e.st_dev==i.st_dev&&e.st_ino==i.st_ino))return AVX_INVALID;
    struct volume_binding b={.observer=observer,.observer_ctx=observer_ctx,.internal_guard=iguard,.internal_ctx=ictx,.internal_fd=internal,.record_fd=-1};struct observation_binding guard={eguard,ectx,&b};
    int err=observation_guard(&guard,external);
    if(err){out->intent_code=AVI_INTENT_LOST;out->exchange=result(AVX_LOST,err,AVX_VALIDATE);return AVX_LOST;}
    if(!pin_record(&b)){if(b.record_fd>=0)close(b.record_fd);out->intent_code=AVI_INTENT_CORRUPT;out->exchange=result(AVX_RECOVERY,ESTALE,AVX_VALIDATE);return AVX_RECOVERY;}
    struct atlas_vfat_intent in;out->intent_code=atlas_vfat_intent_read_guarded(internal,iguard,ictx,transaction,b.receipt,&in);
    if(out->intent_code){close(b.record_fd);out->exchange=result(failure_code(out->intent_code),0,AVX_VALIDATE);return out->exchange.code;}
    out->exchange=atlas_vfat_recovery_inspect_digest_guarded(external,observation_guard,&guard,in.name,&in.old,&in.new_content,&out->report);
    close(b.record_fd);return out->exchange.code;
}

static int same_new_intent(const struct atlas_vfat_new_intent *a,const struct atlas_vfat_new_intent *b){
    return !memcmp(a->transaction,b->transaction,16)&&!memcmp(a->volume_receipt,b->volume_receipt,32)&&!memcmp(a->name,b->name,13)&&
        a->new_content.size==b->new_content.size&&!CRYPTO_memcmp(a->new_content.digest,b->new_content.digest,32);
}
int atlas_vfat_intent_create_new_guarded(atlas_vfat_exchange *v,const char *name,const void *data,size_t n,
    int root,atlas_vfat_exchange_guard_fn guard,void *guard_ctx,const uint8_t transaction[16],atlas_vfat_volume_observe_fn observer,void *observer_ctx,
    struct atlas_vfat_intent_create_result *out){
    if(!out)return AVX_INVALID;
    memset(out,0,sizeof *out);out->intent_code=AVI_INTENT_INVALID;out->exchange=result(AVX_INVALID,EINVAL,AVX_VALIDATE);
    if(!v||root<0||!guard||!observer||!transaction||zero(transaction,16)||!name||strlen(name)>12||(!data&&n))return AVX_INVALID;
    if(n>AVX_MAX_FILE){out->exchange=result(AVX_LIMIT,0,AVX_VALIDATE);return AVX_LIMIT;}
    struct volume_binding b={.observer=observer,.observer_ctx=observer_ctx,.internal_guard=guard,.internal_ctx=guard_ctx,.internal_fd=root,.record_fd=-1};
    struct atlas_vfat_new_intent in={0};memcpy(in.transaction,transaction,16);memcpy(in.name,name,strlen(name));
    uint8_t *copy=malloc(n?n:1);if(!copy){out->intent_code=AVI_INTENT_IO;out->exchange=result(AVX_IO,ENOMEM,AVX_VALIDATE);return AVX_IO;}
    if(n)memcpy(copy,data,n);
    in.new_content.size=(uint32_t)n;
    if(!hash(copy,n,in.new_content.digest)){out->intent_code=AVI_INTENT_IO;out->exchange=result(AVX_IO,EIO,AVX_VALIDATE);goto done;}
    out->exchange=atlas_vfat_exchange_observe_extra(v,root,receipt_guard,&b);
    if(out->exchange.code){out->intent_code=out->exchange.code==AVX_INVALID?AVI_INTENT_INVALID:AVI_INTENT_LOST;goto done;}
    memcpy(in.volume_receipt,b.receipt,32);
    out->intent_code=atlas_vfat_new_intent_create_guarded(root,guard,guard_ctx,&in);
    if(out->intent_code){out->exchange=result(failure_code(out->intent_code),0,AVX_VALIDATE);goto done;}
    out->intent_persisted=1;
    struct atlas_vfat_new_intent confirmed;
    if(!pin_record(&b)||atlas_vfat_new_intent_read_guarded(root,guard,guard_ctx,in.transaction,in.volume_receipt,&confirmed)!=AVI_INTENT_OK||!same_new_intent(&in,&confirmed)||!record_current(&b)){
        out->exchange=result(AVX_RECOVERY,ESTALE,AVX_VALIDATE);goto done;
    }
    out->exchange=atlas_vfat_exchange_observe_extra(v,root,receipt_guard,&b);if(out->exchange.code)goto done;
    out->creation_started=1;
    out->exchange=atlas_vfat_exchange_create_extra(v,in.name,copy,n,receipt_guard,&b);
done:
    if(b.record_fd>=0)close(b.record_fd);
    OPENSSL_cleanse(copy,n?n:1);free(copy);return out->exchange.code;
}
static int new_digest_match(const void *data,size_t n,const void *ctx,uint32_t *match){
    const struct atlas_vfat_content_identity *expected=ctx;uint8_t digest[32];
    if(n!=expected->size)return 0;
    if(!hash(data,n,digest))return EIO;
    if(!CRYPTO_memcmp(digest,expected->digest,32))*match|=AVXR_MATCH_NEW;
    return 0;
}
int atlas_vfat_intent_inspect_new_guarded(int external,atlas_vfat_exchange_guard_fn eguard,void *ectx,
    atlas_vfat_volume_observe_fn observer,void *observer_ctx,int internal,atlas_vfat_exchange_guard_fn iguard,void *ictx,
    const uint8_t transaction[16],struct atlas_vfat_new_observation *out){
    if(!out)return AVX_INVALID;
    memset(out,0,sizeof *out);out->intent_code=AVI_INTENT_INVALID;out->exchange=result(AVX_INVALID,EINVAL,AVX_VALIDATE);
    if(external<0||internal<0||!eguard||!iguard||!observer||!transaction||zero(transaction,16))return AVX_INVALID;
    struct stat e,i;if(fstat(external,&e)||fstat(internal,&i)||(e.st_dev==i.st_dev&&e.st_ino==i.st_ino))return AVX_INVALID;
    struct volume_binding b={.observer=observer,.observer_ctx=observer_ctx,.internal_guard=iguard,.internal_ctx=ictx,.internal_fd=internal,.record_fd=-1};struct observation_binding guard={eguard,ectx,&b};
    int err=observation_guard(&guard,external);
    if(err){out->intent_code=AVI_INTENT_LOST;out->exchange=result(AVX_LOST,err,AVX_VALIDATE);return AVX_LOST;}
    if(!pin_record(&b)){if(b.record_fd>=0)close(b.record_fd);out->intent_code=AVI_INTENT_CORRUPT;out->exchange=result(AVX_RECOVERY,ESTALE,AVX_VALIDATE);return AVX_RECOVERY;}
    struct atlas_vfat_new_intent in;out->intent_code=atlas_vfat_new_intent_read_guarded(internal,iguard,ictx,transaction,b.receipt,&in);
    if(out->intent_code){close(b.record_fd);out->exchange=result(failure_code(out->intent_code),0,AVX_VALIDATE);return out->exchange.code;}
    out->exchange=atlas_vfat_recovery_observe_guarded(external,observation_guard,&guard,in.name,new_digest_match,&in.new_content,&out->report);
    if(!out->exchange.code){
        struct atlas_vfat_recovery_file *t=&out->report.target,*s=&out->report.stage,*backup=&out->report.backup;
        out->report.state=AVXN_CONFLICT;
        if(!backup->present){
            if(!t->present&&!s->present)out->report.state=AVXN_ABSENT;
            else if(!t->present&&s->present&&s->match==AVXR_MATCH_NEW)out->report.state=AVXN_STAGED;
            else if(t->present&&!s->present&&t->match==AVXR_MATCH_NEW)out->report.state=AVXN_NEW_PRESENT;
        }
    }
    close(b.record_fd);return out->exchange.code;
}
