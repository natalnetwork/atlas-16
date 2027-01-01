#define _GNU_SOURCE
#define _FILE_OFFSET_BITS 64
#include "atlas_vfat_attach_target_internal.h"
#include "atlas_vfat_release_internal.h"
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/magic.h>
#include <linux/stat.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/statfs.h>
#include <sys/sysmacros.h>
#include <unistd.h>

/* Root and each canonical component are independently pinned. Keeping
 * every descriptor also prevents inode reuse during a replacement. */
#define CHAIN 4u
struct target_id {dev_t dev;uint64_t ino,mount;};
struct atlas_vfat_attach_target {
    atlas_vfat_release ns;
    int fd[CHAIN],failed,borrowed,mounted,uncovered;
    struct target_id id[CHAIN],mounted_id;
};
static int identity(int fd,struct target_id *out){
    struct stat st;struct statx sx;
    if(fd<0||fstat(fd,&st))return AVAT_UNAVAILABLE;
    if(!S_ISDIR(st.st_mode)||st.st_uid!=0||(st.st_mode&0022))return AVAT_UNSAFE;
    unsigned mask=STATX_MNT_ID|STATX_TYPE|STATX_INO;
    if(statx(fd,"",AT_EMPTY_PATH|AT_SYMLINK_NOFOLLOW,mask,&sx)||(sx.stx_mask&mask)!=mask||
       !sx.stx_mnt_id||!S_ISDIR(sx.stx_mode)||sx.stx_ino!=(uint64_t)st.st_ino||
       sx.stx_dev_major!=major(st.st_dev)||sx.stx_dev_minor!=minor(st.st_dev))return AVAT_UNAVAILABLE;
    *out=(struct target_id){st.st_dev,(uint64_t)st.st_ino,sx.stx_mnt_id};
    return AVAT_OK;
}
static int same(const struct target_id *a,const struct target_id *b){
    return a->dev==b->dev&&a->ino==b->ino&&a->mount==b->mount;
}
static void close_chain(int fd[CHAIN]){for(unsigned i=0;i<CHAIN;i++)if(fd[i]>=0){close(fd[i]);fd[i]=-1;}}
static int open_chain(int fd[CHAIN],struct target_id id[CHAIN],int want_mount){
    const char *names[CHAIN]={"/",ATLAS_VFAT_ATTACH_RUN,ATLAS_VFAT_ATTACH_PARENT,ATLAS_VFAT_ATTACH_LEAF};
    int rc=AVAT_UNAVAILABLE;
    for(unsigned i=0;i<CHAIN;i++)fd[i]=-1;
    for(unsigned i=0;i<CHAIN;i++){
        fd[i]=i?openat(fd[i-1],names[i],O_PATH|O_NOFOLLOW|O_CLOEXEC):
                 open(names[i],O_PATH|O_NOFOLLOW|O_CLOEXEC);
        if(fd[i]<0){rc=errno==ENOENT||errno==ENOTDIR?AVAT_CHANGED:AVAT_UNAVAILABLE;goto fail;}
        rc=identity(fd[i],&id[i]);if(rc!=AVAT_OK)goto fail;
    }
    /* Existing mount root (including bind) is not an empty target even
     * if it happens to contain no entries. */
    if((id[CHAIN-1].mount!=id[CHAIN-2].mount)!=want_mount){rc=AVAT_UNSAFE;goto fail;}
    return AVAT_OK;
fail:
    close_chain(fd);return rc;
}
static int empty_directory(int fd,const struct target_id *pinned){
    int copy=openat(fd,".",O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
    if(copy<0)return AVAT_UNAVAILABLE;
    struct target_id id;int rc=identity(copy,&id);
    if(rc!=AVAT_OK||!same(&id,pinned)){close(copy);return rc==AVAT_OK?AVAT_CHANGED:rc;}
    DIR *dir=fdopendir(copy);if(!dir){close(copy);return AVAT_UNAVAILABLE;}
    for(;;){
        errno=0;struct dirent *entry=readdir(dir);
        if(!entry){rc=errno?AVAT_UNAVAILABLE:AVAT_OK;break;}
        if(strcmp(entry->d_name,".")&&strcmp(entry->d_name,"..")){rc=AVAT_NOT_EMPTY;break;}
    }
    if(closedir(dir)&&rc==AVAT_OK)rc=AVAT_UNAVAILABLE;
    return rc;
}
static int compare_chain(const atlas_vfat_attach_target *t){
    int fd[CHAIN];struct target_id id[CHAIN],held;
    int rc=open_chain(fd,id,0);if(rc!=AVAT_OK)return rc;
    for(unsigned i=0;i<CHAIN;i++){
        rc=identity(t->fd[i],&held);if(rc!=AVAT_OK)break;
        if(!same(&held,&t->id[i])||!same(&id[i],&t->id[i])){rc=AVAT_CHANGED;break;}
    }
    close_chain(fd);return rc;
}
int atlas_vfat_attach_target_check(atlas_vfat_attach_target *t){
    if(!t)return AVAT_INVALID;
    if(t->failed)return t->failed;
    if(t->mounted||t->uncovered)return t->failed=AVAT_CHANGED;
    if(getuid()||geteuid()||!atlas_vfat_private_namespace(&t->ns))return t->failed=AVAT_UNSAFE;
    int rc=compare_chain(t);
    if(rc==AVAT_OK)rc=empty_directory(t->fd[CHAIN-1],&t->id[CHAIN-1]);
    if(rc==AVAT_OK)rc=compare_chain(t);
    if(rc==AVAT_OK&&!atlas_vfat_private_namespace(&t->ns))rc=AVAT_UNSAFE;
    if(rc!=AVAT_OK)t->failed=rc;
    return rc;
}
void atlas_vfat_attach_target_close(atlas_vfat_attach_target *t){
    if(!t)return;
    close_chain(t->fd);if(t->ns.ns_fd>=0)close(t->ns.ns_fd);free(t);
}
int atlas_vfat_attach_target_open(int expected,atlas_vfat_attach_target **out){
    if(!out)return AVAT_INVALID;
    *out=NULL;
    int flags=fcntl(expected,F_GETFD);
    if(getuid()||geteuid()||flags<0||!(flags&FD_CLOEXEC))return AVAT_INVALID;
    struct target_id independent;int rc=identity(expected,&independent);if(rc!=AVAT_OK)return rc;
    atlas_vfat_attach_target *t=calloc(1,sizeof *t);if(!t)return AVAT_UNAVAILABLE;
    for(unsigned i=0;i<CHAIN;i++)t->fd[i]=-1;
    t->ns.ns_fd=open("/proc/self/ns/mnt",O_RDONLY|O_CLOEXEC);
    struct stat st;struct statfs fs;
    if(t->ns.ns_fd<0||fstat(t->ns.ns_fd,&st)||fstatfs(t->ns.ns_fd,&fs)||(unsigned long)fs.f_type!=NSFS_MAGIC){rc=AVAT_UNAVAILABLE;goto fail;}
    t->ns.ns_dev=st.st_dev;t->ns.ns_ino=st.st_ino;
    if(!atlas_vfat_private_namespace(&t->ns)){rc=AVAT_UNSAFE;goto fail;}
    rc=open_chain(t->fd,t->id,0);if(rc!=AVAT_OK)goto fail;
    if(!same(&independent,&t->id[CHAIN-1])){rc=AVAT_CHANGED;goto fail;}
    rc=atlas_vfat_attach_target_check(t);if(rc!=AVAT_OK)goto fail;
    if(identity(expected,&independent)!=AVAT_OK||!same(&independent,&t->id[CHAIN-1])){rc=AVAT_CHANGED;goto fail;}
    *out=t;return AVAT_OK;
fail:
    atlas_vfat_attach_target_close(t);return rc;
}

int atlas_vfat_attach_target_borrow(atlas_vfat_attach_target *t){
    if(atlas_vfat_attach_target_check(t)!=AVAT_OK||t->borrowed)return -1;
    t->borrowed=1;return t->fd[CHAIN-1];
}
static int compare_mounted(atlas_vfat_attach_target *t,const struct target_id *mount){
    int fd[CHAIN];struct target_id fresh[CHAIN],held;
    int rc=open_chain(fd,fresh,1);if(rc!=AVAT_OK)return rc;
    for(unsigned i=0;i<CHAIN;i++){
        rc=identity(t->fd[i],&held);if(rc!=AVAT_OK)break;
        if(!same(&held,&t->id[i])||!same(&fresh[i],i==CHAIN-1?mount:&t->id[i])){rc=AVAT_CHANGED;break;}
    }
    close_chain(fd);return rc;
}
int atlas_vfat_attach_target_observe_mounted(atlas_vfat_attach_target *t,int mountfd){
    if(!t)return AVAT_INVALID;
    if(t->failed)return t->failed;
    if(!t->borrowed||t->uncovered)return t->failed=AVAT_CHANGED;
    if(getuid()||geteuid()||!atlas_vfat_private_namespace(&t->ns))return t->failed=AVAT_UNSAFE;
    struct target_id mount,again;int rc=identity(mountfd,&mount);
    if(rc==AVAT_OK&&t->mounted&&!same(&mount,&t->mounted_id))rc=AVAT_CHANGED;
    if(rc==AVAT_OK)rc=compare_mounted(t,&mount);
    if(rc==AVAT_OK)rc=identity(mountfd,&again);
    if(rc==AVAT_OK&&!same(&mount,&again))rc=AVAT_CHANGED;
    if(rc==AVAT_OK)rc=compare_mounted(t,&mount);
    if(rc==AVAT_OK&&!atlas_vfat_private_namespace(&t->ns))rc=AVAT_UNSAFE;
    if(rc!=AVAT_OK)return t->failed=rc;
    t->mounted=1;t->mounted_id=mount;return AVAT_OK;
}
int atlas_vfat_attach_target_observe_uncovered(atlas_vfat_attach_target *t){
    if(!t)return AVAT_INVALID;
    if(t->failed)return t->failed;
    if(!t->mounted)return t->failed=AVAT_CHANGED;
    if(getuid()||geteuid()||!atlas_vfat_private_namespace(&t->ns))return t->failed=AVAT_UNSAFE;
    int rc=compare_chain(t);
    if(rc==AVAT_OK)rc=empty_directory(t->fd[CHAIN-1],&t->id[CHAIN-1]);
    if(rc==AVAT_OK)rc=compare_chain(t);
    if(rc==AVAT_OK&&!atlas_vfat_private_namespace(&t->ns))rc=AVAT_UNSAFE;
    if(rc!=AVAT_OK)return t->failed=rc;
    t->uncovered=1;return AVAT_OK;
}
