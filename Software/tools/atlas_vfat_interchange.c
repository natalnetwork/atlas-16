#include "atlas_vfat_interchange.h"
#include <errno.h>
#include <openssl/crypto.h>
#include <openssl/evp.h>
#include <stdlib.h>
#include <string.h>

static int hash(const void *p,size_t n,uint8_t digest[32]){
    unsigned len=0;return EVP_Digest(p,n,digest,&len,EVP_sha256(),NULL)==1&&len==32;
}
static struct atlas_vfat_exchange_result result(int code,int error,int phase){
    return (struct atlas_vfat_exchange_result){code,error,phase};
}
static int export_profile(atlas_store *source,const atlas_fwr_receipt *prior,const char *name,
    atlas_vfat_exchange *dest,const char *dest_name,const void *expected_old,size_t old_n,
    int replace,struct atlas_interchange_export *out){
    if(!out)return AVI_SOURCE_FAILED;
    memset(out,0,sizeof *out);out->phase=AVI_SOURCE_FAILED;
    out->source.lba=UINT32_MAX;out->destination=result(AVX_INVALID,0,AVX_VALIDATE);
    if(!dest||!dest_name){out->source.code=FWR_INVALID_REQUEST;return out->phase;}
    uint8_t *buf=malloc(AVX_MAX_FILE);if(!buf){out->source.code=FWR_ALLOC;return out->phase;}
    size_t n=0;
    if(atlas_store_read_file(source,prior,name,buf,AVX_MAX_FILE,&n,&out->source)!=FWR_OK)goto done;
    if(!hash(buf,n,out->digest)){
        out->source.code=FWR_HASH_FAULT;memset(out->digest,0,32);goto done;
    }
    out->length=(uint32_t)n;
    /* This is an independently verified immutable snapshot, not a
     * guarantee that CURRENT remains unchanged after the capture. */
    if(replace)out->destination=atlas_vfat_exchange_replace(dest,dest_name,expected_old,old_n,buf,n);
    else out->destination=atlas_vfat_exchange_create(dest,dest_name,buf,n);
    out->phase=out->destination.code==AVX_OK?AVI_COMPLETE:AVI_DEST_FAILED;
done:
    OPENSSL_cleanse(buf,AVX_MAX_FILE);free(buf);return out->phase;
}
int atlas_vfat_interchange_export(atlas_store *source,const atlas_fwr_receipt *prior,const char *name,
    atlas_vfat_exchange *dest,const char *dest_name,struct atlas_interchange_export *out){
    return export_profile(source,prior,name,dest,dest_name,NULL,0,0,out);
}
int atlas_vfat_interchange_export_replace(atlas_store *source,const atlas_fwr_receipt *prior,const char *name,
    atlas_vfat_exchange *dest,const char *dest_name,const void *expected_old,size_t old_n,
    struct atlas_interchange_export *out){
    return export_profile(source,prior,name,dest,dest_name,expected_old,old_n,1,out);
}
struct atlas_vfat_exchange_result atlas_vfat_interchange_prepare_import(atlas_vfat_exchange *source,const char *name,
    const uint8_t expected[32],void *output,size_t cap,size_t *count,uint8_t digest[32]){
    uint8_t expected_copy[32];if(expected)memcpy(expected_copy,expected,32);
    if(count)*count=0;
    if(digest)memset(digest,0,32);
    if(!digest||!count||(!output&&cap))return result(AVX_INVALID,EINVAL,AVX_VALIDATE);
    if(cap>AVX_MAX_FILE)cap=AVX_MAX_FILE;
    uint8_t *buf=malloc(cap?cap:1);if(!buf)return result(AVX_IO,ENOMEM,AVX_READ);
    size_t n=0;uint8_t computed[32];
    struct atlas_vfat_exchange_result z=atlas_vfat_exchange_read(source,name,buf,cap,&n);
    if(!z.code){
        if(!hash(buf,n,computed))z=result(AVX_IO,EIO,AVX_READBACK);
        else if(expected&&CRYPTO_memcmp(computed,expected_copy,32))z=result(AVX_VERIFY,0,AVX_READBACK);
        else{if(n)memcpy(output,buf,n);memcpy(digest,computed,32);*count=n;}
    }
    OPENSSL_cleanse(buf,cap?cap:1);free(buf);return z;
}
