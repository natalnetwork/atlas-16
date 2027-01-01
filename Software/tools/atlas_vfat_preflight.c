#define _GNU_SOURCE
#define _FILE_OFFSET_BITS 64
#include "atlas_vfat_preflight.h"
#include "atlas_vfat_device_scope_internal.h"
#include <errno.h>
#include <fcntl.h>
#include <linux/fs.h>
#include <linux/magic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/statfs.h>
#include <sys/sysmacros.h>
#include <unistd.h>

#define NODE_MAX 63u
struct atlas_vfat_preflight {
    int devroot,nodefd,fd,failed;
    uint32_t maj,min,sector;
    uint64_t diskseq,bytes;
    struct stat root_state,node_state;
    char name[NODE_MAX+1];
    atlas_vfat_unmounted_scope *scope;
};
static int name_ok(const char *s){
    if(!s||!s[0]||s[0]=='.')return 0;
    for(size_t i=0;;i++){
        if(i>NODE_MAX)return 0;
        unsigned char c=(unsigned char)s[i];
        if(!c)return 1;
        if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||
               c=='_'||c=='-'||c=='.'))return 0;
    }
}
static int same_node(const struct stat *a,const struct stat *b){
    return S_ISBLK(a->st_mode)&&S_ISBLK(b->st_mode)&&a->st_dev==b->st_dev&&
        a->st_ino==b->st_ino&&a->st_rdev==b->st_rdev;
}
static int root_current(const atlas_vfat_preflight *p){
    struct stat now,held;struct statfs fs;
    return !fstat(p->devroot,&held)&&!fstatfs(p->devroot,&fs)&&
        (unsigned long)fs.f_type==TMPFS_MAGIC&&S_ISDIR(held.st_mode)&&
        !lstat("/dev",&now)&&S_ISDIR(now.st_mode)&&
        held.st_dev==p->root_state.st_dev&&held.st_ino==p->root_state.st_ino&&
        now.st_dev==held.st_dev&&now.st_ino==held.st_ino;
}
static int actual_identity(atlas_vfat_preflight *p,int first){
    struct stat pinned,opened,named;
    int flags=fcntl(p->fd,F_GETFL),sector=0;
    uint64_t seq=0,bytes=0;
    if(!root_current(p)||fstat(p->nodefd,&pinned)||fstat(p->fd,&opened)||
       fstatat(p->devroot,p->name,&named,AT_SYMLINK_NOFOLLOW)||
       !same_node(&p->node_state,&pinned)||!same_node(&pinned,&opened)||
       !same_node(&pinned,&named)||major(opened.st_rdev)!=p->maj||minor(opened.st_rdev)!=p->min||
       flags<0||(flags&O_ACCMODE)!=O_RDONLY)
        return AVPF_CHANGED;
    if(ioctl(p->fd,BLKGETDISKSEQ,&seq)||ioctl(p->fd,BLKGETSIZE64,&bytes)||
       ioctl(p->fd,BLKSSZGET,&sector)||!seq||!bytes||
       !(sector==512||sector==1024||sector==2048||sector==4096)||bytes%(uint64_t)sector||
       bytes>INT64_MAX)
        return AVPF_UNAVAILABLE;
    if(seq!=p->diskseq)return AVPF_CHANGED;
    if(first){p->bytes=bytes;p->sector=(uint32_t)sector;}
    else if(p->bytes!=bytes||p->sector!=(uint32_t)sector)return AVPF_CHANGED;
    return AVPF_HELD_SCOPE_ONLY;
}
static int scope_code(int rc){
    switch(rc){
        case AVDS_ABSENT_SCOPE_ONLY:return AVPF_HELD_SCOPE_ONLY;
        case AVDS_BUSY:case AVDS_SWAP_ACTIVE:case AVDS_PROPAGATING:return AVPF_BUSY;
        case AVDS_CHANGED:return AVPF_CHANGED;
        default:return AVPF_UNAVAILABLE;
    }
}
void atlas_vfat_preflight_close(atlas_vfat_preflight *p){
    if(!p)return;
    atlas_vfat_unmounted_scope_close(p->scope);
    if(p->fd>=0)close(p->fd);
    if(p->nodefd>=0)close(p->nodefd);
    if(p->devroot>=0)close(p->devroot);
    free(p);
}
int atlas_vfat_preflight_open(const char *node,uint32_t maj,uint32_t min,
    uint64_t seq,atlas_vfat_preflight **out){
    if(!out)return AVPF_INVALID;
    *out=NULL;
    if(getuid()||geteuid()||!name_ok(node)||!maj||!seq)return AVPF_INVALID;
    atlas_vfat_preflight *p=calloc(1,sizeof *p);if(!p)return AVPF_UNAVAILABLE;
    p->fd=p->nodefd=p->devroot=-1;p->maj=maj;p->min=min;p->diskseq=seq;
    memcpy(p->name,node,strlen(node)+1);
    int rc=AVPF_UNAVAILABLE,procfd=-1;
    p->devroot=open("/dev",O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
    if(p->devroot<0||fstat(p->devroot,&p->root_state)||!root_current(p))goto done;
    /* Pin the inode with O_PATH before opening any actual device. A node
     * replacement or character-device/symlink cannot pass this gate. */
    p->nodefd=openat(p->devroot,node,O_PATH|O_CLOEXEC|O_NOFOLLOW);
    if(p->nodefd<0){if(errno==ENOENT)rc=AVPF_CHANGED;goto done;}
    if(fstat(p->nodefd,&p->node_state)){rc=AVPF_UNAVAILABLE;goto done;}
    if(!S_ISBLK(p->node_state.st_mode)||major(p->node_state.st_rdev)!=maj||
       minor(p->node_state.st_rdev)!=min){rc=AVPF_CHANGED;goto done;}
    procfd=open("/proc/self/fd",O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    struct statfs proc;
    if(procfd<0||fstatfs(procfd,&proc)||(unsigned long)proc.f_type!=PROC_SUPER_MAGIC)goto done;
    char name[32];int n=snprintf(name,sizeof name,"%d",p->nodefd);
    if(n<=0||(size_t)n>=sizeof name)goto done;
    /* Only the proc magic link for this process's pinned O_PATH inode.
     * Kernel exclusive block claim, no O_RDWR/O_CREAT, no arbitrary path. */
    p->fd=openat(procfd,name,O_RDONLY|O_EXCL|O_NONBLOCK|O_CLOEXEC);
    if(p->fd<0){if(errno==EBUSY)rc=AVPF_BUSY;goto done;}
    rc=actual_identity(p,1);if(rc!=AVPF_HELD_SCOPE_ONLY)goto done;
    rc=scope_code(atlas_vfat_unmounted_scope_open(maj,min,seq,p->bytes,&p->scope));
    if(rc!=AVPF_HELD_SCOPE_ONLY)goto done;
    rc=atlas_vfat_preflight_check(p);
    if(rc!=AVPF_HELD_SCOPE_ONLY)goto done;
    *out=p;
done:
    if(procfd>=0)close(procfd);
    if(rc!=AVPF_HELD_SCOPE_ONLY)atlas_vfat_preflight_close(p);
    return rc;
}
int atlas_vfat_preflight_check(atlas_vfat_preflight *p){
    if(!p)return AVPF_INVALID;
    if(p->failed)return p->failed;
    int rc=actual_identity(p,0);
    if(rc==AVPF_HELD_SCOPE_ONLY)rc=scope_code(atlas_vfat_unmounted_scope_check(p->scope));
    if(rc==AVPF_HELD_SCOPE_ONLY)rc=actual_identity(p,0);
    if(rc!=AVPF_HELD_SCOPE_ONLY)p->failed=rc;
    return rc;
}
static int read_exact(void *ctx,uint64_t offset,void *dst,size_t bytes){
    atlas_vfat_preflight *p=ctx;
    if(!p||offset>p->bytes||bytes>p->bytes-offset||offset>INT64_MAX)return ESTALE;
    int check=actual_identity(p,0);
    if(check!=AVPF_HELD_SCOPE_ONLY){p->failed=check;return ESTALE;}
    unsigned interrupted=0;ssize_t n;
    do {n=pread(p->fd,dst,bytes,(off_t)offset);}
    while(n<0&&errno==EINTR&&interrupted++<7);
    return n==(ssize_t)bytes?0:EIO;
}
int atlas_vfat_preflight_header(atlas_vfat_preflight *p,int *header,
    struct atlas_vfat_header_report *out){
    if(header)*header=AVFH_INVALID;
    if(out)memset(out,0,sizeof *out);
    if(!p||!header||!out)return AVPF_INVALID;
    int rc=atlas_vfat_preflight_check(p);
    if(rc!=AVPF_HELD_SCOPE_ONLY)return rc;
    struct atlas_vfat_header_report candidate;
    int parsed=atlas_vfat_clean_header(read_exact,p,p->bytes,p->sector,&candidate);
    rc=atlas_vfat_preflight_check(p);
    if(rc!=AVPF_HELD_SCOPE_ONLY)return rc;
    *header=parsed;
    if(parsed!=AVFH_CLEAR){p->failed=AVPF_HEADER_REFUSED;return p->failed;}
    *out=candidate;return AVPF_HELD_SCOPE_ONLY;
}
int atlas_vfat_preflight_offline_check(atlas_vfat_preflight *p,int checker,const uint8_t digest[32],unsigned ms,int *detail,struct atlas_vfat_offline_report *out){
    if(detail)*detail=AVO_INVALID;
    if(out)memset(out,0,sizeof *out);
    if(!p||!detail||!out)return AVPF_INVALID;
    struct atlas_vfat_header_report header;int hc;
    int rc=atlas_vfat_preflight_header(p,&hc,&header);
    if(rc!=AVPF_HELD_SCOPE_ONLY)return rc;
    struct atlas_vfat_offline_report candidate;
    int result=atlas_vfat_offline_run(p->fd,checker,digest,header.cluster_count,ms,&candidate);
    rc=atlas_vfat_preflight_check(p);if(rc!=AVPF_HELD_SCOPE_ONLY)return rc;
    *detail=result;
    if(result!=AVO_CLEAR_SCOPE_ONLY){p->failed=AVPF_OFFLINE_REFUSED;return p->failed;}
    *out=candidate;return AVPF_HELD_SCOPE_ONLY;
}
const char *atlas_vfat_preflight_description(int code){
    switch(code){
        case AVPF_HELD_SCOPE_ONLY:return "Read-only exclusive unmounted scope verified; no mount or write authority";
        case AVPF_INVALID:return "Invalid dedicated administrator device selection";
        case AVPF_BUSY:return "Device or related mount, holder, swap or namespace is busy/unsafe";
        case AVPF_CHANGED:return "Selected device, geometry, disk generation or namespace changed";
        case AVPF_UNAVAILABLE:return "Complete trusted device and namespace evidence unavailable";
        case AVPF_HEADER_REFUSED:return "FAT32 header refused; keep unmounted for explicit inspection";
        case AVPF_OFFLINE_REFUSED:return "Read-only filesystem check refused; keep unmounted for explicit inspection";
        default:return "Unknown pre-mount scope error";
    }
}
