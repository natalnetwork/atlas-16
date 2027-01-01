#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif
#ifndef _FILE_OFFSET_BITS
#define _FILE_OFFSET_BITS 64
#endif
#include "atlas_boot_disk.h"
#include <errno.h>
#include <fcntl.h>
#include <openssl/crypto.h>
#include <openssl/evp.h>
#include <stdio.h>
#include <sys/file.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

static bool write_all(int fd,const uint8_t *data,size_t size)
{
    while(size){ssize_t n=write(fd,data,size);if(n<0&&errno==EINTR)continue;
        if(n<=0||(size_t)n>size)return false;
        data+=(size_t)n;size-=(size_t)n;}
    return true;
}

atlas_boot_disk_status atlas_boot_disk_open(atlas_disk_image *out,
    const char *path,const uint8_t expected[ATLAS_BOOT_DISK_SHA_BYTES])
{
    if(!out||out->fd!=-1||!path||!*path||!expected)return ATLAS_BOOT_DISK_ARGUMENT;
    unsigned nonzero=0;for(unsigned i=0;i<ATLAS_BOOT_DISK_SHA_BYTES;i++)nonzero|=expected[i];
    if(!nonzero)return ATLAS_BOOT_DISK_ARGUMENT;
    atlas_disk_image input=ATLAS_DISK_IMAGE_INIT;
    if(atlas_image_open(&input,path,false)!=ATLAS_IMAGE_OK)return ATLAS_BOOT_DISK_SOURCE;
    atlas_boot_disk_status result=ATLAS_BOOT_DISK_SOURCE;int copy=-1,ro=-1;
    EVP_MD_CTX *ctx=NULL;
    if(!input.sectors||input.sectors>ATLAS_BOOT_DISK_MAX_SECTORS){result=ATLAS_BOOT_DISK_SIZE;goto done;}
    copy=memfd_create("atlas-boot-disk",MFD_CLOEXEC|MFD_ALLOW_SEALING);
    if(copy<0){result=ATLAS_BOOT_DISK_SEAL;goto done;}
    ctx=EVP_MD_CTX_new();if(!ctx||EVP_DigestInit_ex(ctx,EVP_sha256(),NULL)!=1)goto done;
    uint8_t sector[ATLAS_SECTOR_BYTES],digest[EVP_MAX_MD_SIZE];unsigned len=0;
    for(uint32_t lba=0;(uint64_t)lba<input.sectors;lba++){
        if(atlas_image_read(&input,lba,sector)!=ATLAS_IMAGE_OK||
           EVP_DigestUpdate(ctx,sector,sizeof sector)!=1||!write_all(copy,sector,sizeof sector))goto done;
    }
    if(EVP_DigestFinal_ex(ctx,digest,&len)!=1||len!=ATLAS_BOOT_DISK_SHA_BYTES||
       CRYPTO_memcmp(digest,expected,ATLAS_BOOT_DISK_SHA_BYTES)!=0){result=ATLAS_BOOT_DISK_DIGEST;goto done;}
    result=ATLAS_BOOT_DISK_SEAL;
    int required=F_SEAL_WRITE|F_SEAL_GROW|F_SEAL_SHRINK|F_SEAL_SEAL;
    if(fcntl(copy,F_ADD_SEALS,required)!=0||fcntl(copy,F_GET_SEALS)!=required)goto done;
    char proc[64];int n=snprintf(proc,sizeof proc,"/proc/self/fd/%d",copy);
    if(n<=0||(size_t)n>=sizeof proc)goto done;
    ro=open(proc,O_RDONLY|O_CLOEXEC);if(ro<0)goto done;
    struct stat a,b;int flags=fcntl(ro,F_GETFL);
    if(flags<0||(flags&O_ACCMODE)!=O_RDONLY||fcntl(ro,F_GET_SEALS)!=required||
       fstat(copy,&a)||fstat(ro,&b)||!S_ISREG(b.st_mode)||a.st_dev!=b.st_dev||a.st_ino!=b.st_ino||
       a.st_size!=b.st_size||(uint64_t)b.st_size!=input.sectors*ATLAS_SECTOR_BYTES||flock(ro,LOCK_SH|LOCK_NB)!=0)goto done;
    /* Verify the actual sealed file independently of the bytes handed
     * to write(). Even an internal copy fault or modification before
     * sealing cannot be admitted under the original source digest. */
    if(EVP_DigestInit_ex(ctx,EVP_sha256(),NULL)!=1)goto done;
    for(uint32_t lba=0;(uint64_t)lba<input.sectors;lba++){
        size_t got=0;off_t off=(off_t)((uint64_t)lba*ATLAS_SECTOR_BYTES);
        while(got<sizeof sector){ssize_t nread=pread(ro,sector+got,sizeof sector-got,off+(off_t)got);
            if(nread<0&&errno==EINTR)continue;
            if(nread<=0||(size_t)nread>sizeof sector-got)goto done;
            got+=(size_t)nread;}
        if(EVP_DigestUpdate(ctx,sector,sizeof sector)!=1)goto done;
    }
    if(EVP_DigestFinal_ex(ctx,digest,&len)!=1||len!=ATLAS_BOOT_DISK_SHA_BYTES||
       CRYPTO_memcmp(digest,expected,ATLAS_BOOT_DISK_SHA_BYTES)!=0){result=ATLAS_BOOT_DISK_DIGEST;goto done;}
    *out=(atlas_disk_image){.fd=ro,.sectors=input.sectors,.writable=false,.poisoned=false};ro=-1;
    result=ATLAS_BOOT_DISK_OK;
done:
    EVP_MD_CTX_free(ctx);if(ro>=0)close(ro);if(copy>=0)close(copy);atlas_image_close(&input);
    return result;
}
