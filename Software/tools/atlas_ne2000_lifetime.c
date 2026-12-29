// MIT — Linux file-backed non-reuse candidate, no physical board authority.
// Trusted directory, filesystem, exclusive owner and non-rollback storage
// are prerequisites. A corrupted/missing ledger is never reset implicitly.
#define _GNU_SOURCE
#include "atlas_ne2000_lifetime.h"
#include <errno.h>
#include <fcntl.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <unistd.h>
#define LOCK "lifetime.lock"
#define STATE "lifetime.state"
#define NEXT "lifetime.next"
#define RECORD_BYTES 24
static bool directory_ok(int d){
    struct stat s;
    return fstat(d,&s)==0&&S_ISDIR(s.st_mode)&&s.st_uid==geteuid()&&(s.st_mode&07777)==0700;
}
static bool private_regular(const struct stat *s){
    return S_ISREG(s->st_mode)&&s->st_uid==geteuid()&&s->st_nlink==1&&(s->st_mode&07777)==0600;
}
static bool same_inode(const struct stat *a,const struct stat *b){return a->st_dev==b->st_dev&&a->st_ino==b->st_ino;}
static bool path_same(int d,const char *name,int fd){
    struct stat a,b;
    return fstat(fd,&a)==0&&fstatat(d,name,&b,AT_SYMLINK_NOFOLLOW)==0&&private_regular(&a)&&private_regular(&b)&&same_inode(&a,&b);
}
static bool absent(int d,const char *name){
    struct stat s;return fstatat(d,name,&s,AT_SYMLINK_NOFOLLOW)<0&&errno==ENOENT;
}
// O_PATH pins metadata without opening an unknown FIFO/device/symlink.
// Reopen only the verified regular-file inode, using Linux procfs.
static int checked_open(int d,const char *name,int access,off_t size){
    int anchor=openat(d,name,O_PATH|O_NOFOLLOW|O_CLOEXEC);
    if(anchor<0)return -1;
    struct stat a,b;
    if(fstat(anchor,&a)<0){int e=errno;close(anchor);errno=e;return -1;}
    if(!private_regular(&a)||a.st_size!=size){close(anchor);errno=EINVAL;return -1;}
    char path[64];int n=snprintf(path,sizeof path,"/proc/self/fd/%d",anchor);
    if(n<0||(size_t)n>=sizeof path){close(anchor);errno=EINVAL;return -1;}
    int fd=open(path,access|O_CLOEXEC|O_NONBLOCK);
    if(fd<0){int e=errno;close(anchor);errno=e;return -1;}
    bool ok=fstat(fd,&b)==0&&private_regular(&b)&&b.st_size==size&&same_inode(&a,&b);
    close(anchor);
    if(!ok||!path_same(d,name,fd)){close(fd);errno=EINVAL;return -1;}
    return fd;
}
static atlas_ne_lifetime_result failed_open(void){
    return errno==EINVAL||errno==ELOOP||errno==ENOENT||errno==ENOTDIR?ATLAS_NE_LIFE_INVALID:ATLAS_NE_LIFE_IO;
}
static int exclusive_create(int d,const char *name){
    int fd=openat(d,name,O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK,0600);
    if(fd<0)return -1;
    if(fchmod(fd,0600)<0){int e=errno;close(fd);errno=e;return -1;}
    if(!path_same(d,name,fd)){close(fd);errno=EINVAL;return -1;}
    return fd;
}
static uint64_t get64(const uint8_t *b){
    uint64_t v=0;for(unsigned i=0;i<8;i++)v|=(uint64_t)b[i]<<(8u*i);return v;
}
static void put64(uint8_t *b,uint64_t v){for(unsigned i=0;i<8;i++)b[i]=(uint8_t)(v>>(8u*i));}
static bool write_record(int fd,uint64_t last){
    uint8_t record[RECORD_BYTES]={'A','T','N','L',1,0,0,0};
    put64(record+8,last);put64(record+16,~last);
    unsigned p=0;while(p<sizeof record){
        ssize_t n=write(fd,record+p,sizeof record-p);
        if(n<0&&errno==EINTR)continue;
        if(n<=0)return false;
        p+=(unsigned)n;
    }
    return fsync(fd)==0;
}
static bool read_record(int fd,uint64_t *last){
    uint8_t record[RECORD_BYTES];unsigned p=0;
    while(p<sizeof record){
        ssize_t n=read(fd,record+p,sizeof record-p);
        if(n<0&&errno==EINTR)continue;
        if(n<=0)return false;
        p+=(unsigned)n;
    }
    uint8_t extra;ssize_t n;
    do n=read(fd,&extra,1);while(n<0&&errno==EINTR);
    if(n!=0||memcmp(record,"ATNL\1\0\0\0",8)!=0)return false;
    uint64_t v=get64(record+8);
    if(get64(record+16)!=~v)return false;
    *last=v;return true;
}
static atlas_ne_lifetime_result lock_existing(int d,int *fd){
    *fd=checked_open(d,LOCK,O_RDWR,0);
    if(*fd<0)return failed_open();
    if(flock(*fd,LOCK_EX|LOCK_NB)<0){
        int e=errno;close(*fd);*fd=-1;return e==EWOULDBLOCK||e==EAGAIN?ATLAS_NE_LIFE_BUSY:ATLAS_NE_LIFE_IO;
    }
    if(!path_same(d,LOCK,*fd)){close(*fd);*fd=-1;return ATLAS_NE_LIFE_INVALID;}
    return ATLAS_NE_LIFE_OK;
}
static atlas_ne_lifetime_result clean_stale(int d){
    struct stat s;
    if(fstatat(d,NEXT,&s,AT_SYMLINK_NOFOLLOW)<0)return errno==ENOENT?ATLAS_NE_LIFE_OK:ATLAS_NE_LIFE_IO;
    // Only the reserved private scratch file from an interrupted
    // transaction may be removed, never a link or unrelated object.
    if(!private_regular(&s)||s.st_size<0||s.st_size>RECORD_BYTES)return ATLAS_NE_LIFE_INVALID;
    return unlinkat(d,NEXT,0)==0?ATLAS_NE_LIFE_OK:ATLAS_NE_LIFE_IO;
}
static atlas_ne_lifetime_result commit_record(int d,int lock,int old,uint64_t next){
    int fd=exclusive_create(d,NEXT);
    if(fd<0)return errno==EEXIST?ATLAS_NE_LIFE_INVALID:failed_open();
    bool ok=write_record(fd,next)&&path_same(d,NEXT,fd);
    if(close(fd)<0)ok=false;
    if(!ok)return ATLAS_NE_LIFE_IO;
    if(!directory_ok(d)||!path_same(d,LOCK,lock)||(old>=0?!path_same(d,STATE,old):!absent(d,STATE)))
        return ATLAS_NE_LIFE_INVALID;
    // From here onward, never claim a candidate on any failure. A
    // retry must reopen the actual authoritative state, not reuse next.
    if(renameat(d,NEXT,d,STATE)<0)return ATLAS_NE_LIFE_UNCERTAIN;
    if(fsync(d)<0)return ATLAS_NE_LIFE_UNCERTAIN;
    int verify=checked_open(d,STATE,O_RDONLY,RECORD_BYTES);
    if(verify<0)return ATLAS_NE_LIFE_UNCERTAIN;
    uint64_t committed=0;
    bool exact=read_record(verify,&committed)&&committed==next&&path_same(d,STATE,verify);
    if(close(verify)<0||!exact)return ATLAS_NE_LIFE_UNCERTAIN;
    return ATLAS_NE_LIFE_OK;
}
atlas_ne_lifetime_result atlas_ne_lifetime_provision(int d,uint64_t last_reserved){
    if(!directory_ok(d)||!absent(d,LOCK)||!absent(d,STATE)||!absent(d,NEXT))return ATLAS_NE_LIFE_INVALID;
    int lock=exclusive_create(d,LOCK);
    if(lock<0)return errno==EEXIST?ATLAS_NE_LIFE_INVALID:failed_open();
    atlas_ne_lifetime_result r=ATLAS_NE_LIFE_IO;
    if(flock(lock,LOCK_EX|LOCK_NB)==0&&fsync(lock)==0)r=commit_record(d,lock,-1,last_reserved);
    if(close(lock)<0&&r==ATLAS_NE_LIFE_OK)r=ATLAS_NE_LIFE_UNCERTAIN;
    // Never auto-delete failed provisioning artifacts/reinitialize.
    return r;
}
atlas_ne_lifetime_result atlas_ne_lifetime_allocate(int d,uint64_t *lifetime){
    if(!lifetime)return ATLAS_NE_LIFE_INVALID;
    *lifetime=0;
    if(!directory_ok(d))return ATLAS_NE_LIFE_INVALID;
    int lock=-1,old=-1;uint64_t last=0;
    atlas_ne_lifetime_result r=lock_existing(d,&lock);
    if(r!=ATLAS_NE_LIFE_OK)return r;
    old=checked_open(d,STATE,O_RDONLY,RECORD_BYTES);
    if(old<0){r=failed_open();goto done;}
    if(!read_record(old,&last)||!path_same(d,STATE,old)){r=ATLAS_NE_LIFE_INVALID;goto done;}
    if(last==UINT64_MAX){r=ATLAS_NE_LIFE_EXHAUSTED;goto done;}
    r=clean_stale(d);if(r!=ATLAS_NE_LIFE_OK)goto done;
    r=commit_record(d,lock,old,last+1);
done:
    if(old>=0&&close(old)<0&&r==ATLAS_NE_LIFE_OK)r=ATLAS_NE_LIFE_UNCERTAIN;
    if(close(lock)<0&&r==ATLAS_NE_LIFE_OK)r=ATLAS_NE_LIFE_UNCERTAIN;
    if(r==ATLAS_NE_LIFE_OK)*lifetime=last+1;
    return r;
}
