#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <unistd.h>
#include "../Software/tools/atlas_sector_service.h"
#include "../Software/tools/atlas_boot_disk.h"
#include "../Software/tools/atlas_boot_sector_guard.h"
#include <openssl/evp.h>
#include <string.h>

static unsigned checks, writes, reads, data_reads, data_writes;
#define CHECK(expr) do { ++checks; if (!(expr)) { \
    fprintf(stderr, "FAIL cosim line %d: %s\n", __LINE__, #expr); exit(1); } } while (0)
static uint32_t transact(unsigned op, unsigned reg, uint32_t value)
{
    printf("%x %x %x\n",op,reg,value);fflush(stdout);
    uint32_t result;CHECK(scanf("%x",&result)==1);return result;
}
static void cw(unsigned reg,uint16_t v){(void)transact(3,reg,v);}
static uint16_t cr(unsigned reg){return (uint16_t)transact(2,reg,0);}
static bool cancel_on_complete;
/* Synthetic authority only, no physical provider. Deliberate withdrawal
 * must stop the adapter before any further transport side effect. */
static bool test_fence(void *context,uint64_t epoch){return *(uint64_t*)context==epoch;}

static int br(void *ctx,unsigned reg,uint32_t *value)
{
    (void)ctx;++reads;if(reg==ATLAS_HPS_DATA)++data_reads;*value=transact(0,reg,0);return 0;
}
static int bw(void *ctx,unsigned reg,uint32_t value)
{
    (void)ctx;++writes;if(reg==ATLAS_HPS_DATA)++data_writes;
    if(cancel_on_complete&&reg==ATLAS_HPS_ACTION&&value==ATLAS_HPS_SUCCESS)
        cw(0,4); // cancel immediately before host SUCCESS, after media write
    (void)transact(1,reg,value);return 0;
}
static uint16_t word(unsigned i){return (uint16_t)(0x89adu^(i<<8)^i);}
static void start_write(unsigned lba)
{
    cw(0,1);
    for(unsigned i=0;i<256;++i){cw(4,i);cw(5,word(i));}
    CHECK((cr(1)&0x21)==0x21);
    cw(2,(uint16_t)lba);cw(3,0);cw(0,3);
}
int main(int argc,char **argv)
{
    CHECK(argc==2||argc==3);
    char path[1024];int n=snprintf(path,sizeof path,"%s/image",argv[1]);
    CHECK(n>0&&(size_t)n<sizeof path);
    int fd=open(path,O_CREAT|O_EXCL|O_RDWR,0600);
    CHECK(fd>=0&&ftruncate(fd,3*512)==0&&close(fd)==0);
    atlas_disk_image image=ATLAS_DISK_IMAGE_INIT;
    CHECK(atlas_image_open(&image,path,true)==ATLAS_IMAGE_OK);
    if(argc==3){CHECK(transact(0,0x1f,0)==0x41543136);CHECK(transact(0,0x1e,0)==0x00010000);}
    atlas_sector_service service={0};
    atlas_sector_bus bus={.read=br,.write=bw};
    CHECK(atlas_sector_service_arm(&service,bus,&image,0x76543210)==ATLAS_SERVICE_ARMED);
    CHECK(cr(1)==1);
    start_write(1);
    CHECK(atlas_sector_service_poll(&service)==ATLAS_SERVICE_COMPLETE);
    CHECK(cr(1)==5);
    uint8_t data[512];
    CHECK(atlas_image_read(&image,1,data)==ATLAS_IMAGE_OK);
    for(unsigned i=0;i<256;++i)CHECK(data[2*i]==(word(i)&255)&&data[2*i+1]==(word(i)>>8));
    cw(0,0);cw(2,1);cw(3,0);cw(0,2);
    CHECK(atlas_sector_service_poll(&service)==ATLAS_SERVICE_COMPLETE);
    CHECK(cr(1)==0x15);
    for(unsigned i=0;i<256;++i){cw(4,i);CHECK(cr(1)==0x95&&cr(5)==word(i));}
    cw(0,0);cw(2,8);cw(0,2);
    CHECK(atlas_sector_service_poll(&service)==ATLAS_SERVICE_MEDIA_ERROR);
    CHECK(cr(1)==0x0d&&cr(6)==((ATLAS_IMAGE_BOUNDS<<8)|3));
    cw(0,0);
    start_write(2);cancel_on_complete=true;
    CHECK(atlas_sector_service_poll(&service)==ATLAS_SERVICE_WRITE_UNCERTAIN);
    CHECK(cr(1)==0x0d&&cr(6)==6);
    CHECK(atlas_image_read(&image,2,data)==ATLAS_IMAGE_OK);
    for(unsigned i=0;i<256;++i)CHECK(data[2*i]==(word(i)&255)&&data[2*i+1]==(word(i)>>8));
    unsigned count=writes;
    CHECK(atlas_sector_service_poll(&service)==ATLAS_SERVICE_PROTOCOL_ERROR&&writes==count);
    (void)transact(4,0,0);
    CHECK(cr(1)==0);
    cancel_on_complete=false;
    service=(atlas_sector_service){0};
    CHECK(atlas_sector_service_arm(&service,bus,&image,0x12345678)==ATLAS_SERVICE_ARMED);
    CHECK(cr(1)==1);
    atlas_image_close(&image);
    /* The isolated boot image is sealed and pinned against a separately
     * constructed expected image, not its mutable source file. */
    uint8_t expected[1536]={0},digest[32];unsigned digest_len=0;
    for(unsigned lba=1;lba<=2;lba++)for(unsigned i=0;i<256;i++){
        expected[lba*512+2*i]=(uint8_t)word(i);expected[lba*512+2*i+1]=(uint8_t)(word(i)>>8);
    }
    CHECK(EVP_Digest(expected,sizeof expected,digest,&digest_len,EVP_sha256(),NULL)==1&&digest_len==32);
    CHECK(atlas_boot_disk_open(&image,path,digest)==ATLAS_BOOT_DISK_OK&&!image.writable);
    fd=open(path,O_WRONLY|O_CLOEXEC);CHECK(fd>=0);memset(data,0xff,sizeof data);CHECK(pwrite(fd,data,sizeof data,512)==sizeof data&&close(fd)==0);
    (void)transact(4,0,0);CHECK(cr(1)==0);service=(atlas_sector_service){0};
    uint64_t generation=42;atlas_boot_sector_guard guard={0};
    CHECK(atlas_boot_sector_guard_open(&guard,bus,&generation,test_fence,42)==0);
    CHECK(atlas_sector_service_arm_readonly(&service,atlas_boot_sector_guard_bus(&guard),&image,0x82371245)==ATLAS_SERVICE_ARMED);
    cw(2,1);cw(3,0);cw(0,2);CHECK(atlas_sector_service_poll(&service)==ATLAS_SERVICE_COMPLETE&&cr(1)==0x15);
    for(unsigned i=0;i<256;i++){cw(4,i);CHECK(cr(1)==0x95&&cr(5)==word(i));}
    cw(0,0);start_write(1);unsigned before_dr=data_reads,before_dw=data_writes;
    CHECK(atlas_sector_service_poll(&service)==ATLAS_SERVICE_MEDIA_ERROR);
    CHECK(cr(1)==0x0d&&cr(6)==((ATLAS_IMAGE_READ_ONLY<<8)|3));
    CHECK(data_reads==before_dr&&data_writes==before_dw);
    cw(0,0);cw(2,1);cw(3,0);cw(0,2);CHECK(atlas_sector_service_poll(&service)==ATLAS_SERVICE_COMPLETE&&cr(1)==0x15);
    for(unsigned i=0;i<256;i++){cw(4,i);CHECK(cr(1)==0x95&&cr(5)==word(i));}
    unsigned old_reads=reads,old_writes=writes;generation=43;
    CHECK(atlas_sector_service_poll(&service)==ATLAS_SERVICE_LINK_ERROR&&guard.faulted&&reads==old_reads&&writes==old_writes);
    CHECK(atlas_sector_service_poll(&service)==ATLAS_SERVICE_PROTOCOL_ERROR&&reads==old_reads&&writes==old_writes);
    atlas_image_close(&image);
    fprintf(stderr,"PASS sealed boot-sector actual RTL, guest write rejected without payload, subsequent read remains exact; typed guard stops on fence withdrawal\n");
    fprintf(stderr,"PASS host+RTL sector co-simulation %u checks, %u HPS reads %u writes\n",checks,reads,writes);
    return 0;
}
