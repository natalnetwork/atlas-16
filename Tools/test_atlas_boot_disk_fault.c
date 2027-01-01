#define _GNU_SOURCE
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include "../Software/tools/atlas_boot_disk.h"

static unsigned injected;
static ssize_t corrupt_write(int fd,const void *p,size_t n)
{
    if(!injected && n>0 && n<=ATLAS_SECTOR_BYTES){
        uint8_t bytes[ATLAS_SECTOR_BYTES];memcpy(bytes,p,n);bytes[0]^=1;
        injected++;return write(fd,bytes,n);
    }
    return write(fd,p,n);
}
#define write corrupt_write
#include "../Software/tools/atlas_boot_disk.c"
#undef write

int main(int argc,char **argv)
{
    if(argc!=3||strlen(argv[2])!=64)return 1;
    uint8_t digest[32];for(unsigned i=0;i<32;i++){unsigned n;if(sscanf(argv[2]+2*i,"%2x",&n)!=1)return 2;digest[i]=(uint8_t)n;}
    atlas_disk_image image=ATLAS_DISK_IMAGE_INIT;
    atlas_boot_disk_status status=atlas_boot_disk_open(&image,argv[1],digest);
    if(injected!=1||status!=ATLAS_BOOT_DISK_DIGEST||image.fd!=-1){fprintf(stderr,"FAIL sealed digest readback mutation: status %d fd %d\n",status,image.fd);return 3;}
    puts("PASS corrupted internal copy rejected by independent sealed readback");return 0;
}
