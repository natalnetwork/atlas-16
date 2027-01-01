#include "atlas_vfat_intent_export.h"
#include <errno.h>
#include <openssl/crypto.h>
#include <openssl/evp.h>
#include <stdlib.h>
#include <string.h>
int atlas_vfat_intent_export_replace(atlas_store *source,const atlas_fwr_receipt *prior,const char *name,
    atlas_vfat_exchange *dest,const char *dest_name,const void *old,size_t old_n,int journal,
    atlas_vfat_exchange_guard_fn guard,void *guard_ctx,const uint8_t transaction[16],atlas_vfat_volume_observe_fn observer,void *observer_ctx,
    struct atlas_vfat_intent_export_result *out){
    if(!out)return AVI_SOURCE_FAILED;
    memset(out,0,sizeof *out);out->phase=AVI_SOURCE_FAILED;out->source.lba=UINT32_MAX;
    out->destination.intent_code=AVI_INTENT_INVALID;out->destination.exchange=(struct atlas_vfat_exchange_result){AVX_INVALID,EINVAL,AVX_VALIDATE};
    if(!dest||!dest_name||!source||!prior||!name){out->source.code=FWR_INVALID_REQUEST;return out->phase;}
    uint8_t *buf=malloc(AVX_MAX_FILE);if(!buf){out->source.code=FWR_ALLOC;return out->phase;}
    size_t n=0;unsigned len=0;
    if(atlas_store_read_file(source,prior,name,buf,AVX_MAX_FILE,&n,&out->source)!=FWR_OK)goto done;
    if(EVP_Digest(buf,n,out->digest,&len,EVP_sha256(),NULL)!=1||len!=32){out->source.code=FWR_HASH_FAULT;memset(out->digest,0,32);goto done;}
    out->length=(uint32_t)n;
    int code=atlas_vfat_intent_replace_guarded(dest,dest_name,old,old_n,buf,n,journal,guard,guard_ctx,transaction,observer,observer_ctx,&out->destination);
    out->phase=code==AVX_OK?AVI_COMPLETE:AVI_DEST_FAILED;
done:
    OPENSSL_cleanse(buf,AVX_MAX_FILE);free(buf);return out->phase;
}
