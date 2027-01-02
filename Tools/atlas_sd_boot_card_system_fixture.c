/* Actual generic Linux MMC/virtio virtual block devices; no target media.
 * Test CID pin comes from an independent fixed QEMU emulated-card fixture. */
#define _GNU_SOURCE
#include "atlas_sd_boot_card.h"
#include "atlas_sd_layout_live.h"
#include <errno.h>
#include <fcntl.h>
#include <linux/fs.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/sysmacros.h>
#include <unistd.h>
#ifndef BLKGETDISKSEQ
#define BLKGETDISKSEQ _IOR(0x12,128,uint64_t)
#endif
static const uint8_t CID[]={0xaa,0x58,0x59,0x51,0x45,0x4d,0x55,0x21,0x01,0xde,0xad,0xbe,0xef,0x00,0x62,0x18};
static void stop(int good){printf("ATLAS SD CARD VM %s\n",good?"PASS":"FAIL");fflush(stdout);reboot(RB_POWER_OFF);_exit(good?0:1);}
#define NEED(x) do{if(!(x)){printf("FAIL line %d errno=%d: %s\n",__LINE__,errno,#x);stop(0);}}while(0)
static void module(const char *name){
    char path[128];NEED(snprintf(path,sizeof path,"/modules/%s.ko",name)>0);int f=open(path,O_RDONLY|O_CLOEXEC);NEED(f>=0);
    NEED(!syscall(SYS_finit_module,f,"",0)||errno==EEXIST);NEED(!close(f));
}
static int disk(const char *path,struct atlas_sd_device *id,uint64_t *seq){
    int fd=-1;for(unsigned i=0;i<100&&fd<0;i++){fd=open(path,O_RDONLY|O_CLOEXEC|O_NOFOLLOW);if(fd<0)usleep(100000);}
    struct stat st;NEED(fd>=0&&!fstat(fd,&st)&&S_ISBLK(st.st_mode));
    *id=(struct atlas_sd_device){major(st.st_rdev),minor(st.st_rdev)};NEED(!ioctl(fd,BLKGETDISKSEQ,seq)&&*seq);
    return fd;
}
static void refused(int fd,struct atlas_sd_device d,uint64_t seq,const uint8_t *cid){
    struct atlas_sd_layout_result r;memset(&r,0xcc,sizeof r);
    NEED(!atlas_sd_boot_card_layout_match(fd,d,seq,cid,&r));const struct atlas_sd_layout_result zero={0};NEED(!memcmp(&r,&zero,sizeof r));
}
static int bad_layout(void){
    unsigned char b[1024];int fd=open("/proc/cmdline",O_RDONLY|O_CLOEXEC);NEED(fd>=0);
    ssize_t n=read(fd,b,sizeof b-1);NEED(n>0&&(size_t)n<sizeof b);b[n]=0;NEED(!close(fd));
    return strstr((char*)b,"atlas_fixture_bad_mbr=1")!=NULL;
}
int main(void){
    setvbuf(stdout,NULL,_IONBF,0);
    NEED(!mount("proc","/proc","proc",0,NULL));NEED(!mount("sysfs","/sys","sysfs",0,NULL));NEED(!mount("devtmpfs","/dev","devtmpfs",0,NULL));
    module("armmmci");module("virtio_mmio");module("virtio_blk");
    struct atlas_sd_device sd,part,virtual;uint64_t seq,pseq,vseq;
    int a=disk("/dev/mmcblk0",&sd,&seq),p=disk("/dev/mmcblk0p1",&part,&pseq),v=disk("/dev/vda",&virtual,&vseq);
    NEED(atlas_sd_cid_match(a,sd,seq,CID));
    puts("PASS actual Linux SDHC sysfs CID, type and device identity");
    for(unsigned i=0;i<16;i++){uint8_t wrong[16];memcpy(wrong,CID,16);wrong[i]^=1;NEED(!atlas_sd_cid_match(a,sd,seq,wrong));refused(a,sd,seq,wrong);}
    NEED(!atlas_sd_cid_match(a,sd,seq+1,CID));refused(a,sd,seq+1,CID);
    NEED(!atlas_sd_cid_match(a,part,seq,CID));NEED(!atlas_sd_cid_match(p,part,pseq,CID));refused(p,part,pseq,CID);
    int f=open("/empty",O_RDONLY|O_CLOEXEC);NEED(f>=0&&!atlas_sd_cid_match(f,sd,seq,CID));refused(f,sd,seq,CID);NEED(!close(f));
    struct atlas_sd_layout_result layout;
    NEED(atlas_sd_layout_capture(v,virtual,vseq,&layout));NEED(!atlas_sd_cid_match(v,virtual,vseq,CID));refused(v,virtual,vseq,CID);
    puts("PASS wrong CID bytes, disk sequence, partition/regular file and identical non-MMC layout refused");
    if(bad_layout()){
        NEED(atlas_sd_cid_match(a,sd,seq,CID));refused(a,sd,seq,CID);
        puts("PASS same actual MMC CID with altered MBR denied canonical layout");
    }else{
        NEED(atlas_sd_boot_card_layout_match(a,sd,seq,CID,&layout));
        struct stat i,e;NEED(!stat("/dev/mmcblk0p3",&i)&&!stat("/dev/mmcblk0p4",&e)&&S_ISBLK(i.st_mode)&&S_ISBLK(e.st_mode));
        NEED(layout.diskseq==seq&&layout.internal.major==major(i.st_rdev)&&layout.internal.minor==minor(i.st_rdev)&&layout.exchange.major==major(e.st_rdev)&&layout.exchange.minor==minor(e.st_rdev));
        puts("PASS actual MMC CID + canonical layout + measured partition identities");
    }
    NEED(!close(a)&&!close(p)&&!close(v));stop(1);return 0;
}
