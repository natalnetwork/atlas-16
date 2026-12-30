/* Production C read-only media pinned across a host generation commit.
 * Test-only regular synthetic image paths supplied by the Python fixture. */
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include "../Software/tools/atlas_disk_image.h"

static int emit(atlas_disk_image *image)
{
    uint8_t bytes[ATLAS_SECTOR_BYTES];
    if (image->writable || image->sectors < 2 || image->sectors > 32767) return 1;
    for (uint32_t lba=0; lba<image->sectors; ++lba) {
        if (atlas_image_read(image,lba,bytes)!=ATLAS_IMAGE_OK) return 2;
        if (fwrite(bytes,1,sizeof bytes,stdout)!=sizeof bytes) return 3;
    }
    if (atlas_image_read(image,(uint32_t)image->sectors,bytes)!=ATLAS_IMAGE_BOUNDS) return 4;
    if (atlas_image_write(image,0,bytes)!=ATLAS_IMAGE_READ_ONLY) return 5;
    return 0;
}
int main(int argc,char **argv)
{
    if(argc!=2)return 1;
    atlas_disk_image old=ATLAS_DISK_IMAGE_INIT, next=ATLAS_DISK_IMAGE_INIT;
    if(atlas_image_open(&old,argv[1],false)!=ATLAS_IMAGE_OK)return 2;
    if(fputs("READY\n",stdout)==EOF||fflush(stdout)!=0)return 3;
    char path[4096];
    if(!fgets(path,sizeof path,stdin))return 4;
    size_t n=strlen(path);
    if(!n||path[n-1]!='\n')return 5;
    path[n-1]='\0';
    if(atlas_image_open(&next,path,false)!=ATLAS_IMAGE_OK)return 6;
    if(emit(&old)||emit(&next)||emit(&old))return 7;
    atlas_image_close(&next);atlas_image_close(&old);
    return fflush(stdout)==0?0:8;
}
