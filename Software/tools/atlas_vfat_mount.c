#define _GNU_SOURCE
#include "atlas_vfat_mount.h"
#include "atlas_vfat_mount_internal.h"
#include "atlas_vfat_release_internal.h"
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <linux/magic.h>
#include <stdio.h>
#include <stdatomic.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/statfs.h>
#include <sys/statvfs.h>
#include <sys/sysmacros.h>
#include <unistd.h>

#define MAX_RECORD 8192u
#define MAX_MOUNTINFO (2u*1024u*1024u)

struct identity {
    dev_t dev,ns_dev;
    ino_t ino,ns_ino;
    uint64_t mount_id;
};
struct atlas_vfat_mount {
    int fd,failed;
    struct identity id;
    uint64_t expected_id;
    uint32_t major,minor,admission;
    atlas_vfat_mount_bound_fn bound;void *bound_ctx;
    char path[PATH_MAX];
};
/* Process-local admission serial, not a guest-visible or persistent
 * credential. Never reuse a serial, including after an exhausted counter. */
static _Atomic uint32_t next_admission=1;
static uint32_t allocate_admission(void){
    uint32_t n=atomic_load(&next_admission);
    while(n&&n<UINT32_MAX)
        if(atomic_compare_exchange_weak(&next_admission,&n,n+1))return n;
    return 0;
}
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
static int decimal(const char *s,uint64_t limit,uint64_t *val){
    if(!s||!*s)return 0;
    uint64_t v=0;
    for(;*s;s++){
        if(*s<'0'||*s>'9')return 0;
        unsigned d=(unsigned)(*s-'0');
        if(d>limit||v>(limit-d)/10)return 0;
        v=v*10+d;
    }
    *val=v;return 1;
}
static int decode_path(const char *src,char out[PATH_MAX]){
    size_t n=0;
    while(*src){
        char ch=*src++;
        if(ch=='\\'){
            if(strlen(src)<3)return 0;
            if(!memcmp(src,"040",3))ch=' ';
            else if(!memcmp(src,"011",3))ch='\t';
            else if(!memcmp(src,"012",3))ch='\n';
            else if(!memcmp(src,"134",3))ch='\\';
            else return 0;
            src+=3;
        }
        if(n>=PATH_MAX-1)return 0;
        out[n++]=ch;
    }
    out[n]=0;return n&&out[0]=='/';
}
static int option(const char *list,const char *name){
    size_t len=strlen(name);
    while(*list){
        const char *e=strchr(list,',');
        size_t n=e?(size_t)(e-list):strlen(list);
        if(n==len&&!memcmp(list,name,n))return 1;
        if(!e)break;
        list=e+1;
    }
    return 0;
}
static int access_mode(const char *mount,const char *super){
    if(option(mount,"ro")||option(super,"ro"))return AVM_READONLY;
    if(!option(mount,"rw")||!option(super,"rw"))return AVM_UNAVAILABLE;
    if(!option(mount,"nosuid")||!option(mount,"nodev")||!option(mount,"noexec")||
       option(mount,"suid")||option(mount,"dev")||option(mount,"exec"))return AVM_UNSAFE;
    return AVM_OK;
}
int atlas_vfat_mountinfo_check(const char *buf,size_t len,const char *path,uint64_t id,uint32_t maj,uint32_t min){
    if(!path_valid(path)||!id)return AVM_INVALID;
    if(!buf||!len||len>MAX_MOUNTINFO||buf[len-1]!='\n'||memchr(buf,0,len))return AVM_UNAVAILABLE;
    unsigned found=0;int result=AVM_CHANGED;
    for(size_t pos=0;pos<len;){
        const char *end=memchr(buf+pos,'\n',len-pos);
        if(!end)return AVM_UNAVAILABLE;
        size_t n=(size_t)(end-(buf+pos));
        if(!n||n>MAX_RECORD||memchr(buf+pos,'\r',n)||memchr(buf+pos,'\t',n))return AVM_UNAVAILABLE;
        char line[MAX_RECORD+1];memcpy(line,buf+pos,n);line[n]=0;pos+=n+1;
        char *save=NULL,*first=strtok_r(line," ",&save);uint64_t rowid=0;
        if(!decimal(first,UINT64_MAX,&rowid)||!rowid)return AVM_UNAVAILABLE;
        if(rowid!=id)continue;
        if(++found!=1)return AVM_UNAVAILABLE;
        char *parent=strtok_r(NULL," ",&save),*device=strtok_r(NULL," ",&save);
        char *root=strtok_r(NULL," ",&save),*point=strtok_r(NULL," ",&save),*opts=strtok_r(NULL," ",&save);
        uint64_t parent_id,devmaj,devmin;
        if(!decimal(parent,UINT64_MAX,&parent_id)||!parent_id||!device||!root||!point||!opts)return AVM_UNAVAILABLE;
        char *colon=strchr(device,':');if(!colon)return AVM_UNAVAILABLE;
        *colon=0;
        if(!decimal(device,UINT32_MAX,&devmaj)||!decimal(colon+1,UINT32_MAX,&devmin))return AVM_UNAVAILABLE;
        char decoded_root[PATH_MAX],decoded_point[PATH_MAX];
        if(!decode_path(root,decoded_root)||!decode_path(point,decoded_point))return AVM_UNAVAILABLE;
        char *separator;
        do{separator=strtok_r(NULL," ",&save);}while(separator&&strcmp(separator,"-"));
        if(!separator)return AVM_UNAVAILABLE;
        char *fs=strtok_r(NULL," ",&save),*source=strtok_r(NULL," ",&save),*super=strtok_r(NULL," ",&save);
        if(!fs||!source||!super||strtok_r(NULL," ",&save))return AVM_UNAVAILABLE;
        if(devmaj!=maj||devmin!=min||strcmp(decoded_root,"/")||strcmp(decoded_point,path))result=AVM_CHANGED;
        else if(strcmp(fs,"vfat"))result=AVM_WRONG_FS;
        else result=access_mode(opts,super);
    }
    return result;
}
/* Read from fixed procfs paths only. Never accept caller-supplied runtime
 * mountinfo or silently use st_dev alone when proc evidence is absent. */
static int read_proc(const char *path,char *buf,size_t cap,size_t *len){
    int fd=open(path,O_RDONLY|O_CLOEXEC);if(fd<0)return 0;
    size_t n=0;
    while(n<cap){
        ssize_t r=read(fd,buf+n,cap-n);
        if(r<0&&errno==EINTR)continue;
        if(r<0){close(fd);return 0;}
        if(!r){close(fd);*len=n;return 1;}
        n+=(size_t)r;
    }
    close(fd);return 0;
}
static int fd_mount_id(int fd,uint64_t *out){
    char path[64],buf[4096];int k=snprintf(path,sizeof path,"/proc/self/fdinfo/%d",fd);
    if(k<1||(size_t)k>=sizeof path)return 0;
    size_t n;
    if(!read_proc(path,buf,sizeof(buf)-1,&n)||!n||buf[n-1]!='\n'||memchr(buf,0,n))return 0;
    buf[n]=0;unsigned found=0;uint64_t val=0;
    char *save=NULL;
    for(char *s=strtok_r(buf,"\n",&save);s;s=strtok_r(NULL,"\n",&save)){
        if(strncmp(s,"mnt_id:",7))continue;
        s+=7;while(*s==' '||*s=='\t')s++;
        if(++found!=1||!decimal(s,UINT64_MAX,&val)||!val)return 0;
    }
    if(found!=1)return 0;
    *out=val;return 1;
}
static int capture(atlas_vfat_mount *w,int fd,struct identity *id){
    struct stat s,ns;
    if(fstat(fd,&s)||!S_ISDIR(s.st_mode))return AVM_ACCESS;
    struct statfs fs;
    if(fstatfs(fd,&fs))return AVM_UNAVAILABLE;
    if((unsigned long)fs.f_type!=MSDOS_SUPER_MAGIC)return AVM_WRONG_FS;
    if(major(s.st_dev)!=w->major||minor(s.st_dev)!=w->minor)return AVM_CHANGED;
    if(stat("/proc/self/ns/mnt",&ns)||!fd_mount_id(fd,&id->mount_id))return AVM_UNAVAILABLE;
    if(id->mount_id!=w->expected_id)return AVM_CHANGED;
    struct statvfs v;if(fstatvfs(fd,&v))return AVM_UNAVAILABLE;
    if(v.f_flag&ST_RDONLY)return AVM_READONLY;
    char *buf=malloc(MAX_MOUNTINFO+1u);if(!buf)return AVM_UNAVAILABLE;
    size_t n;int rc=AVM_UNAVAILABLE;
    if(read_proc("/proc/self/mountinfo",buf,MAX_MOUNTINFO+1u,&n))
        rc=atlas_vfat_mountinfo_check(buf,n,w->path,id->mount_id,w->major,w->minor);
    free(buf);
    if(rc!=AVM_OK)return rc;
    id->dev=s.st_dev;id->ino=s.st_ino;id->ns_dev=ns.st_dev;id->ns_ino=ns.st_ino;
    return AVM_OK;
}
static int equal_id(const struct identity *a,const struct identity *b){
    return a->dev==b->dev&&a->ino==b->ino&&a->mount_id==b->mount_id&&a->ns_dev==b->ns_dev&&a->ns_ino==b->ns_ino;
}
static int mount_open(const char *path,uint64_t id,uint32_t maj,uint32_t min,
    atlas_vfat_mount_bound_fn bound,void *context,atlas_vfat_mount **out){
    if(!out)return AVM_INVALID;
    *out=NULL;if(!id||!path_valid(path))return AVM_INVALID;
    atlas_vfat_mount *w=calloc(1,sizeof *w);if(!w)return AVM_UNAVAILABLE;
    w->expected_id=id;w->major=maj;w->minor=min;w->bound=bound;w->bound_ctx=context;
    memcpy(w->path,path,strlen(path)+1);
    w->fd=open_pinned(path);if(w->fd<0){free(w);return AVM_ACCESS;}
    int rc=capture(w,w->fd,&w->id);
    if(rc==AVM_OK)rc=atlas_vfat_mount_check(w);
    if(rc==AVM_OK&&!(w->admission=allocate_admission()))rc=AVM_UNAVAILABLE;
    if(rc!=AVM_OK){atlas_vfat_mount_close(w);return rc;}
    *out=w;return AVM_OK;
}
int atlas_vfat_mount_open(const char *path,uint64_t id,uint32_t maj,uint32_t min,atlas_vfat_mount **out){
    return mount_open(path,id,maj,min,NULL,NULL,out);
}
int atlas_vfat_mount_open_bound(const char *path,uint64_t id,uint32_t maj,uint32_t min,
    atlas_vfat_mount_bound_fn bound,void *context,atlas_vfat_mount **out){
    if(!out)return AVM_INVALID;
    *out=NULL;if(!bound||!context)return AVM_INVALID;
    return mount_open(path,id,maj,min,bound,context,out);
}
int atlas_vfat_mount_check(atlas_vfat_mount *w){
    if(!w)return AVM_INVALID;
    if(w->failed)return w->failed;
    struct identity pinned,current;
    int fd=-1,rc=capture(w,w->fd,&pinned);
    if(rc!=AVM_OK)goto fail;
    if(!equal_id(&w->id,&pinned)){rc=AVM_CHANGED;goto fail;}
    /* Original live witness is bracketed by the original mount's own
     * pinned object and current path checks. Never replace either. */
    if(w->bound&&w->bound(w->bound_ctx)){rc=AVM_CHANGED;goto fail;}
    fd=open_pinned(w->path);
    if(fd<0){rc=AVM_CHANGED;goto fail;}
    rc=capture(w,fd,&current);
    if(rc!=AVM_OK)goto fail;
    if(!equal_id(&w->id,&current)){rc=AVM_CHANGED;goto fail;}
    close(fd);return AVM_OK;
fail:
    if(fd>=0)close(fd);
    w->failed=rc;return rc;
}
int atlas_vfat_mount_dup_fd(atlas_vfat_mount *w){
    if(atlas_vfat_mount_check(w)!=AVM_OK){errno=ESTALE;return -1;}
    return fcntl(w->fd,F_DUPFD_CLOEXEC,3);
}
int atlas_vfat_mount_guard(void *ctx,int fd){
    atlas_vfat_mount *w=ctx;int rc=atlas_vfat_mount_check(w);
    if(rc==AVM_OK){
        struct identity candidate;rc=capture(w,fd,&candidate);
        if(rc==AVM_OK&&!equal_id(&w->id,&candidate))rc=AVM_CHANGED;
        if(rc!=AVM_OK)w->failed=rc;
    }
    switch(rc){
        case AVM_OK:return 0;
        case AVM_READONLY:return EROFS;
        case AVM_ACCESS:case AVM_UNSAFE:return EACCES;
        case AVM_UNAVAILABLE:return ENOSYS;
        default:return ESTALE;
    }
}
void atlas_vfat_mount_close(atlas_vfat_mount *w){
    if(w){if(w->fd>=0)close(w->fd);free(w);}
}
const char *atlas_vfat_mount_description(int rc){
    switch(rc){
        case AVM_OK:return "Linux vfat mount identity verified";
        case AVM_INVALID:return "Invalid administrator mount path or identity";
        case AVM_ACCESS:return "Mount directory missing or unsafe";
        case AVM_CHANGED:return "Original mount identity changed; explicit admission required";
        case AVM_READONLY:return "Exchange volume is read-only";
        case AVM_UNAVAILABLE:return "Kernel mount identity evidence unavailable or malformed";
        case AVM_WRONG_FS:return "Exchange volume is not Linux vfat";
        case AVM_UNSAFE:return "Require nodev,nosuid,noexec on the exchange mount";
        default:return "Unknown vfat mount error";
    }
}

int atlas_vfat_mount_release_identity(atlas_vfat_mount *w,atlas_vfat_release *ticket){
    if(!ticket)return AVM_INVALID;
    memset(ticket,0,sizeof *ticket);ticket->ns_fd=-1;
    int rc=atlas_vfat_mount_check(w);if(rc!=AVM_OK)return rc;
    ticket->id=w->expected_id;ticket->major=w->major;ticket->minor=w->minor;ticket->admission=w->admission;
    ticket->ns_dev=w->id.ns_dev;ticket->ns_ino=w->id.ns_ino;
    memcpy(ticket->path,w->path,strlen(w->path)+1);return AVM_OK;
}
