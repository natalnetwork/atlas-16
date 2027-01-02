#define _GNU_SOURCE
#include "atlas_sd_boot_card.h"
#include "atlas_sd_layout_live.h"
#include <errno.h>
#include <fcntl.h>
#include <linux/fs.h>
#include <linux/magic.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/statfs.h>
#include <sys/sysmacros.h>
#include <unistd.h>
#ifndef BLKGETDISKSEQ
#define BLKGETDISKSEQ _IOR(0x12,128,uint64_t)
#endif
static int valid_cid(const uint8_t cid[16]){
    unsigned nonzero=0,nonones=0;
    if(!cid)return 0;
    for(unsigned i=0;i<16;i++){nonzero|=cid[i];nonones|=(unsigned)cid[i]^255u;}
    return nonzero!=0&&nonones!=0;
}
static int hex(unsigned c){return c>='0'&&c<='9'?(int)(c-'0'):
                             c>='a'&&c<='f'?(int)(c-'a'+10):-1;}
int atlas_sd_cid_parse(const unsigned char *s,size_t n,uint8_t out[16]){
    if(!out)return 0;
    uint8_t cid[16]={0};int ok=s&&n==33&&s[32]=='\n';
    if(ok)for(unsigned i=0;i<16;i++){
        int hi=hex(s[i*2]),lo=hex(s[i*2+1]);
        if(hi<0||lo<0){ok=0;break;}
        cid[i]=(uint8_t)((hi<<4)|lo);
    }
    if(!ok||!valid_cid(cid)){memset(out,0,16);return 0;}
    memcpy(out,cid,16);return 1;
}
static int sysfs_fd(int fd,int directory,struct stat *st){
    struct statfs fs;
    return fd>=0&&!fstat(fd,st)&&(directory?S_ISDIR(st->st_mode):S_ISREG(st->st_mode))&&
           !fstatfs(fd,&fs)&&(unsigned long)fs.f_type==SYSFS_MAGIC;
}
static ssize_t attribute(int dir,const char *name,unsigned char *buf,size_t cap){
    int fd=openat(dir,name,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
    struct stat st;size_t count=0;unsigned interrupts=0;ssize_t result=-1;
    if(sysfs_fd(fd,0,&st)){
        while(count<cap){
            ssize_t n=read(fd,buf+count,cap-count);
            if(n<0&&errno==EINTR&&++interrupts<8)continue;
            if(n<0)break;
            if(n==0){result=(ssize_t)count;break;}
            count+=(size_t)n;interrupts=0;
        }
    }
    if(fd>=0&&close(fd))result=-1;
    return result;
}
static int disk_ok(int fd,struct atlas_sd_device disk,uint64_t seq){
    struct stat st;uint64_t actual=0;int logical=0,flags=fcntl(fd,F_GETFL);
    return flags>=0&&(flags&O_ACCMODE)==O_RDONLY&&!fstat(fd,&st)&&S_ISBLK(st.st_mode)&&
        major(st.st_rdev)==disk.major&&minor(st.st_rdev)==disk.minor&&
        !ioctl(fd,BLKGETDISKSEQ,&actual)&&actual==seq&&
        !ioctl(fd,BLKSSZGET,&logical)&&logical==512;
}
struct observation {dev_t sysdev;ino_t cardino;uint8_t cid[16];};
static int observe(int fd,struct atlas_sd_device disk,uint64_t seq,struct observation *out){
    char path[64],expected[32];unsigned char buf[64];
    int block=-1,card=-1,bus=-1,subsystem=-1,ok=0;
    struct stat st,cardst,busst,sub;
    int n=snprintf(path,sizeof path,"/sys/dev/block/%u:%u",disk.major,disk.minor);
    int len=snprintf(expected,sizeof expected,"%u:%u\n",disk.major,disk.minor);
    if(n<0||(size_t)n>=sizeof path||len<0||(size_t)len>=sizeof expected||!disk_ok(fd,disk,seq))goto done;
    /* Kernel-maintained symlinks are expected here. Their targets must
     * be actual sysfs nodes with the expected exact subsystem and dev. */
    block=open(path,O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    if(!sysfs_fd(block,1,&st)||attribute(block,"dev",buf,sizeof buf)!=len||memcmp(buf,expected,(size_t)len))goto done;
    errno=0;if(!fstatat(block,"partition",&st,AT_SYMLINK_NOFOLLOW)||errno!=ENOENT)goto done;
    card=openat(block,"device",O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    bus=open("/sys/bus/mmc",O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);
    if(!sysfs_fd(card,1,&cardst)||!sysfs_fd(bus,1,&busst))goto done;
    subsystem=openat(card,"subsystem",O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    if(!sysfs_fd(subsystem,1,&sub)||sub.st_dev!=busst.st_dev||sub.st_ino!=busst.st_ino)goto done;
    if(attribute(card,"type",buf,sizeof buf)!=3||memcmp(buf,"SD\n",3))goto done;
    if(attribute(card,"cid",buf,sizeof buf)!=33||!atlas_sd_cid_parse(buf,33,out->cid))goto done;
    if(!disk_ok(fd,disk,seq))goto done;
    out->sysdev=cardst.st_dev;out->cardino=cardst.st_ino;ok=1;
done:
    if(subsystem>=0&&close(subsystem))ok=0;
    if(bus>=0&&close(bus))ok=0;
    if(card>=0&&close(card))ok=0;
    if(block>=0&&close(block))ok=0;
    return ok;
}
int atlas_sd_cid_match(int fd,struct atlas_sd_device disk,uint64_t seq,const uint8_t expected[16]){
    if(fd<0||!disk.major||!seq||!valid_cid(expected))return 0;
    uint8_t pin[16];memcpy(pin,expected,16);
    int held=fcntl(fd,F_DUPFD_CLOEXEC,3);if(held<0)return 0;
    struct observation a={0},b={0};
    int ok=observe(held,disk,seq,&a)&&observe(held,disk,seq,&b)&&
           a.sysdev==b.sysdev&&a.cardino==b.cardino&&!memcmp(a.cid,b.cid,16)&&!memcmp(a.cid,pin,16);
    if(close(held))ok=0;
    return ok;
}
int atlas_sd_boot_card_layout_match(int fd,struct atlas_sd_device disk,uint64_t seq,const uint8_t cid[16],struct atlas_sd_layout_result *result){
    if(!result)return 0;
    memset(result,0,sizeof *result);
    if(fd<0||!valid_cid(cid))return 0;
    uint8_t pin[16];memcpy(pin,cid,16);
    int held=fcntl(fd,F_DUPFD_CLOEXEC,3);if(held<0)return 0;
    struct atlas_sd_layout_result out={0};
    int ok=atlas_sd_cid_match(held,disk,seq,pin)&&atlas_sd_layout_capture(held,disk,seq,&out)&&
           atlas_sd_cid_match(held,disk,seq,pin);
    if(close(held))ok=0;
    if(ok)*result=out;
    return ok;
}
