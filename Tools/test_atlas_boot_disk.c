#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include "../Software/tools/atlas_boot_disk.h"

static unsigned checks;
#define CHECK(x) do { ++checks; if (!(x)) { fprintf(stderr,"FAIL %u: %s\n",__LINE__,#x); exit(1); } } while(0)
static void parse(const char *s,uint8_t out[32])
{
 CHECK(strlen(s)==64);
 for(unsigned i=0;i<32;i++){unsigned n;CHECK(sscanf(s+2*i,"%2x",&n)==1);out[i]=(uint8_t)n;}
}
int main(int argc,char **argv)
{
 CHECK(argc==6);uint8_t digest[32],bad[32],sector[512];parse(argv[2],digest);memcpy(bad,digest,32);bad[5]^=1;
 atlas_disk_image image=ATLAS_DISK_IMAGE_INIT;
 uint8_t zero[32]={0};CHECK(atlas_boot_disk_open(&image,argv[1],zero)==ATLAS_BOOT_DISK_ARGUMENT&&image.fd==-1);
 CHECK(atlas_boot_disk_open(&image,argv[4],digest)==ATLAS_BOOT_DISK_SIZE&&image.fd==-1);
 CHECK(atlas_boot_disk_open(&image,argv[5],digest)==ATLAS_BOOT_DISK_SOURCE&&image.fd==-1);
 CHECK(atlas_boot_disk_open(&image,argv[1],bad)==ATLAS_BOOT_DISK_DIGEST && image.fd==-1);
 CHECK(atlas_boot_disk_open(&image,argv[3],digest)!=ATLAS_BOOT_DISK_OK && image.fd==-1);
 CHECK(atlas_boot_disk_open(&image,argv[1],digest)==ATLAS_BOOT_DISK_OK && image.fd>=0 && !image.writable && image.sectors==3);
 int seals=fcntl(image.fd,F_GET_SEALS);CHECK(seals>=0&&(seals&(F_SEAL_WRITE|F_SEAL_GROW|F_SEAL_SHRINK|F_SEAL_SEAL))==(F_SEAL_WRITE|F_SEAL_GROW|F_SEAL_SHRINK|F_SEAL_SEAL));
 CHECK((fcntl(image.fd,F_GETFL)&O_ACCMODE)==O_RDONLY);
 for(unsigned lba=0;lba<3;lba++){
  CHECK(atlas_image_read(&image,lba,sector)==ATLAS_IMAGE_OK);
  for(unsigned i=0;i<512;i++)CHECK(sector[i]==(uint8_t)((i+lba*512)*37u+17u));
 }
 /* Mutating our external scratch file after snapshot cannot change boot data. */
 int fd=open(argv[1],O_WRONLY|O_CLOEXEC);CHECK(fd>=0);memset(sector,0xaa,512);CHECK(pwrite(fd,sector,sizeof sector,0)==sizeof sector);CHECK(close(fd)==0);
 CHECK(atlas_image_read(&image,0,sector)==ATLAS_IMAGE_OK);for(unsigned i=0;i<512;i++)CHECK(sector[i]==(uint8_t)(i*37u+17u));
 errno=0;CHECK(pwrite(image.fd,sector,sizeof sector,0)==-1 && errno==EBADF);
 char proc[64];CHECK(snprintf(proc,sizeof proc,"/proc/self/fd/%d",image.fd)>0);fd=open(proc,O_RDWR|O_CLOEXEC);CHECK(fd>=0);
 errno=0;CHECK(pwrite(fd,sector,sizeof sector,0)==-1 && errno==EPERM);
 errno=0;CHECK(ftruncate(fd,0)==-1 && errno==EPERM);CHECK(close(fd)==0);
 CHECK(atlas_image_write(&image,0,sector)==ATLAS_IMAGE_READ_ONLY);
 CHECK(atlas_image_read(&image,3,sector)==ATLAS_IMAGE_BOUNDS);
 CHECK(atlas_boot_disk_open(&image,argv[1],digest)==ATLAS_BOOT_DISK_ARGUMENT);
 atlas_image_close(&image);CHECK(image.fd==-1);
 CHECK(atlas_boot_disk_open(&image,argv[1],digest)==ATLAS_BOOT_DISK_DIGEST && image.fd==-1);
 puts("PASS sealed exact boot-disk snapshot, noncooperating source mutation isolated, write/truncate denied");printf("checks=%u\n",checks);return 0;
}
