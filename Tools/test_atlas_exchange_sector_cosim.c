/* Host folder snapshot attached read-only to real sector-MMIO RTL.
 * No physical device mapping; transport over test harness stdin/stdout. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../Software/tools/atlas_sector_service.h"
static unsigned checks,reads,writes;
#define CHECK(x) do{++checks;if(!(x)){fprintf(stderr,"FAIL exchange cosim %d: %s\n",__LINE__,#x);exit(1);}}while(0)
static uint32_t tx(unsigned op,unsigned index,uint32_t value){
    printf("%x %x %x\n",op,index,value);fflush(stdout);uint32_t r;CHECK(scanf("%x",&r)==1);return r;
}
static void cw(unsigned reg,uint16_t v){(void)tx(3,reg,v);}
static uint16_t cr(unsigned reg){return (uint16_t)tx(2,reg,0);}
static int br(void *ctx,unsigned a,uint32_t *v){(void)ctx;++reads;*v=tx(0,a,0);return 0;}
static int bw(void *ctx,unsigned a,uint32_t v){(void)ctx;++writes;(void)tx(1,a,v);return 0;}
static void read_sector(unsigned lba){
    cw(0,0);cw(2,(uint16_t)lba);cw(3,0);cw(0,2);
}
int main(int argc,char **argv){
    CHECK(argc==2);
    atlas_disk_image image=ATLAS_DISK_IMAGE_INIT;
    CHECK(atlas_image_open(&image,argv[1],false)==ATLAS_IMAGE_OK&&!image.writable);
    CHECK(image.sectors>=2&&image.sectors<=32767);
    CHECK(tx(0,0x1f,0)==0x41543136);CHECK(tx(0,0x1e,0)==0x00010000);
    atlas_sector_service service={0};atlas_sector_bus bus={.read=br,.write=bw};
    CHECK(atlas_sector_service_arm(&service,bus,&image,0x7e1420u)==ATLAS_SERVICE_ARMED);
    uint8_t expected[512],before[512],after[512];
    CHECK(atlas_image_read(&image,0,before)==ATLAS_IMAGE_OK);
    CHECK(before[0]=='A'&&before[1]=='T'&&before[2]=='F'&&before[3]=='S');
    for(unsigned lba=0;lba<image.sectors;lba++){
        CHECK(atlas_image_read(&image,lba,expected)==ATLAS_IMAGE_OK);
        read_sector(lba);CHECK(atlas_sector_service_poll(&service)==ATLAS_SERVICE_COMPLETE);CHECK(cr(1)==0x15);
        for(unsigned j=0;j<256;j++){
            cw(4,j);CHECK(cr(1)==0x95);
            CHECK(cr(5)==((uint16_t)expected[2*j] | (uint16_t)expected[2*j+1]<<8));
        }
    }
    // A malicious/mistaken guest WRITE must not mutate the host snapshot.
    cw(0,0);cw(0,1);
    for(unsigned j=0;j<256;j++){cw(4,j);cw(5,0xa55au);}
    cw(2,0);cw(3,0);cw(0,3);
    CHECK(atlas_sector_service_poll(&service)==ATLAS_SERVICE_MEDIA_ERROR);
    CHECK(service.media_status==ATLAS_IMAGE_READ_ONLY);
    CHECK(cr(1)==0x0d&&cr(6)==((ATLAS_IMAGE_READ_ONLY<<8)|3));
    CHECK(atlas_image_read(&image,0,after)==ATLAS_IMAGE_OK);
    CHECK(!memcmp(before,after,512));
    fprintf(stderr,"PASS ordinary-folder snapshot via real Avalon sector service: %u checks, %u reads, %u writes, %llu sectors, denied guest write\n",
            checks,reads,writes,(unsigned long long)image.sectors);
    atlas_image_close(&image);return 0;
}
