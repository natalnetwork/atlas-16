/* PID1 of an isolated generic ARM VM. Only disposable regular-file-backed
 * virtual disks are attached by the test runner. No target or host media. */
#define _GNU_SOURCE
#include "atlas_sd_internal_journal.h"
#include "atlas_sd_boot_receipt.h"
#include "atlas_vfat_intent.h"
#include <errno.h>
#include <fcntl.h>
#include <linux/fs.h>
#include <openssl/evp.h>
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
#ifndef ATLAS_CARD_FIXTURE
#define ATLAS_CARD_FIXTURE 0
#endif
#if ATLAS_CARD_FIXTURE
#define PRIMARY "/dev/mmcblk0"
#define PRIMARY_P3 "/dev/mmcblk0p3"
#define OTHER "/dev/vda"
#define OTHER_P3 "/dev/vda3"
static const uint8_t CID[]={0xaa,0x58,0x59,0x51,0x45,0x4d,0x55,0x21,0x01,0xde,0xad,0xbe,0xef,0x00,0x62,0x18};
#define OPEN_SCOPE(fd,dev,seq,id,out) atlas_sd_internal_journal_open_card(fd,dev,seq,CID,id,out)
#else
#define PRIMARY "/dev/vda"
#define PRIMARY_P3 "/dev/vda3"
#define OTHER "/dev/vdb"
#define OTHER_P3 "/dev/vdb3"
#define OPEN_SCOPE(fd,dev,seq,id,out) atlas_sd_internal_journal_open(fd,dev,seq,id,out)
#endif
#define ROOT "/run/atlas16/internal"
#define JROOT ROOT "/atlas16/journal/vfat-intent"
#define FLAGS (MS_NODEV|MS_NOSUID|MS_NOEXEC)
static void stop(int good){printf("ATLAS SD INTERNAL VM %s\n",good?"PASS":"FAIL");fflush(stdout);sync();reboot(RB_POWER_OFF);_exit(good?0:1);}
#define NEED(x) do{if(!(x)){printf("FAIL line %d errno=%d: %s\n",__LINE__,errno,#x);stop(0);}}while(0)
static void module(const char *n){
    char path[128];NEED(snprintf(path,sizeof path,"/modules/%s.ko",n)>0);
    int fd=open(path,O_RDONLY|O_CLOEXEC);NEED(fd>=0);
    int rc=(int)syscall(SYS_finit_module,fd,"",0);if(rc&&errno!=EEXIST){printf("module %s errno %d\n",n,errno);stop(0);}NEED(!close(fd));
}
static uint64_t mountid(void){
    int fd=open(ROOT,O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);NEED(fd>=0);struct stat st;NEED(!fstat(fd,&st)&&st.st_ino==2);
    char p[64],line[128];NEED(snprintf(p,sizeof p,"/proc/self/fdinfo/%d",fd)>0);
    FILE *f=fopen(p,"r");NEED(f);unsigned long long id=0;unsigned found=0;
    while(fgets(line,sizeof line,f))if(sscanf(line,"mnt_id: %llu",&id)==1)found++;
    NEED(!fclose(f)&&!close(fd)&&found==1&&id);return (uint64_t)id;
}
static void disk(const char *path,int *fd,struct atlas_sd_device *id,uint64_t *seq){
    *fd=-1;for(unsigned i=0;i<100&&*fd<0;i++){*fd=open(path,O_RDONLY|O_CLOEXEC|O_NOFOLLOW);if(*fd<0)usleep(100000);}
    struct stat st;NEED(*fd>=0&&!fstat(*fd,&st)&&S_ISBLK(st.st_mode));
    *id=(struct atlas_sd_device){major(st.st_rdev),minor(st.st_rdev)};NEED(!ioctl(*fd,BLKGETDISKSEQ,seq)&&*seq);
}
static void status(atlas_sd_internal_journal *s,int code,unsigned profile){
    struct atlas_vfat_retained_status r;memset(&r,0xff,sizeof r);
    NEED(atlas_sd_internal_journal_status(s,&r)==code&&r.version==1&&r.code==(unsigned)code&&r.profile==profile&&r.flags==(3u|(code==AVI_INTENT_OK?4u:0u)));
}
int main(void){
    setvbuf(stdout,NULL,_IONBF,0);
    NEED(!mount("proc","/proc","proc",0,NULL));NEED(!mount("sysfs","/sys","sysfs",0,NULL));
    NEED(!mount("devtmpfs","/dev","devtmpfs",0,NULL));NEED(!mount(NULL,"/",NULL,MS_REC|MS_PRIVATE,NULL));
    module("virtio_mmio");module("virtio_blk");
#if ATLAS_CARD_FIXTURE
    module("armmmci");
#endif
    module("crc16");module("crc32c_generic");module("mbcache");module("jbd2");module("ext4");
    for(unsigned i=0;i<30&&(access(PRIMARY_P3,F_OK)||access(OTHER_P3,F_OK));i++)usleep(100000);
    int a,b;struct atlas_sd_device da,db;uint64_t sa,sb;disk(PRIMARY,&a,&da,&sa);disk(OTHER,&b,&db,&sb);
    NEED(sa!=sb&&(da.major!=db.major||da.minor!=db.minor));
    NEED(!mkdir("/run/atlas16",0700)&&!mkdir(ROOT,0700));
    /* Same MBR and ext4 content on an alternate disk must not suffice. */
    NEED(!mount(OTHER_P3,ROOT,"ext4",FLAGS,NULL));
    atlas_sd_internal_journal *scope=(void*)1;uint64_t id=mountid();
    NEED(OPEN_SCOPE(a,da,sa,id,&scope)==AVI_INTENT_LOST&&!scope);
#if ATLAS_CARD_FIXTURE
    NEED(OPEN_SCOPE(b,db,sb,id,&scope)!=AVI_INTENT_OK&&!scope);
#endif
    NEED(!umount(ROOT));
    NEED(!mount(PRIMARY_P3,ROOT,"ext4",FLAGS,NULL));id=mountid();
    NEED(OPEN_SCOPE(b,da,sa,id,&scope)!=AVI_INTENT_OK&&!scope);
    NEED(OPEN_SCOPE(a,da,sa+1,id,&scope)!=AVI_INTENT_OK&&!scope);
    NEED(OPEN_SCOPE(a,da,sa,id+1,&scope)!=AVI_INTENT_OK&&!scope);
#if ATLAS_CARD_FIXTURE
    uint8_t wrongcid[16];memcpy(wrongcid,CID,16);wrongcid[0]^=1;
    NEED(atlas_sd_internal_journal_open_card(a,da,sa,wrongcid,id,&scope)!=AVI_INTENT_OK&&!scope);
#endif
    NEED(OPEN_SCOPE(a,da,sa,id,&scope)==AVI_INTENT_OK&&scope);
#if ATLAS_CARD_FIXTURE
    atlas_sd_internal_journal_close(scope);scope=NULL;
    uint8_t receipt[ASBR_WIRE_BYTES],nonce[16]={1},kernel[32]={2},dtb[32]={3};
    struct asbr_observation ob={0,1,512,1,16*UINT64_C(1024)*1024*1024/512,{0xaa585951,0x454d5521,0x01deadbe,0xef006218}};
    struct asbr_state bs={0};for(unsigned i=0;i<4;i++)NEED(asbr_observe(&bs,i,&ob));
    NEED(asbr_make(&bs,receipt,sizeof receipt,nonce,kernel,dtb,ASBR_REQUIRED));
    nonce[0]^=1;NEED(atlas_sd_internal_journal_open_receipt(a,da,sa,receipt,sizeof receipt,nonce,kernel,dtb,id,&scope)!=AVI_INTENT_OK&&!scope);nonce[0]^=1;
    receipt[54]^=1;NEED(atlas_sd_internal_journal_open_receipt(a,da,sa,receipt,sizeof receipt,nonce,kernel,dtb,id,&scope)!=AVI_INTENT_OK&&!scope);receipt[54]^=1;
    NEED(atlas_sd_internal_journal_open_receipt(a,da,sa,receipt,sizeof receipt,nonce,kernel,dtb,id,&scope)==AVI_INTENT_OK&&scope);
    puts("PASS actual SD scope bound to synthetic receipt; wrong challenge and capacity refused");
#endif
    NEED(!close(a));status(scope,AVI_INTENT_NOT_FOUND,0);
#if ATLAS_CARD_FIXTURE
    puts("PASS actual SD CID enforced with intended p3 and wrong CID/non-MMC mount refused");
#endif
    puts("PASS actual intended partition mount only; identical alternate and stale identity refused, duplicate owned");
    atlas_mount_witness *w=NULL;NEED(atlas_mount_witness_open(JROOT,&w)==AMW_OK);int j=atlas_mount_witness_dup_fd(w);NEED(j>=0);
    struct atlas_vfat_new_intent n={0};for(unsigned i=0;i<16;i++)n.transaction[i]=(uint8_t)(i+1);for(unsigned i=0;i<32;i++)n.volume_receipt[i]=(uint8_t)(i+1);
    memcpy(n.name,"PC.TXT",7);n.new_content.size=3;unsigned dn=0;NEED(EVP_Digest("new",3,n.new_content.digest,&dn,EVP_sha256(),NULL)==1&&dn==32);
    NEED(atlas_vfat_new_intent_create_guarded(j,atlas_mount_witness_guard,w,&n)==AVI_INTENT_OK);
    NEED(!close(j));atlas_mount_witness_close(w);status(scope,AVI_INTENT_OK,AVI_PROFILE_CREATE);
    puts("PASS actual ext4 retained record through composite read-only status");
    /* Isolated test mutation only: byte 0 is outside partition entries.
     * Restore before shutdown and verify exact original independently. */
    int writefd=open(PRIMARY,O_RDWR|O_CLOEXEC|O_NOFOLLOW);unsigned char saved=0,modified;
    NEED(writefd>=0&&pread(writefd,&saved,1,0)==1);modified=saved^1;
    NEED(pwrite(writefd,&modified,1,0)==1&&!fsync(writefd));status(scope,AVI_INTENT_LOST,0);
    NEED(pwrite(writefd,&saved,1,0)==1&&!fsync(writefd)&&!close(writefd));
    status(scope,AVI_INTENT_LOST,0);NEED(atlas_sd_internal_journal_check(scope)==AVI_INTENT_LOST);
    atlas_sd_internal_journal_close(scope);
    puts("PASS actual MBR byte loss and sticky fence after restoration");
    disk(PRIMARY,&a,&da,&sa);NEED(OPEN_SCOPE(a,da,sa,id,&scope)==AVI_INTENT_OK&&scope);
    status(scope,AVI_INTENT_OK,AVI_PROFILE_CREATE);NEED(!chmod(JROOT,0755));NEED(atlas_sd_internal_journal_check(scope)==AVI_INTENT_LOST);status(scope,AVI_INTENT_LOST,0);
    NEED(!chmod(JROOT,0700));status(scope,AVI_INTENT_LOST,0);
    atlas_sd_internal_journal_close(scope);NEED(!close(a)&&!close(b));NEED(!umount(ROOT));
    puts("PASS actual fresh provisioner bind and sticky internal mount permission loss");
    stop(1);return 0;
}
