/* Explicit HPS administrator preflight. No autostart, device discovery,
 * guest requests, namespace attachment, RW transition, repair or write.
 * Built as a separate ARM diagnostic component, not a boot image. */
#define _GNU_SOURCE
#include "atlas_vfat_preflight.h"
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <openssl/crypto.h>
#include <string.h>
#include <unistd.h>
#if !defined(__arm__) || __BYTE_ORDER__!=__ORDER_LITTLE_ENDIAN__
#error "This executable pins the approved ARMhf checker only"
#endif
static const uint8_t checker_sha[32]={
    0xf4,0x43,0x9e,0x6e,0x63,0x75,0x33,0x74,0xa6,0x03,0x20,0xf9,0x4e,0xcc,0x20,0xc1,
    0x4e,0x88,0x02,0xfa,0x2e,0x95,0x6e,0x5f,0xc8,0x44,0x07,0x53,0x80,0xf4,0x28,0xcb
};
static int canonical_name(const char *s){
    if(!s||!s[0]||s[0]=='.')return 0;
    for(size_t i=0;;i++){
        if(i>63)return 0;
        unsigned char c=(unsigned char)s[i];if(!c)return 1;
        if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='-'||c=='_'||c=='.'))return 0;
    }
}
static int number(const char *s,uint64_t max,uint64_t *out){
    if(!s||!*s||(*s=='0'&&s[1]))return 0;
    uint64_t n=0;
    for(;*s;++s){
        if(*s<'0'||*s>'9')return 0;
        unsigned d=(unsigned)(*s-'0');if(d>max||n>(max-d)/10)return 0;n=n*10+d;
    }
    *out=n;return 1;
}
static const char *offline_description(int code){
    switch(code){
        case AVO_CLEAR_SCOPE_ONLY:return "Read-only filesystem check accepted; no write authority";
        case AVO_INVALID:return "Invalid checker request or administrator process";
        case AVO_CHECKER_IDENTITY:return "Approved ARM filesystem checker missing, changed or wrong digest";
        case AVO_SANDBOX:return "Required checker syscall restriction or child execution unavailable";
        case AVO_TIMEOUT:return "Filesystem checker exceeded its time budget; leave device unmounted";
        case AVO_OUTPUT_REFUSED:return "Unexpected or excessive checker output; leave device unmounted";
        case AVO_CHECK_REFUSED:return "Filesystem checker detected errors; explicit inspection required, no automatic repair";
        default:return "Unknown offline check result; leave device unmounted";
    }
}
static const char *read_description(int code){
    switch(code){
    case AVRR_INVALID:return "Invalid name, mask or request";
    case AVRR_NOT_FOUND:return "File not found";
    case AVRR_NOT_REGULAR:return "Not a regular file";
    case AVRR_SCOPE_LOST:return "Read-only device witness changed; close without retry";
    case AVRR_IO:return "Read or catalog I/O failed";
    case AVRR_LIMIT:return "File size or catalog count exceeds supported limit; select a narrower mask or smaller file";
    case AVRR_DIGEST:return "File digest mismatch";
    case AVRR_HASH:return "File digest computation failed";
    default:return "Unknown read-only inspection result";
    }
}
static int usage(void){
    fputs("Usage: media-preflight (--verify-only|--provisional-ro) DEVICE_BASENAME MAJOR MINOR DISKSEQ TIMEOUT_MS\n"
          "       media-preflight --list DEVICE_BASENAME MAJOR MINOR DISKSEQ TIMEOUT_MS MASK\n"
          "       media-preflight --capture-info DEVICE_BASENAME MAJOR MINOR DISKSEQ TIMEOUT_MS FILE\n"
          "Explicit administrator selection only. Read-only inspection; no write release.\n",stderr);
    return 2;
}
int main(int argc,char **argv){
    uint64_t major,minor,seq,timeout;
    if(argc!=7&&argc!=8)return usage();
    int verify=!strcmp(argv[1],"--verify-only"),provisional=!strcmp(argv[1],"--provisional-ro");
    int list=!strcmp(argv[1],"--list"),capture=!strcmp(argv[1],"--capture-info");
    if((argc==7&&!(verify||provisional))||(argc==8&&!(list||capture))||
       (list&&atlas_vfat_ro_mask_match("A.TXT",argv[7])<0)||
       (capture&&atlas_vfat_ro_mask_match(argv[7],NULL)<0)||
       !canonical_name(argv[2])||!number(argv[3],UINT32_MAX,&major)||!major||
       !number(argv[4],UINT32_MAX,&minor)||!number(argv[5],UINT64_MAX,&seq)||!seq||
       !number(argv[6],300000,&timeout)||timeout<100)return usage();
    int checker=open("/libexec/atlas/fsck.fat",O_RDONLY|O_CLOEXEC|O_NOFOLLOW);
    if(checker<0){fputs("Approved ARM filesystem checker unavailable; device not opened.\n",stderr);return 3;}
    atlas_vfat_preflight *p=NULL;
    int rc=atlas_vfat_preflight_open(argv[2],(uint32_t)major,(uint32_t)minor,seq,&p);
    if(rc!=AVPF_HELD_SCOPE_ONLY){fprintf(stderr,"Device scope refused: %s (%d)\n",atlas_vfat_preflight_description(rc),rc);close(checker);return 3;}
    puts("Device scope: exact exclusive read-only device; no mount or write authority.");
    struct atlas_vfat_header_report h;int detail=AVFH_INVALID;
    rc=atlas_vfat_preflight_header(p,&detail,&h);
    if(rc!=AVPF_HELD_SCOPE_ONLY){
        fprintf(stderr,"Header refused: %s (%d); %s\n",atlas_vfat_header_description(detail),detail,atlas_vfat_preflight_description(rc));
        atlas_vfat_preflight_close(p);close(checker);return 4;
    }
    puts("FAT32 header flags clear; full read-only filesystem check required.");
    if(!strcmp(argv[1],"--verify-only")){
        struct atlas_vfat_offline_report r;
        rc=atlas_vfat_preflight_offline_check(p,checker,checker_sha,(unsigned)timeout,&detail,&r);
        if(rc!=AVPF_HELD_SCOPE_ONLY){
            fprintf(stderr,"Offline check refused: %s (%d); %s\n",offline_description(detail),detail,atlas_vfat_preflight_description(rc));
            atlas_vfat_preflight_close(p);close(checker);return 5;
        }
        printf("Verified read-only filesystem: %u files, %u used clusters. No mount or write release.\n",r.files,r.used_clusters);
        atlas_vfat_preflight_close(p);close(checker);return 0;
    }
    atlas_vfat_provisional_ro *ro=NULL;
    rc=atlas_vfat_provisional_ro_open(&p,checker,checker_sha,(unsigned)timeout,&ro);
    if(rc!=AVPF_RO_DETACHED){
        fprintf(stderr,"Provisional read-only transition refused: %s (%d); no write release.\n",atlas_vfat_preflight_description(rc),rc);
        atlas_vfat_preflight_close(p);close(checker);return 5;
    }
    if(list){
        struct atlas_vfat_ro_entry entries[ATLAS_VFAT_RO_DIR_MAX];
        struct atlas_vfat_ro_dir_report result;
        rc=atlas_vfat_provisional_ro_list(ro,argv[7],entries,ATLAS_VFAT_RO_DIR_MAX,&result);
        atlas_vfat_provisional_ro_close(ro);close(checker);
        if(rc!=AVRR_OK){fprintf(stderr,"Catalog refused: %s (%d); no write release.\n",read_description(rc),rc);return 6;}
        for(unsigned i=0;i<result.matched;++i)printf("%s %u bytes\n",entries[i].name,entries[i].size);
        printf("Matched %u; examined %u; directories %u; unsupported %u; too large %u; recovery artifacts %u\n",
            result.matched,result.examined,result.directories,result.unsupported,result.too_large,result.recovery_artifacts);
        puts("Read-only catalog; closed without attachment or write release.");
        return 0;
    }
    if(capture){
        uint8_t *data=malloc(ATLAS_VFAT_RO_CAPTURE_MAX),digest[32];size_t got=0;
        rc=data?atlas_vfat_provisional_ro_capture(ro,argv[7],NULL,data,ATLAS_VFAT_RO_CAPTURE_MAX,&got,digest):AVRR_IO;
        atlas_vfat_provisional_ro_close(ro);close(checker);
        if(data){OPENSSL_cleanse(data,ATLAS_VFAT_RO_CAPTURE_MAX);free(data);}
        if(rc!=AVRR_OK){fprintf(stderr,"Capture refused: %s (%d); no write release.\n",read_description(rc),rc);return 6;}
        printf("Captured %zu bytes; SHA256 ",got);
        for(unsigned i=0;i<32;++i)printf("%02x",(unsigned)digest[i]);
        puts("; no import or write release.");
        return 0;
    }
    rc=atlas_vfat_provisional_ro_check(ro);
    atlas_vfat_provisional_ro_close(ro);close(checker);
    if(rc!=AVPF_RO_DETACHED){fputs("Provisional read-only witness changed; no write release.\n",stderr);return 5;}
    puts("Verified detached read-only mount and second filesystem check; closed without attachment or write release.");
    return 0;
}
