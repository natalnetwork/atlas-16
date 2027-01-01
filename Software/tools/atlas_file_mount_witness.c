#define _GNU_SOURCE
#include "atlas_file_mount_witness.h"
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <sys/sysmacros.h>
#include <unistd.h>

struct identity {
    dev_t dev,ns_dev;
    ino_t ino,ns_ino;
    uint64_t mount_id;
};
struct atlas_mount_witness {
    int fd,failed;
    struct identity id;
    char path[PATH_MAX];
};
/* Accept only a canonical absolute lexical path. Open each component
 * without following symlinks, retaining the directory FD throughout.
 * This is deliberately not a generic guest path resolver. */
static int path_valid(const char *p){
    if(!p||p[0]!='/'||!p[1]||strlen(p)>=PATH_MAX)return 0;
    for(const char *s=p+1;*s;){
        const char *e=strchr(s,'/');size_t n=e?(size_t)(e-s):strlen(s);
        if(!n||n>NAME_MAX||(n==1&&s[0]=='.')||(n==2&&s[0]=='.'&&s[1]=='.')||(e&&!e[1]))return 0;
        if(!e)break;
        s=e+1;
    }
    return 1;
}
static int open_pinned(const char *p){
    int fd=open("/",O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);
    if(fd<0)return -1;
    for(const char *s=p+1;*s;){
        const char *e=strchr(s,'/');size_t n=e?(size_t)(e-s):strlen(s);char part[NAME_MAX+1];
        memcpy(part,s,n);part[n]=0;
        int next=openat(fd,part,O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);
        int saved=errno;close(fd);
        if(next<0){errno=saved;return -1;}
        fd=next;if(!e)break;s=e+1;
    }
    return fd;
}
/* fdinfo mnt_id is available on Linux since 3.15, including older HPS
 * kernels which lack STATX_MNT_ID. Require a single well-formed nonzero
 * decimal ID. procfs failure is an unavailable witness, never fallback
 * to st_dev alone (bind mounts may share a device and inode). */
static int mount_id(int fd,uint64_t *out){
    char path[64],buf[4096];int k=snprintf(path,sizeof path,"/proc/self/fdinfo/%d",fd);
    if(k<1||(size_t)k>=sizeof path)return 0;
    int proc=open(path,O_RDONLY|O_CLOEXEC);if(proc<0)return 0;
    size_t n=0;ssize_t r;
    while(n<sizeof(buf)-1){r=read(proc,buf+n,sizeof(buf)-1-n);if(r<0&&errno==EINTR)continue;if(r<0){close(proc);return 0;}if(!r)break;n+=(size_t)r;}
    close(proc);if(n==sizeof(buf)-1)return 0;buf[n]=0;
    unsigned found=0;uint64_t id=0;
    for(char *s=buf;*s;){
        char *end=strchr(s,'\n');if(end)*end=0;
        if(!strncmp(s,"mnt_id:",7)){
            char *p=s+7;while(*p==' '||*p=='\t')p++;
            if(*p<'0'||*p>'9'||++found!=1)return 0;
            errno=0;char *stop=NULL;unsigned long long val=strtoull(p,&stop,10);
            if(errno||!stop||*stop||!val||val>UINT64_MAX)return 0;
            id=(uint64_t)val;
        }
        if(!end)break;
        s=end+1;
    }
    if(found!=1)return 0;
    *out=id;return 1;
}
static int capture(int fd,struct identity *id){
    struct stat s,ns;
    if(fstat(fd,&s)||!S_ISDIR(s.st_mode)||s.st_uid!=geteuid()||(s.st_mode&07777)!=0700)return AMW_ACCESS;
    if(stat("/proc/self/ns/mnt",&ns)||!mount_id(fd,&id->mount_id))return AMW_UNAVAILABLE;
    struct statvfs v;if(fstatvfs(fd,&v))return AMW_UNAVAILABLE;
    if(v.f_flag&ST_RDONLY)return AMW_READONLY;
    id->dev=s.st_dev;id->ino=s.st_ino;id->ns_dev=ns.st_dev;id->ns_ino=ns.st_ino;
    return AMW_OK;
}
static int equal_id(const struct identity *a,const struct identity *b){
    return a->dev==b->dev&&a->ino==b->ino&&a->mount_id==b->mount_id&&a->ns_dev==b->ns_dev&&a->ns_ino==b->ns_ino;
}
int atlas_mount_witness_open(const char *path,atlas_mount_witness **out){
    if(!out)return AMW_INVALID;
    *out=NULL;if(!path_valid(path))return AMW_INVALID;
    atlas_mount_witness *w=calloc(1,sizeof *w);if(!w)return AMW_UNAVAILABLE;
    w->fd=open_pinned(path);if(w->fd<0){free(w);return AMW_ACCESS;}
    int rc=capture(w->fd,&w->id);
    if(rc!=AMW_OK){atlas_mount_witness_close(w);return rc;}
    memcpy(w->path,path,strlen(path)+1);
    /* Independently re-open and compare before first admission. */
    rc=atlas_mount_witness_check(w);
    if(rc!=AMW_OK){atlas_mount_witness_close(w);return rc;}
    *out=w;return AMW_OK;
}
int atlas_mount_witness_check(atlas_mount_witness *w){
    if(!w)return AMW_INVALID;
    if(w->failed)return w->failed;
    struct identity pinned,current;
    int fd=-1,rc=capture(w->fd,&pinned);
    if(rc!=AMW_OK)goto fail;
    if(!equal_id(&w->id,&pinned)){rc=AMW_CHANGED;goto fail;}
    fd=open_pinned(w->path);
    if(fd<0){rc=AMW_CHANGED;goto fail;}
    rc=capture(fd,&current);
    if(rc!=AMW_OK)goto fail;
    if(!equal_id(&w->id,&current)){rc=AMW_CHANGED;goto fail;}
    close(fd);return AMW_OK;
fail:
    if(fd>=0)close(fd);
    w->failed=rc;return rc;
}
int atlas_mount_witness_dup_fd(atlas_mount_witness *w){
    if(atlas_mount_witness_check(w)!=AMW_OK){errno=ESTALE;return -1;}
    return fcntl(w->fd,F_DUPFD_CLOEXEC,3);
}
int atlas_mount_witness_guard(void *ctx,int fd){
    atlas_mount_witness *w=ctx;int rc=atlas_mount_witness_check(w);
    if(rc==AMW_OK){
        struct identity candidate;rc=capture(fd,&candidate);
        if(rc==AMW_OK&&!equal_id(&w->id,&candidate))rc=AMW_CHANGED;
        if(rc!=AMW_OK)w->failed=rc;
    }
    switch(rc){
        case AMW_OK:return 0;
        case AMW_READONLY:return EROFS;
        case AMW_ACCESS:return EACCES;
        case AMW_UNAVAILABLE:return ENOSYS;
        default:return ESTALE;
    }
}
int atlas_mount_witness_guard_scope(atlas_mount_witness *w,int fd,uint64_t mount_id,uint32_t maj,uint32_t min){
    int rc=atlas_mount_witness_guard(w,fd);
    if(rc)return rc;
    if(!mount_id||w->id.mount_id!=mount_id||major(w->id.dev)!=maj||minor(w->id.dev)!=min){
        w->failed=AMW_CHANGED;return ESTALE;
    }
    return 0;
}
void atlas_mount_witness_close(atlas_mount_witness *w){
    if(!w)return;
    if(w->fd>=0)close(w->fd);
    free(w);
}
const char *atlas_mount_witness_description(int rc){
    switch(rc){
        case AMW_OK:return "Mount directory and identity verified";
        case AMW_INVALID:return "Invalid trusted directory path";
        case AMW_ACCESS:return "Private directory missing or unsafe ownership/permissions";
        case AMW_CHANGED:return "Original mount or directory no longer matches; explicit remount required";
        case AMW_READONLY:return "Storage volume is read-only";
        case AMW_UNAVAILABLE:return "Cannot independently verify Linux mount identity";
        default:return "Unknown mount identity error";
    }
}
