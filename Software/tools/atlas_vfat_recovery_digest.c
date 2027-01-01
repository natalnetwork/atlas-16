#include "atlas_vfat_recovery_digest.h"
#include "atlas_vfat_recovery_internal.h"
#include <errno.h>
#include <openssl/crypto.h>
#include <openssl/evp.h>
#include <string.h>
#include <unistd.h>
struct expectations {struct atlas_vfat_content_identity old,new_content;};
static int digest_match(const void *buf,size_t n,const void *ctx,uint32_t *match){
    const struct expectations *e=ctx;uint8_t digest[32];unsigned len=0;
    if(n!=e->old.size&&n!=e->new_content.size)return 0;
    if(EVP_Digest(buf,n,digest,&len,EVP_sha256(),NULL)!=1||len!=32)return EIO;
    if(n==e->old.size&&!CRYPTO_memcmp(digest,e->old.digest,32))*match|=AVXR_MATCH_OLD;
    if(n==e->new_content.size&&!CRYPTO_memcmp(digest,e->new_content.digest,32))*match|=AVXR_MATCH_NEW;
    return 0;
}
struct atlas_vfat_exchange_result atlas_vfat_recovery_inspect_digest_guarded(int fd,
    atlas_vfat_exchange_guard_fn guard,void *ctx,const char *name,const struct atlas_vfat_content_identity *old,
    const struct atlas_vfat_content_identity *new_content,struct atlas_vfat_recovery_report *out){
    if(!out)return (struct atlas_vfat_exchange_result){AVX_INVALID,EINVAL,AVX_VALIDATE};
    memset(out,0,sizeof *out);
    if(!old||!new_content)return (struct atlas_vfat_exchange_result){AVX_INVALID,EINVAL,AVX_VALIDATE};
    struct expectations e={*old,*new_content};
    if(e.old.size>AVX_MAX_FILE||e.new_content.size>AVX_MAX_FILE)
        return (struct atlas_vfat_exchange_result){AVX_LIMIT,0,AVX_VALIDATE};
    return atlas_vfat_recovery_observe_guarded(fd,guard,ctx,name,digest_match,&e,out);
}
struct atlas_vfat_exchange_result atlas_vfat_recovery_inspect_digest(atlas_vfat_mount *mount,
    const char *name,const struct atlas_vfat_content_identity *old,const struct atlas_vfat_content_identity *new_content,
    struct atlas_vfat_recovery_report *out){
    if(!out)return (struct atlas_vfat_exchange_result){AVX_INVALID,EINVAL,AVX_VALIDATE};
    memset(out,0,sizeof *out);
    int m=atlas_vfat_mount_check(mount);
    if(m!=AVM_OK)return (struct atlas_vfat_exchange_result){m==AVM_READONLY?AVX_READONLY:AVX_LOST,ESTALE,AVX_VALIDATE};
    int fd=atlas_vfat_mount_dup_fd(mount);
    if(fd<0)return (struct atlas_vfat_exchange_result){AVX_LOST,errno,AVX_VALIDATE};
    struct atlas_vfat_exchange_result z=atlas_vfat_recovery_inspect_digest_guarded(fd,atlas_vfat_mount_guard,mount,name,old,new_content,out);
    close(fd);return z;
}
