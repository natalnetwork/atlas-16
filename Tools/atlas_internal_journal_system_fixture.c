/* Guest PID1: actual disposable ext4 mount and read-only journal scope.
 * All mount/umount calls execute only inside isolated QEMU Linux. */
#define _GNU_SOURCE
#include "atlas_internal_journal_scope.h"
#include "atlas_vfat_intent.h"
#include <errno.h>
#include <fcntl.h>
#include <openssl/evp.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/sysmacros.h>
#include <unistd.h>
#define ROOT "/run/atlas16/internal"
#define JROOT ROOT "/atlas16/journal/vfat-intent"
#define NEST ROOT "/atlas16/files"
#define FLAGS (MS_NODEV|MS_NOSUID|MS_NOEXEC)
static void stop(int good){printf("ATLAS INTERNAL VM %s\n",good?"PASS":"FAIL");fflush(stdout);sync();reboot(RB_POWER_OFF);_exit(good?0:1);}
#define NEED(x) do{if(!(x)){printf("FAIL line %d errno=%d: %s\n",__LINE__,errno,#x);stop(0);}}while(0)
static void module(const char *n){
    char path[128];NEED(snprintf(path,sizeof path,"/modules/%s.ko",n)>0);
    int fd=open(path,O_RDONLY|O_CLOEXEC);NEED(fd>=0);
    int rc=(int)syscall(SYS_finit_module,fd,"",0);if(rc&&errno!=EEXIST){printf("module %s errno %d\n",n,errno);stop(0);}NEED(!close(fd));
}
static uint64_t mountid(int fd){
    char p[64],line[128];NEED(snprintf(p,sizeof p,"/proc/self/fdinfo/%d",fd)>0);
    FILE *f=fopen(p,"r");NEED(f);unsigned long long id=0;unsigned found=0;
    while(fgets(line,sizeof line,f))if(sscanf(line,"mnt_id: %llu",&id)==1)found++;
    NEED(!fclose(f)&&found==1&&id);return (uint64_t)id;
}
static atlas_internal_journal_scope *fresh(uint64_t id,uint32_t maj,uint32_t min){
    atlas_internal_journal_scope *s=NULL;NEED(atlas_internal_journal_scope_open(id,maj,min,&s)==AVI_INTENT_OK&&s);return s;
}
static void status(atlas_internal_journal_scope *s,int code,unsigned profile){
    struct atlas_vfat_retained_status r;memset(&r,0xff,sizeof r);
    NEED(atlas_internal_journal_scope_status(s,&r)==code&&r.version==1&&r.code==(unsigned)code&&r.profile==profile&&r.flags==(3u|(code==AVI_INTENT_OK?4u:0u)));
}
int main(void){
    setvbuf(stdout,NULL,_IONBF,0);
    NEED(!mount("proc","/proc","proc",0,NULL));NEED(!mount("sysfs","/sys","sysfs",0,NULL));
    NEED(!mount("devtmpfs","/dev","devtmpfs",0,NULL));NEED(!mount(NULL,"/",NULL,MS_REC|MS_PRIVATE,NULL));
    module("virtio_mmio");module("virtio_blk");module("crc16");module("crc32c_generic");module("mbcache");module("jbd2");module("ext4");
    for(unsigned i=0;i<30&&access("/dev/vda",F_OK);i++)usleep(100000);
    struct stat dev,root;NEED(!stat("/dev/vda",&dev)&&S_ISBLK(dev.st_mode));
    NEED(!mkdir("/run/atlas16",0700)&&!mkdir(ROOT,0700)&&!mkdir("/alias",0700));
    NEED(!mount("/dev/vda",ROOT,"ext4",FLAGS,NULL));NEED(!chmod(ROOT,0700));
    int fd=open(ROOT,O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);NEED(fd>=0&&!fstat(fd,&root)&&root.st_dev==dev.st_rdev&&root.st_ino==2);
    uint64_t id=mountid(fd);uint32_t maj=major(dev.st_rdev),min=minor(dev.st_rdev);NEED(!close(fd));
    NEED(!mkdir(ROOT "/atlas16",0700)&&!mkdir(ROOT "/atlas16/journal",0700)&&!mkdir(JROOT,0700)&&!mkdir(NEST,0700));
    atlas_internal_journal_scope *bad=(void*)1;
    NEED(atlas_internal_journal_scope_open(id+1,maj,min,&bad)!=AVI_INTENT_OK&&!bad);
    NEED(atlas_internal_journal_scope_open(id,maj,min+1,&bad)!=AVI_INTENT_OK&&!bad);
    NEED(!chown(JROOT,0,123));NEED(atlas_internal_journal_scope_open(id,maj,min,&bad)!=AVI_INTENT_OK&&!bad);NEED(!chown(JROOT,0,0));
    NEED(!chown(ROOT,0,123));NEED(atlas_internal_journal_scope_open(id,maj,min,&bad)!=AVI_INTENT_OK&&!bad);NEED(!chown(ROOT,0,0));
    puts("PASS actual device pin and private root/journal ownership refusal");
    atlas_internal_journal_scope *s=fresh(id,maj,min);status(s,AVI_INTENT_NOT_FOUND,0);
    atlas_mount_witness *w=NULL;NEED(atlas_mount_witness_open(JROOT,&w)==AMW_OK);int j=atlas_mount_witness_dup_fd(w);NEED(j>=0);
    struct atlas_vfat_new_intent n={0};for(unsigned i=0;i<16;i++)n.transaction[i]=(uint8_t)(i+1);for(unsigned i=0;i<32;i++)n.volume_receipt[i]=(uint8_t)(i+1);
    memcpy(n.name,"PC.TXT",7);n.new_content.size=3;unsigned dn=0;NEED(EVP_Digest("new",3,n.new_content.digest,&dn,EVP_sha256(),NULL)==1&&dn==32);
    NEED(atlas_vfat_new_intent_create_guarded(j,atlas_mount_witness_guard,w,&n)==AVI_INTENT_OK);
    NEED(!close(j));atlas_mount_witness_close(w);status(s,AVI_INTENT_OK,AVI_PROFILE_CREATE);
    puts("PASS actual ext4 scope and durable retained record");
    NEED(!mount(ROOT,"/alias",NULL,MS_BIND,NULL));status(s,AVI_INTENT_LOST,0);NEED(!umount("/alias"));status(s,AVI_INTENT_LOST,0);atlas_internal_journal_scope_close(s);
    puts("PASS actual alias and sticky loss");
    s=fresh(id,maj,min);NEED(!mount("tmpfs",NEST,"tmpfs",FLAGS,NULL));status(s,AVI_INTENT_LOST,0);
    NEED(!umount(NEST));status(s,AVI_INTENT_LOST,0);atlas_internal_journal_scope_close(s);
    puts("PASS actual nested mount and sticky loss");
    s=fresh(id,maj,min);NEED(!chmod(JROOT,0755));status(s,AVI_INTENT_LOST,0);
    NEED(!chmod(JROOT,0700));status(s,AVI_INTENT_LOST,0);atlas_internal_journal_scope_close(s);
    puts("PASS actual private journal permission loss");
    s=fresh(id,maj,min);sync();NEED(!mount(NULL,ROOT,NULL,MS_REMOUNT|MS_RDONLY|FLAGS,NULL));status(s,AVI_INTENT_LOST,0);
    puts("PASS actual read-only remount refusal");
    atlas_internal_journal_scope_close(s);NEED(!umount(ROOT));stop(1);
    return 0;
}
