/* PID1 of disposable ARM VM only; no host devices. */
#define _GNU_SOURCE
#include "atlas_sd_layout_live.h"
#include <errno.h>
#include <fcntl.h>
#include <linux/fs.h>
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
static void stop(int good){printf("ATLAS SD LAYOUT VM %s\n",good?"PASS":"FAIL");fflush(stdout);reboot(RB_POWER_OFF);_exit(good?0:1);}
#define NEED(x) do{if(!(x)){printf("FAIL line %d errno=%d: %s\n",__LINE__,errno,#x);stop(0);}}while(0)
static void module(const char *n){
    char path[128];NEED(snprintf(path,sizeof path,"/modules/%s.ko",n)>0);
    int fd=open(path,O_RDONLY|O_CLOEXEC);NEED(fd>=0);
    int rc=(int)syscall(SYS_finit_module,fd,"",0);NEED(!rc||errno==EEXIST);NEED(!close(fd));
}
static void reject(int fd,struct atlas_sd_device disk,uint64_t seq){
    struct atlas_sd_layout_result r;memset(&r,0xff,sizeof r);
    NEED(!atlas_sd_layout_capture(fd,disk,seq,&r));
    NEED(!r.diskseq&&!r.internal.major&&!r.internal.minor&&!r.exchange.major&&!r.exchange.minor);
}
int main(void){
    setvbuf(stdout,NULL,_IONBF,0);
    NEED(!mount("proc","/proc","proc",0,NULL));NEED(!mount("sysfs","/sys","sysfs",0,NULL));
    NEED(!mount("devtmpfs","/dev","devtmpfs",0,NULL));module("virtio_mmio");module("virtio_blk");
    for(unsigned i=0;i<50&&(access("/dev/vda4",F_OK)||access("/dev/vdb4",F_OK)||access("/dev/vdc4",F_OK));i++)usleep(100000);
    const char *names[]={"/dev/vda","/dev/vdb","/dev/vdc"};
    int fd=-1,other=-1,damaged=-1;unsigned chosen=0;
    for(unsigned i=0;i<3;i++){
        int d=open(names[i],O_RDONLY|O_CLOEXEC|O_NOFOLLOW);unsigned char raw[512];
        NEED(d>=0&&pread(d,raw,sizeof raw,0)==sizeof raw);
        if(raw[0]==1){NEED(damaged<0);damaged=d;}
        else if(fd<0){NEED(!raw[0]);fd=d;chosen=i;}
        else{NEED(other<0&&!raw[0]);other=d;}
    }
    struct stat s,p3,p4,t,damaged_stat;uint64_t seq=0,oseq=0,dseq=0;
    NEED(fd>=0&&other>=0&&damaged>=0&&!fstat(fd,&s)&&S_ISBLK(s.st_mode)&&!fstat(other,&t)&&S_ISBLK(t.st_mode)&&!fstat(damaged,&damaged_stat)&&S_ISBLK(damaged_stat.st_mode));
    NEED(!ioctl(fd,BLKGETDISKSEQ,&seq)&&seq&&!ioctl(other,BLKGETDISKSEQ,&oseq)&&oseq&&seq!=oseq);
    NEED(!ioctl(damaged,BLKGETDISKSEQ,&dseq)&&dseq!=seq&&dseq!=oseq);
    char path[32];NEED(snprintf(path,sizeof path,"%s3",names[chosen])>0);
    NEED(!stat(path,&p3)&&S_ISBLK(p3.st_mode));
    NEED(snprintf(path,sizeof path,"%s4",names[chosen])>0);
    NEED(!stat(path,&p4)&&S_ISBLK(p4.st_mode));
    struct atlas_sd_device disk={major(s.st_rdev),minor(s.st_rdev)};
    struct atlas_sd_device second={major(t.st_rdev),minor(t.st_rdev)};
    struct atlas_sd_device bad_disk={major(damaged_stat.st_rdev),minor(damaged_stat.st_rdev)};
    struct atlas_sd_layout_result r;
    NEED(atlas_sd_layout_capture(fd,disk,seq,&r));
    NEED(r.diskseq==seq&&r.internal.major==major(p3.st_rdev)&&r.internal.minor==minor(p3.st_rdev)&&r.exchange.major==major(p4.st_rdev)&&r.exchange.minor==minor(p4.st_rdev));
    puts("PASS actual raw MBR, whole-disk descriptor and kernel partition IDs");
    reject(other,disk,seq);reject(fd,second,oseq);reject(fd,disk,oseq);reject(fd,disk,0);
    reject(damaged,bad_disk,dseq);
    NEED(snprintf(path,sizeof path,"%s3",names[chosen])>0);
    int partition=open(path,O_RDONLY|O_CLOEXEC);NEED(partition>=0);reject(partition,disk,seq);
    int regular=open("/empty",O_RDONLY|O_CLOEXEC);NEED(regular>=0);reject(regular,disk,seq);reject(-1,disk,seq);
    NEED(!atlas_sd_layout_capture(fd,disk,seq,NULL));
    puts("PASS actual duplicate-layout disk, wrong diskseq, partition and regular descriptor and changed MBR refused");
    NEED(!close(regular)&&!close(partition)&&!close(other)&&!close(damaged)&&!close(fd));stop(1);
    return 0;
}
