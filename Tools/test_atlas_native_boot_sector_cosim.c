#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <errno.h>
#include <fcntl.h>
#include <openssl/crypto.h>
#include <openssl/evp.h>
#include "../Software/tools/atlas_boot_disk.h"
#include "../Software/tools/atlas_boot_sector_guard.h"
#ifdef ATLAS_BOOT_MEDIA_SESSION_CASE
#include "../Software/tools/atlas_boot_media_session.h"
#endif

static unsigned checks, reads, writes, data_reads;
#define CHECK(x) do{++checks;if(!(x)){fprintf(stderr,"FAIL boot disk cosim line %d: %s\n",__LINE__,#x);exit(1);}}while(0)
static uint32_t tx(unsigned op,unsigned reg,uint32_t v){printf("%x %x %x\n",op,reg,v);fflush(stdout);uint32_t r;CHECK(scanf("%x",&r)==1);return r;}
static void cw(unsigned reg,uint16_t v){(void)tx(3,reg,v);}
static uint16_t cr(unsigned reg){return (uint16_t)tx(2,reg,0);}
static int hr(void*c,unsigned a,uint32_t*v){(void)c;reads++;if(a==ATLAS_HPS_DATA)data_reads++;*v=tx(0,a,0);return 0;}
static int hw(void*c,unsigned a,uint32_t v){(void)c;writes++;(void)tx(1,a,v);return 0;}
static bool fence(void*c,uint64_t epoch){return *(uint64_t*)c==epoch;}
static void request_read(uint32_t lba){cw(0,0);cw(2,(uint16_t)lba);cw(3,(uint16_t)(lba>>16));cw(0,2);}
static void consume(uint8_t buf[512]){CHECK(cr(1)==0x15);for(unsigned i=0;i<256;i++){cw(4,i);CHECK(cr(1)==0x95);uint16_t v=cr(5);buf[2*i]=(uint8_t)v;buf[2*i+1]=(uint8_t)(v>>8);}}
int main(int argc,char **argv){
 CHECK(argc==3&&strlen(argv[2])==64);uint8_t expected[32];for(unsigned i=0;i<32;i++){unsigned n;CHECK(sscanf(argv[2]+2*i,"%2x",&n)==1);expected[i]=(uint8_t)n;}
 atlas_sector_bus lower={.read=hr,.write=hw};uint64_t epoch=42;
#ifdef ATLAS_BOOT_MEDIA_SESSION_CASE
 atlas_boot_media_session media=ATLAS_BOOT_MEDIA_INIT;
 CHECK(atlas_boot_media_begin(&media,lower,&epoch,fence,42,0xa71a5001,argv[1],expected)==ATLAS_SERVICE_ARMED);
 atlas_disk_image *image=&media.disk;CHECK(image->sectors==27&&media.stage==ATLAS_BOOT_MEDIA_RUNNING);
 #define POLL() atlas_boot_media_poll(&media)
#else
 atlas_disk_image direct=ATLAS_DISK_IMAGE_INIT;atlas_disk_image *image=&direct;
 CHECK(atlas_boot_disk_open(image,argv[1],expected)==ATLAS_BOOT_DISK_OK&&image->sectors==27);
 atlas_boot_sector_guard guard={0};atlas_sector_service service={0};
 CHECK(atlas_boot_sector_guard_open(&guard,lower,&epoch,fence,42)==0);
 CHECK(atlas_sector_service_arm_readonly(&service,atlas_boot_sector_guard_bus(&guard),image,0xa71a5001)==ATLAS_SERVICE_ARMED);
 #define POLL() atlas_sector_service_poll(&service)
#endif
 EVP_MD_CTX *ctx=EVP_MD_CTX_new();CHECK(ctx&&EVP_DigestInit_ex(ctx,EVP_sha256(),NULL)==1);uint8_t buf[512],source[512],actual[32];unsigned len=0;
 for(uint32_t i=0;i<27;i++){
  request_read(i);CHECK(POLL()==ATLAS_SERVICE_COMPLETE);consume(buf);
  CHECK(atlas_image_read(image,i,source)==ATLAS_IMAGE_OK&&memcmp(buf,source,512)==0);
  CHECK(EVP_DigestUpdate(ctx,buf,512)==1);
 }
 CHECK(EVP_DigestFinal_ex(ctx,actual,&len)==1&&len==32&&CRYPTO_memcmp(actual,expected,32)==0);EVP_MD_CTX_free(ctx);
 cw(0,0);cw(0,1);for(unsigned i=0;i<256;i++){cw(4,i);cw(5,0xdead);}cw(2,1);cw(3,0);cw(0,3);
 unsigned before=data_reads;CHECK(POLL()==ATLAS_SERVICE_MEDIA_ERROR&&data_reads==before);
 CHECK(cr(1)==0x0d&&cr(6)==((ATLAS_IMAGE_READ_ONLY<<8)|3));
 request_read(1);CHECK(POLL()==ATLAS_SERVICE_COMPLETE);consume(buf);CHECK(atlas_image_read(image,1,source)==ATLAS_IMAGE_OK&&memcmp(buf,source,512)==0);
 unsigned r=reads,w=writes;
#ifdef ATLAS_BOOT_MEDIA_SESSION_CASE
 int fd=image->fd;epoch=43;CHECK(POLL()==ATLAS_SERVICE_LINK_ERROR&&reads==r&&writes==w&&media.guard.faulted);
 CHECK(media.stage==ATLAS_BOOT_MEDIA_FAULTED&&image->fd==-1&&!media.owns_disk);errno=0;CHECK(fcntl(fd,F_GETFD)==-1&&errno==EBADF);
 CHECK(POLL()==ATLAS_SERVICE_LINK_ERROR&&reads==r&&writes==w);
 CHECK(atlas_boot_media_begin(&media,lower,&epoch,fence,43,0xa71a5002,argv[1],expected)==ATLAS_SERVICE_PROTOCOL_ERROR&&reads==r&&writes==w);
 fprintf(stderr,"PASS immutable media session retired without rearm or subsequent bus access; ");
#else
 epoch=43;CHECK(POLL()==ATLAS_SERVICE_LINK_ERROR&&reads==r&&writes==w&&guard.faulted);atlas_image_close(image);
#endif
 fprintf(stderr,"PASS all 27 sealed native SDK sectors over actual RTL; exact SHA, rejected write and revoked fence; checks=%u reads=%u writes=%u\n",checks,reads,writes);return 0;
}
