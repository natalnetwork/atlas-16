#define _GNU_SOURCE
#include "atlas_vfat_volume_receipt_internal.h"
#include "atlas_vfat_device_scope_internal.h"
#include <errno.h>
#include <fcntl.h>
#include <linux/magic.h>
#include <openssl/crypto.h>
#include <openssl/evp.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/statfs.h>
#include <unistd.h>
struct atlas_vfat_volume_receipt {
    atlas_vfat_mount *mount;atlas_vfat_device_scope *scope;atlas_vfat_unmounted_scope *original;
    uint8_t boot[16],receipt[32];int admitted,lost;
};
static int nibble(unsigned char c){if(c>='0'&&c<='9')return c-'0';if(c>='a'&&c<='f')return c-'a'+10;return -1;}
static int boot_id(uint8_t out[16]){
    int fd=open("/proc/sys/kernel/random/boot_id",O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);if(fd<0)return 0;
    struct stat s;struct statfs fs;char b[38];size_t n=0;unsigned interrupted=0;int ok=0;
    if(fstat(fd,&s)||!S_ISREG(s.st_mode)||fstatfs(fd,&fs)||(unsigned long)fs.f_type!=PROC_SUPER_MAGIC)goto done;
    while(n<sizeof b){ssize_t k=read(fd,b+n,sizeof b-n);if(k<0&&errno==EINTR&&++interrupted<=7)continue;if(k<0)goto done;if(!k)break;n+=(size_t)k;}
    if(n!=37||b[36]!='\n')goto done;
    unsigned at=0;int hi=-1,nonzero=0;
    for(unsigned i=0;i<36;i++){
        if(i==8||i==13||i==18||i==23){if(b[i]!='-'||hi!=-1)goto done;continue;}
        int v=nibble((unsigned char)b[i]);if(v<0)goto done;
        if(hi<0)hi=v;else {if(at>=16)goto done;out[at]=(uint8_t)(hi*16+v);nonzero|=out[at++];hi=-1;}
    }
    ok=at==16&&hi==-1&&nonzero;
done:
    close(fd);if(!ok)memset(out,0,16);return ok;
}
static int digest(const uint8_t boot[16],const uint8_t *wire,size_t n,uint8_t out[32]){
    static const char domain[]="ATLAS16-VFAT-SAME-BOOT-1";unsigned k=0;
    EVP_MD_CTX *ctx=EVP_MD_CTX_new();if(!ctx)return 0;
    int ok=EVP_DigestInit_ex(ctx,EVP_sha256(),NULL)==1&&EVP_DigestUpdate(ctx,domain,sizeof domain)==1&&
        EVP_DigestUpdate(ctx,boot,16)==1&&EVP_DigestUpdate(ctx,wire,n)==1&&EVP_DigestFinal_ex(ctx,out,&k)==1&&k==32;
    EVP_MD_CTX_free(ctx);return ok;
}
int atlas_vfat_volume_receipt_observe(void *context,int fd,uint8_t out[32]){
    if(!out)return EINVAL;
    memset(out,0,32);atlas_vfat_volume_receipt *p=context;if(!p||p->lost)return ESTALE;
    uint8_t a[16],b[16],wire[ATLAS_VFAT_SCOPE_WIRE_MAX],receipt[32];size_t n=0;
    if(!boot_id(a)||(p->original?atlas_vfat_unmounted_scope_live_wire(p->original,p->mount,fd,wire,&n):
        atlas_vfat_device_scope_live_wire(p->scope,p->mount,fd,wire,&n))!=AVDS_PRESENT||!n||
       !boot_id(b)||CRYPTO_memcmp(a,b,16)||!digest(a,wire,n,receipt)||
       (p->admitted&&(CRYPTO_memcmp(a,p->boot,16)||CRYPTO_memcmp(receipt,p->receipt,32)))){
        p->lost=1;return ESTALE;
    }
    if(!p->admitted){memcpy(p->boot,a,16);memcpy(p->receipt,receipt,32);p->admitted=1;}
    memcpy(out,receipt,32);return 0;
}
static int open_receipt(atlas_vfat_mount *mount,atlas_vfat_unmounted_scope *original,atlas_vfat_volume_receipt **out){
    if(!out)return AVDS_UNAVAILABLE;
    *out=NULL;atlas_vfat_volume_receipt *p=calloc(1,sizeof *p);if(!p)return AVDS_UNAVAILABLE;
    p->mount=mount;p->original=original;
    int rc=original?AVDS_PRESENT:atlas_vfat_device_scope_open(mount,&p->scope);
    if(rc==AVDS_PRESENT){int fd=atlas_vfat_mount_dup_fd(mount);uint8_t receipt[32];
        if(fd<0)rc=AVDS_CHANGED;
        else{if(atlas_vfat_volume_receipt_observe(p,fd,receipt))rc=AVDS_CHANGED;close(fd);}}
    if(rc!=AVDS_PRESENT){atlas_vfat_volume_receipt_close(p);return rc;}
    *out=p;return AVDS_PRESENT;
}
int atlas_vfat_volume_receipt_open(atlas_vfat_mount *mount,atlas_vfat_volume_receipt **out){
    return open_receipt(mount,NULL,out);
}
int atlas_vfat_volume_receipt_open_original(atlas_vfat_mount *mount,atlas_vfat_unmounted_scope *original,atlas_vfat_volume_receipt **out){
    if(!out)return AVDS_UNAVAILABLE;
    *out=NULL;if(!mount||!original)return AVDS_UNAVAILABLE;
    return open_receipt(mount,original,out);
}
void atlas_vfat_volume_receipt_close(atlas_vfat_volume_receipt *p){if(p){atlas_vfat_device_scope_close(p->scope);free(p);}}
