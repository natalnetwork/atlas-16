#define _GNU_SOURCE
#include "atlas_vfat_exchange.h"
#include "atlas_vfat_release_internal.h"
#include "atlas_vfat_recovery_internal.h"
#include "atlas_vfat_exchange_internal.h"
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/fs.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>

#define TEMP_NAME "ATLASNEW.TMP"
#define BACKUP_NAME "ATLASOLD.BAK"
#define CHUNK 65536u

typedef struct atlas_vfat_exchange_result result;
typedef struct atlas_vfat_exchange_entry entry;
struct atlas_vfat_exchange {
    int fd,stopped;
    dev_t dev;
    atlas_vfat_exchange_guard_fn guard;
    void *ctx;
};
struct row {entry e;char actual[13];struct stat st;};
struct listing {size_t n;struct row row[AVX_MAX_FILES];};

static result r(int code,int error,int phase){return (result){code,error,phase};}
static result io(int e,int phase){return r(e==EROFS?AVX_READONLY:e==ENOSPC?AVX_NO_SPACE:AVX_IO,e,phase);}
static result gate(atlas_vfat_exchange *v,int phase){
    if(!v)return r(AVX_INVALID,EINVAL,phase);
    if(v->stopped)return r(AVX_LOST,ESTALE,phase);
    int e=v->guard(v->ctx,v->fd);
    if(e){v->stopped=1;return r(e==EROFS?AVX_READONLY:AVX_LOST,e,phase);}
    return r(AVX_OK,0,phase);
}
static int canonical(const char *s,char out[13]){
    if(!s||!*s)return 0;
    unsigned stem=0,ext=0,n=0;int dot=0;
    for(;*s;s++){
        unsigned char c=(unsigned char)*s;
        if(c=='.'){
            if(dot||!stem)return 0;
            dot=1;
        }else{
            if(c>='a'&&c<='z')c=(unsigned char)(c-'a'+'A');
            if(!((c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='_'||c=='-'))return 0;
            if(dot){if(++ext>3)return 0;}else if(++stem>8)return 0;
        }
        if(n>=12)return 0;
        out[n++]=(char)c;
    }
    if(dot&&!ext)return 0;
    out[n]=0;
    /* Windows DOS device aliases remain reserved even with an extension. */
    if((stem==3&&(!memcmp(out,"CON",3)||!memcmp(out,"PRN",3)||!memcmp(out,"AUX",3)||!memcmp(out,"NUL",3)))||
       (stem==4&&(!memcmp(out,"COM",3)||!memcmp(out,"LPT",3))&&out[3]>='1'&&out[3]<='9'))return 0;
    return 1;
}
static int guest_name(const char *s,char out[13]){
    return canonical(s,out)&&strcmp(out,TEMP_NAME)&&strcmp(out,BACKUP_NAME);
}
static int same_inode(const struct stat *a,const struct stat *b){
    return a->st_dev==b->st_dev&&a->st_ino==b->st_ino;
}
static int safe_file(atlas_vfat_exchange *v,const struct stat *s){
    return s->st_dev==v->dev&&S_ISREG(s->st_mode)&&s->st_nlink==1&&s->st_size>=0&&(uint64_t)s->st_size<=AVX_MAX_FILE;
}
static int unchanged(const struct stat *a,const struct stat *b){
    return same_inode(a,b)&&a->st_size==b->st_size&&
        a->st_mtim.tv_sec==b->st_mtim.tv_sec&&a->st_mtim.tv_nsec==b->st_mtim.tv_nsec&&
        a->st_ctim.tv_sec==b->st_ctim.tv_sec&&a->st_ctim.tv_nsec==b->st_ctim.tv_nsec;
}
/* Pin the directory entry without opening its data first. Even a name
 * raced to a FIFO, symlink or special file is never opened for reading.
 * Reopen only the already verified Linux descriptor via procfs. */
static int pin_existing_mode(atlas_vfat_exchange *v,const char *name,struct stat *info,int noatime){
    int pin=openat(v->fd,name,O_PATH|O_CLOEXEC|O_NOFOLLOW);
    if(pin<0)return -1;
    struct stat a,b;int fd=-1,err=ESTALE;
    if(!fstat(pin,&a)&&safe_file(v,&a)){
        char path[64];int n=snprintf(path,sizeof path,"/proc/self/fd/%d",pin);
        if(n>0&&(size_t)n<sizeof path){
            fd=open(path,O_RDONLY|O_NONBLOCK|O_CLOEXEC|(noatime?O_NOATIME:0));
            if(fd<0)err=errno;
            else if(fstat(fd,&b)||!safe_file(v,&b)||!unchanged(&a,&b)){close(fd);fd=-1;}
            else *info=b;
        }
    }
    close(pin);if(fd<0)errno=err;return fd;
}
static int pin_existing(atlas_vfat_exchange *v,const char *name,struct stat *info){
    return pin_existing_mode(v,name,info,0);
}
static int row_cmp(const void *a,const void *b){
    return strcmp(((const struct row *)a)->e.name,((const struct row *)b)->e.name);
}
static result scan_mode(atlas_vfat_exchange *v,struct listing *list,int recovery){
    list->n=0;result z=gate(v,AVX_SCAN);if(z.code)return z;
    /* openat(".") gets an independent open-file description and offset. */
    int fd=openat(v->fd,".",O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW|(recovery?O_NOATIME:0));
    if(fd<0)return io(errno,AVX_SCAN);
    DIR *dir=fdopendir(fd);if(!dir){int e=errno;close(fd);return io(e,AVX_SCAN);}
    for(;;){
        errno=0;struct dirent *d=readdir(dir);
        if(!d){if(errno)z=io(errno,AVX_SCAN);break;}
        if(!strcmp(d->d_name,".")||!strcmp(d->d_name,".."))continue;
        char name[13];
        if(!canonical(d->d_name,name)){z=r(AVX_UNSUPPORTED,0,AVX_SCAN);break;}
        if(!recovery){
            if(!strcmp(name,TEMP_NAME)){v->stopped=1;z=r(AVX_RECOVERY,0,AVX_SCAN);break;}
            if(!strcmp(name,BACKUP_NAME)){v->stopped=1;z=r(AVX_RECOVERY,0,AVX_SCAN);break;}
        }
        if(list->n==AVX_MAX_FILES){z=r(AVX_LIMIT,0,AVX_SCAN);break;}
        struct row *row=&list->row[list->n];memset(row,0,sizeof *row);
        if(fstatat(v->fd,d->d_name,&row->st,AT_SYMLINK_NOFOLLOW)){z=io(errno,AVX_SCAN);break;}
        if(!safe_file(v,&row->st)){z=r(AVX_UNSUPPORTED,0,AVX_SCAN);break;}
        memcpy(row->actual,d->d_name,strlen(d->d_name)+1);
        memcpy(row->e.name,name,strlen(name)+1);
        row->e.size=(uint32_t)row->st.st_size;list->n++;
    }
    closedir(dir);
    if(z.code)return z;
    qsort(list->row,list->n,sizeof list->row[0],row_cmp);
    for(size_t i=1;i<list->n;i++)if(!strcmp(list->row[i-1].e.name,list->row[i].e.name))return r(AVX_UNSUPPORTED,0,AVX_SCAN);
    return gate(v,AVX_SCAN);
}
static result scan(atlas_vfat_exchange *v,struct listing *list){return scan_mode(v,list,0);}
static struct row *find(struct listing *list,const char *name){
    for(size_t i=0;i<list->n;i++)if(!strcmp(list->row[i].e.name,name))return &list->row[i];
    return NULL;
}
result atlas_vfat_exchange_open_guarded(int root,atlas_vfat_exchange_guard_fn guard,void *ctx,atlas_vfat_exchange **out){
    if(!out)return r(AVX_INVALID,EINVAL,AVX_VALIDATE);
    *out=NULL;if(root<0||!guard)return r(AVX_INVALID,EINVAL,AVX_VALIDATE);
    atlas_vfat_exchange *v=calloc(1,sizeof *v);if(!v)return io(ENOMEM,AVX_VALIDATE);
    v->fd=fcntl(root,F_DUPFD_CLOEXEC,3);
    if(v->fd<0){int e=errno;free(v);return io(e,AVX_VALIDATE);}
    v->guard=guard;v->ctx=ctx;
    struct stat s;
    result z=gate(v,AVX_VALIDATE);
    if(!z.code){
        if(fstat(v->fd,&s)||!S_ISDIR(s.st_mode))z=r(AVX_INVALID,EINVAL,AVX_VALIDATE);
        else{v->dev=s.st_dev;struct listing list;z=scan(v,&list);}
    }
    if(z.code){atlas_vfat_exchange_close(v);return z;}
    *out=v;return z;
}
result atlas_vfat_exchange_open(atlas_vfat_mount *mount,atlas_vfat_exchange **out){
    if(!out)return r(AVX_INVALID,EINVAL,AVX_VALIDATE);
    *out=NULL;
    int m=atlas_vfat_mount_check(mount);
    if(m!=AVM_OK)return r(m==AVM_READONLY?AVX_READONLY:AVX_LOST,ESTALE,AVX_VALIDATE);
    int fd=atlas_vfat_mount_dup_fd(mount);if(fd<0)return r(AVX_LOST,errno,AVX_VALIDATE);
    result z=atlas_vfat_exchange_open_guarded(fd,atlas_vfat_mount_guard,mount,out);
    close(fd);return z;
}
result atlas_vfat_exchange_list(atlas_vfat_exchange *v,entry *out,size_t cap,size_t *count){
    if(!count)return r(AVX_INVALID,EINVAL,AVX_VALIDATE);
    *count=0;if(!out&&cap)return r(AVX_INVALID,EINVAL,AVX_VALIDATE);
    struct listing list;result z=scan(v,&list);if(z.code)return z;
    if(list.n>cap)return r(AVX_LIMIT,0,AVX_SCAN);
    for(size_t i=0;i<list.n;i++)out[i]=list.row[i].e;
    *count=list.n;return z;
}
static result read_exact(atlas_vfat_exchange *v,int fd,unsigned char *out,size_t n,int phase){
    size_t at=0;unsigned interrupted=0;
    while(at<n){
        result z=gate(v,phase);if(z.code)return z;
        size_t want=n-at;if(want>CHUNK)want=CHUNK;
        ssize_t got=pread(fd,out+at,want,(off_t)at);
        if(got<0&&errno==EINTR&&interrupted++<7)continue;
        if(got<=0)return io(got<0?errno:EIO,phase);
        interrupted=0;at+=(size_t)got;
    }
    return gate(v,phase);
}
result atlas_vfat_exchange_read(atlas_vfat_exchange *v,const char *name,void *output,size_t cap,size_t *count){
    if(!count)return r(AVX_INVALID,EINVAL,AVX_VALIDATE);
    *count=0;char key[13];if(!guest_name(name,key)||(!output&&cap))return r(AVX_INVALID,EINVAL,AVX_VALIDATE);
    struct listing list;result z=scan(v,&list);if(z.code)return z;
    struct row *row=find(&list,key);if(!row)return r(AVX_NOT_FOUND,ENOENT,AVX_SCAN);
    size_t n=row->e.size;if(n>cap)return r(AVX_LIMIT,0,AVX_READ);
    unsigned char *buf=malloc(n?n:1);if(!buf)return io(ENOMEM,AVX_READ);
    z=gate(v,AVX_READ);int fd=-1;
    struct stat start,end,named;
    if(!z.code){
        fd=pin_existing(v,row->actual,&start);
        if(fd<0)z=io(errno,AVX_READ);
        else if(!unchanged(&row->st,&start))z=r(AVX_IO,ESTALE,AVX_READ);
    }
    if(!z.code)z=read_exact(v,fd,buf,n,AVX_READ);
    if(!z.code&&(fstat(fd,&end)||fstatat(v->fd,row->actual,&named,AT_SYMLINK_NOFOLLOW)||
        !safe_file(v,&end)||!safe_file(v,&named)||!unchanged(&start,&end)||!unchanged(&start,&named)))z=r(AVX_IO,ESTALE,AVX_READ);
    if(fd>=0)close(fd);
    if(!z.code)z=gate(v,AVX_READ);
    if(!z.code){if(n)memcpy(output,buf,n);*count=n;}
    free(buf);return z;
}
static result write_exact(atlas_vfat_exchange *v,int fd,const unsigned char *data,size_t n){
    size_t at=0;unsigned interrupted=0;
    while(at<n){
        result z=gate(v,AVX_STAGE);if(z.code)return z;
        size_t want=n-at;if(want>CHUNK)want=CHUNK;
        ssize_t got=write(fd,data+at,want);
        if(got<0&&errno==EINTR&&interrupted++<7)continue;
        if(got<=0)return io(got<0?errno:EIO,AVX_STAGE);
        interrupted=0;at+=(size_t)got;
    }
    return gate(v,AVX_STAGE);
}
static result verify_named(atlas_vfat_exchange *v,const char *name,const struct stat *expected,const unsigned char *data,size_t n,int phase){
    result z=gate(v,phase);if(z.code)return z;
    struct stat before,after,named;
    int fd=pin_existing(v,name,&before);
    if(fd<0)return io(errno,phase);
    if(!same_inode(expected,&before)||(uint64_t)before.st_size!=n)
        z=r(AVX_IO,ESTALE,phase);
    unsigned char *buf=NULL;
    if(!z.code){buf=malloc(n?n:1);if(!buf)z=io(ENOMEM,phase);}
    if(!z.code)z=read_exact(v,fd,buf,n,phase);
    if(!z.code&&((n&&memcmp(buf,data,n))||fstat(fd,&after)||fstatat(v->fd,name,&named,AT_SYMLINK_NOFOLLOW)||
        !safe_file(v,&after)||!safe_file(v,&named)||!unchanged(&before,&after)||!unchanged(&before,&named)))z=r(AVX_IO,EIO,phase);
    free(buf);close(fd);
    if(!z.code)z=gate(v,phase);
    return z;
}
static result stop_unknown(atlas_vfat_exchange *v,result why){
    v->stopped=1;return r(AVX_UNKNOWN,why.error,why.phase);
}
/* Only clean our own exact staged inode while admission still holds. No
 * automatic cleanup of a preexisting/suspicious artifact or lost mount. */
static result cleanup(atlas_vfat_exchange *v,const struct stat *st,result why){
    result z=gate(v,AVX_STAGE);
    struct stat named;
    if(z.code||!st||fstatat(v->fd,TEMP_NAME,&named,AT_SYMLINK_NOFOLLOW)||!safe_file(v,&named)||
       !same_inode(st,&named)||unlinkat(v->fd,TEMP_NAME,0)||fsync(v->fd)||syncfs(v->fd)||gate(v,AVX_STAGE).code){
        v->stopped=1;return r(AVX_RECOVERY,why.error,why.phase);
    }
    return why;
}
result atlas_vfat_exchange_create(atlas_vfat_exchange *v,const char *name,const void *data,size_t n){
    char key[13];if(!guest_name(name,key)||(!data&&n))return r(AVX_INVALID,EINVAL,AVX_VALIDATE);
    if(n>AVX_MAX_FILE)return r(AVX_LIMIT,0,AVX_VALIDATE);
    struct listing list;result z=scan(v,&list);if(z.code)return z;
    if(find(&list,key))return r(AVX_EXISTS,EEXIST,AVX_SCAN);
    if(list.n==AVX_MAX_FILES)return r(AVX_LIMIT,0,AVX_SCAN);
    z=gate(v,AVX_STAGE);if(z.code)return z;
    int fd=openat(v->fd,TEMP_NAME,O_RDWR|O_CREAT|O_EXCL|O_CLOEXEC|O_NOFOLLOW,0600);
    if(fd<0){
        if(errno==EEXIST){v->stopped=1;return r(AVX_RECOVERY,EEXIST,AVX_STAGE);}
        return io(errno,AVX_STAGE);
    }
    struct stat st;int have_st=fstat(fd,&st)==0&&safe_file(v,&st);
    if(!have_st)z=r(AVX_IO,ESTALE,AVX_STAGE);
    if(!z.code)z=write_exact(v,fd,data,n);
    if(!z.code)z=gate(v,AVX_FLUSH);
    if(!z.code&&fsync(fd))z=io(errno,AVX_FLUSH);
    if(!z.code)z=verify_named(v,TEMP_NAME,&st,data,n,AVX_READBACK);
    if(!z.code)z=gate(v,AVX_PUBLISH);
    struct stat named;
    if(!z.code&&(fstatat(v->fd,TEMP_NAME,&named,AT_SYMLINK_NOFOLLOW)||!safe_file(v,&named)||!same_inode(&st,&named)))
        z=r(AVX_IO,ESTALE,AVX_PUBLISH);
    if(z.code){result clean=cleanup(v,have_st?&st:NULL,z);close(fd);return clean;}
    /* Keep the originally opened inode pinned through publication and
     * independent reopen. In particular FAT's inode mapping can depend
     * on directory-entry position when no open reference survives. */
    /* Never use plain rename: even a racing target must survive intact. */
#ifdef SYS_renameat2
    if(syscall(SYS_renameat2,v->fd,TEMP_NAME,v->fd,key,RENAME_NOREPLACE)){
        int e=errno;
        if(e==EEXIST){result clean=cleanup(v,&st,r(AVX_EXISTS,e,AVX_PUBLISH));close(fd);return clean;}
        if(e==ENOSYS||e==EINVAL||e==EOPNOTSUPP){result clean=cleanup(v,&st,r(AVX_UNSUPPORTED,e,AVX_PUBLISH));close(fd);return clean;}
        close(fd);return stop_unknown(v,io(e,AVX_PUBLISH));
    }
#else
    result clean=cleanup(v,&st,r(AVX_UNSUPPORTED,ENOSYS,AVX_PUBLISH));close(fd);return clean;
#endif
    z=gate(v,AVX_FINAL);
    if(!z.code&&fsync(v->fd))z=io(errno,AVX_FINAL);
    if(!z.code)z=gate(v,AVX_FINAL);
    if(!z.code&&syncfs(v->fd))z=io(errno,AVX_FINAL);
    if(!z.code)z=verify_named(v,key,&st,data,n,AVX_FINAL);
    if(close(fd)&&!z.code)z=io(errno,AVX_FINAL);
    if(!z.code)z=gate(v,AVX_FINAL);
    if(z.code)return stop_unknown(v,z);
    return z;
}
/* The pinned Linux vfat driver rejects RENAME_EXCHANGE. Never use a
 * destructive plain rename, and never retry an uncertain operation. */
static int move_new(atlas_vfat_exchange *v,const char *from,const char *to){
#ifdef SYS_renameat2
    return (int)syscall(SYS_renameat2,v->fd,from,v->fd,to,RENAME_NOREPLACE);
#else
    (void)v;(void)from;(void)to;errno=ENOSYS;return -1;
#endif
}
static result absent_named(atlas_vfat_exchange *v,const char *name,int phase){
    result z=gate(v,phase);if(z.code)return z;
    struct stat s;
    if(!fstatat(v->fd,name,&s,AT_SYMLINK_NOFOLLOW))return r(AVX_EXISTS,EEXIST,phase);
    return errno==ENOENT?r(AVX_OK,0,phase):io(errno,phase);
}
static result exact_named_inode(atlas_vfat_exchange *v,const char *name,const struct stat *st,size_t n,int phase){
    result z=gate(v,phase);if(z.code)return z;
    struct stat named;
    if(fstatat(v->fd,name,&named,AT_SYMLINK_NOFOLLOW)||!safe_file(v,&named)||
       !same_inode(st,&named)||(uint64_t)named.st_size!=n)return r(AVX_IO,ESTALE,phase);
    return r(AVX_OK,0,phase);
}
static result sync_directory(atlas_vfat_exchange *v,int phase){
    result z=gate(v,phase);if(z.code)return z;
    if(fsync(v->fd))return io(errno,phase);
    z=gate(v,phase);if(z.code)return z;
    if(syncfs(v->fd))return io(errno,phase);
    return gate(v,phase);
}
/* Verify the original pinned descriptor and the current named entry before
 * the first move. Distinguish stale expected bytes from I/O failures. */
static result expected_old(atlas_vfat_exchange *v,int fd,const char *name,const struct stat *st,
    const unsigned char *data,size_t n,int phase){
    result z=gate(v,phase);if(z.code)return z;
    struct stat a,b,named;
    if(fstat(fd,&a)||!safe_file(v,&a)||!unchanged(st,&a)||
       fstatat(v->fd,name,&named,AT_SYMLINK_NOFOLLOW)||!safe_file(v,&named)||!unchanged(st,&named))
        return r(AVX_IO,ESTALE,phase);
    if((uint64_t)a.st_size!=n)return r(AVX_VERIFY,0,phase);
    unsigned char *buf=malloc(n?n:1);if(!buf)return io(ENOMEM,phase);
    z=read_exact(v,fd,buf,n,phase);
    if(!z.code&&(fstat(fd,&b)||!safe_file(v,&b)||!unchanged(&a,&b)||
       fstatat(v->fd,name,&named,AT_SYMLINK_NOFOLLOW)||!safe_file(v,&named)||!unchanged(&a,&named)))
        z=r(AVX_IO,ESTALE,phase);
    if(!z.code&&n&&memcmp(buf,data,n))z=r(AVX_VERIFY,0,phase);
    free(buf);
    if(!z.code)z=gate(v,phase);
    return z;
}
result atlas_vfat_exchange_replace(atlas_vfat_exchange *v,const char *name,
    const void *old_data,size_t old_n,const void *new_data,size_t new_n){
    char key[13];
    if(!guest_name(name,key)||(!old_data&&old_n)||(!new_data&&new_n))return r(AVX_INVALID,EINVAL,AVX_VALIDATE);
    if(old_n>AVX_MAX_FILE||new_n>AVX_MAX_FILE)return r(AVX_LIMIT,0,AVX_VALIDATE);
    struct listing list;result z=scan(v,&list);if(z.code)return z;
    struct row *row=find(&list,key);if(!row)return r(AVX_NOT_FOUND,ENOENT,AVX_SCAN);
    /* Use the exact observed spelling, not a second potentially distinct
     * case-insensitive alias. Replacement needs two extra directory states. */
    if(list.n==AVX_MAX_FILES)return r(AVX_LIMIT,0,AVX_SCAN);
    struct stat oldst,newst;
    z=gate(v,AVX_READ);if(z.code)return z;
    int oldfd=pin_existing(v,row->actual,&oldst);
    if(oldfd<0)return io(errno,AVX_READ);
    if(!unchanged(&row->st,&oldst))z=r(AVX_IO,ESTALE,AVX_READ);
    if(!z.code)z=expected_old(v,oldfd,row->actual,&oldst,old_data,old_n,AVX_READ);
    if(!z.code)z=gate(v,AVX_STAGE);
    if(z.code){close(oldfd);return z;}
    int newfd=openat(v->fd,TEMP_NAME,O_RDWR|O_CREAT|O_EXCL|O_CLOEXEC|O_NOFOLLOW,0600);
    if(newfd<0){
        int e=errno;close(oldfd);
        if(e==EEXIST){v->stopped=1;return r(AVX_RECOVERY,e,AVX_STAGE);}
        return io(e,AVX_STAGE);
    }
    int have_new=fstat(newfd,&newst)==0&&safe_file(v,&newst);
    if(!have_new)z=r(AVX_IO,ESTALE,AVX_STAGE);
    if(!z.code)z=write_exact(v,newfd,new_data,new_n);
    if(!z.code)z=gate(v,AVX_FLUSH);
    if(!z.code&&fsync(newfd))z=io(errno,AVX_FLUSH);
    if(!z.code)z=verify_named(v,TEMP_NAME,&newst,new_data,new_n,AVX_READBACK);
    if(!z.code)z=expected_old(v,oldfd,row->actual,&oldst,old_data,old_n,AVX_BACKUP);
    if(!z.code)z=exact_named_inode(v,TEMP_NAME,&newst,new_n,AVX_BACKUP);
    if(!z.code)z=absent_named(v,BACKUP_NAME,AVX_BACKUP);
    if(z.code){
        result clean;
        if(z.code==AVX_EXISTS){v->stopped=1;clean=r(AVX_RECOVERY,z.error,z.phase);}
        else clean=cleanup(v,have_new?&newst:NULL,z);
        close(newfd);close(oldfd);return clean;
    }
    /* First move preserves original bytes while neither overwriting a
     * competing backup nor claiming power-loss atomicity. */
    if(move_new(v,row->actual,BACKUP_NAME)){
        int e=errno;
        if(e==ENOSYS||e==EINVAL||e==EOPNOTSUPP){
            result clean=cleanup(v,&newst,r(AVX_UNSUPPORTED,e,AVX_BACKUP));
            close(newfd);close(oldfd);return clean;
        }
        close(newfd);close(oldfd);
        if(e==EEXIST){v->stopped=1;return r(AVX_RECOVERY,e,AVX_BACKUP);}
        return stop_unknown(v,io(e,AVX_BACKUP));
    }
    /* From here on a rename may already have changed the directory.
     * No automatic repair, deletion, retry or rollback on uncertainty. */
    z=sync_directory(v,AVX_BACKUP);
    if(!z.code)z=verify_named(v,BACKUP_NAME,&oldst,old_data,old_n,AVX_BACKUP);
    if(!z.code)z=absent_named(v,row->actual,AVX_PUBLISH);
    if(!z.code)z=exact_named_inode(v,TEMP_NAME,&newst,new_n,AVX_PUBLISH);
    if(!z.code&&move_new(v,TEMP_NAME,row->actual))z=io(errno,AVX_PUBLISH);
    if(!z.code)z=sync_directory(v,AVX_FINAL);
    if(!z.code)z=verify_named(v,row->actual,&newst,new_data,new_n,AVX_FINAL);
    if(!z.code)z=verify_named(v,BACKUP_NAME,&oldst,old_data,old_n,AVX_FINAL);
    /* Delete only the exact old inode after the new named file has
     * already been flushed and independently reopened/read back. */
    if(!z.code)z=exact_named_inode(v,row->actual,&newst,new_n,AVX_RETIRE);
    if(!z.code)z=exact_named_inode(v,BACKUP_NAME,&oldst,old_n,AVX_RETIRE);
    if(!z.code&&unlinkat(v->fd,BACKUP_NAME,0))z=io(errno,AVX_RETIRE);
    if(!z.code)z=sync_directory(v,AVX_RETIRE);
    if(!z.code)z=verify_named(v,row->actual,&newst,new_data,new_n,AVX_RETIRE);
    if(!z.code)z=absent_named(v,BACKUP_NAME,AVX_RETIRE);
    if(close(newfd)&&!z.code)z=io(errno,AVX_RETIRE);
    if(close(oldfd)&&!z.code)z=io(errno,AVX_RETIRE);
    if(!z.code)z=gate(v,AVX_RETIRE);
    if(z.code)return stop_unknown(v,z);
    return z;
}
/* Privileged composition only: never replace or bypass the base guard. */
result atlas_vfat_exchange_observe_extra(atlas_vfat_exchange *v,int separate_root,
    atlas_vfat_exchange_guard_fn extra,void *context){
    if(!v||!extra||separate_root<0)return r(AVX_INVALID,EINVAL,AVX_VALIDATE);
    result z=gate(v,AVX_VALIDATE);if(z.code)return z;
    struct stat root,other;
    if(fstat(v->fd,&root)||fstat(separate_root,&other)||same_inode(&root,&other))return r(AVX_INVALID,EINVAL,AVX_VALIDATE);
    int e=extra(context,v->fd);
    if(e){v->stopped=1;return r(AVX_LOST,e,AVX_VALIDATE);}
    return gate(v,AVX_VALIDATE);
}
struct extra_guard {atlas_vfat_exchange_guard_fn base,extra;void *base_ctx,*extra_ctx;};
static int guarded_extra(void *context,int fd){
    struct extra_guard *g=context;int e=g->base(g->base_ctx,fd);
    return e?e:g->extra(g->extra_ctx,fd);
}
result atlas_vfat_exchange_replace_extra(atlas_vfat_exchange *v,const char *name,const void *old,size_t old_n,
    const void *new_data,size_t new_n,atlas_vfat_exchange_guard_fn extra,void *context){
    if(!v||!extra)return r(AVX_INVALID,EINVAL,AVX_VALIDATE);
    struct extra_guard g={v->guard,extra,v->ctx,context};
    atlas_vfat_exchange bound=*v;bound.guard=guarded_extra;bound.ctx=&g;
    result z=atlas_vfat_exchange_replace(&bound,name,old,old_n,new_data,new_n);
    if(bound.stopped)v->stopped=1;
    return z;
}
result atlas_vfat_exchange_create_extra(atlas_vfat_exchange *v,const char *name,const void *data,size_t n,
    atlas_vfat_exchange_guard_fn extra,void *context){
    if(!v||!extra)return r(AVX_INVALID,EINVAL,AVX_VALIDATE);
    struct extra_guard g={v->guard,extra,v->ctx,context};
    atlas_vfat_exchange bound=*v;bound.guard=guarded_extra;bound.ctx=&g;
    result z=atlas_vfat_exchange_create(&bound,name,data,n);
    if(bound.stopped)v->stopped=1;
    return z;
}
/* Recovery inspection deliberately allows reserved artifacts in a
 * separate read-only snapshot, never a normal writable exchange session.
 * O_NOATIME is mandatory; refusal is safer than a metadata side effect. */
static result observe_recovery_file(atlas_vfat_exchange *v,struct row *row,
    atlas_vfat_recovery_match_fn match,const void *expect,
    struct atlas_vfat_recovery_file *out){
    if(!row)return r(AVX_OK,0,AVX_READ);
    result z=gate(v,AVX_READ);if(z.code)return z;
    struct stat start,end,named;
    int fd=pin_existing_mode(v,row->actual,&start,1);
    if(fd<0)return io(errno,AVX_READ);
    if(!unchanged(&row->st,&start))z=r(AVX_IO,ESTALE,AVX_READ);
    size_t n=row->e.size;
    unsigned char *buf=NULL;
    if(!z.code){buf=malloc(n?n:1);if(!buf)z=io(ENOMEM,AVX_READ);}
    if(!z.code)z=read_exact(v,fd,buf,n,AVX_READ);
    if(!z.code&&(fstat(fd,&end)||!safe_file(v,&end)||!unchanged(&start,&end)||
       fstatat(v->fd,row->actual,&named,AT_SYMLINK_NOFOLLOW)||!safe_file(v,&named)||!unchanged(&start,&named)))
        z=r(AVX_IO,ESTALE,AVX_READ);
    if(!z.code)z=gate(v,AVX_READ);
    if(!z.code){
        out->present=1;out->size=(uint32_t)n;
        int e=match(buf,n,expect,&out->match);
        if(e)z=io(e,AVX_READBACK);
    }
    free(buf);
    if(close(fd)&&!z.code)z=io(errno,AVX_READ);
    return z;
}
static int same_listing(const struct listing *a,const struct listing *b){
    if(a->n!=b->n)return 0;
    for(size_t i=0;i<a->n;i++)if(strcmp(a->row[i].actual,b->row[i].actual)||
        strcmp(a->row[i].e.name,b->row[i].e.name)||!unchanged(&a->row[i].st,&b->row[i].st))return 0;
    return 1;
}
static uint32_t recovery_state(const struct atlas_vfat_recovery_report *o){
    const struct atlas_vfat_recovery_file *t=&o->target,*s=&o->stage,*b=&o->backup;
    if(t->present&&!s->present&&!b->present){
        if(t->match==(AVXR_MATCH_OLD|AVXR_MATCH_NEW))return AVXR_CONTENT_EQUIVALENT;
        if(t->match&AVXR_MATCH_OLD)return AVXR_OLD_ONLY;
        if(t->match&AVXR_MATCH_NEW)return AVXR_NEW_ONLY;
    }
    if(t->present&&(t->match&AVXR_MATCH_OLD)&&s->present&&(s->match&AVXR_MATCH_NEW)&&!b->present)return AVXR_NEW_STAGED;
    if(!t->present&&s->present&&(s->match&AVXR_MATCH_NEW)&&b->present&&(b->match&AVXR_MATCH_OLD))return AVXR_OLD_BACKUP;
    if(t->present&&(t->match&AVXR_MATCH_NEW)&&!s->present&&b->present&&(b->match&AVXR_MATCH_OLD))return AVXR_NEW_WITH_BACKUP;
    return AVXR_UNRECOGNIZED;
}
result atlas_vfat_recovery_observe_guarded(int root,atlas_vfat_exchange_guard_fn guard,void *ctx,
    const char *name,atlas_vfat_recovery_match_fn match,const void *expect,
    struct atlas_vfat_recovery_report *out){
    if(!out)return r(AVX_INVALID,EINVAL,AVX_VALIDATE);
    memset(out,0,sizeof *out);
    char key[13];
    if(root<0||!guard||!guest_name(name,key)||!match||!expect)return r(AVX_INVALID,EINVAL,AVX_VALIDATE);
    atlas_vfat_exchange v={.fd=fcntl(root,F_DUPFD_CLOEXEC,3),.guard=guard,.ctx=ctx};
    if(v.fd<0)return io(errno,AVX_VALIDATE);
    result z=gate(&v,AVX_VALIDATE);struct stat st;
    if(!z.code){
        if(fstat(v.fd,&st)||!S_ISDIR(st.st_mode))z=r(AVX_INVALID,EINVAL,AVX_VALIDATE);
        else v.dev=st.st_dev;
    }
    struct listing before,after;
    struct atlas_vfat_recovery_report report={0};
    if(!z.code)z=scan_mode(&v,&before,1);
    if(!z.code)z=observe_recovery_file(&v,find(&before,key),match,expect,&report.target);
    if(!z.code)z=observe_recovery_file(&v,find(&before,TEMP_NAME),match,expect,&report.stage);
    if(!z.code)z=observe_recovery_file(&v,find(&before,BACKUP_NAME),match,expect,&report.backup);
    if(!z.code)z=scan_mode(&v,&after,1);
    if(!z.code&&!same_listing(&before,&after))z=r(AVX_IO,ESTALE,AVX_SCAN);
    if(!z.code)z=gate(&v,AVX_READ);
    if(close(v.fd)&&!z.code)z=io(errno,AVX_READ);
    if(!z.code){report.state=recovery_state(&report);*out=report;}
    return z;
}
struct byte_expectation { const void *old,*new_data;size_t old_n,new_n; };
static int byte_match(const void *buf,size_t n,const void *ctx,uint32_t *match){
    const struct byte_expectation *e=ctx;
    const void *old=e->old,*new_data=e->new_data;
    size_t old_n=e->old_n,new_n=e->new_n;
    if(n==old_n&&(!n||!memcmp(buf,old,n)))*match|=AVXR_MATCH_OLD;
    if(n==new_n&&(!n||!memcmp(buf,new_data,n)))*match|=AVXR_MATCH_NEW;
    return 0;
}
result atlas_vfat_recovery_inspect_guarded(int root,atlas_vfat_exchange_guard_fn guard,void *ctx,
    const char *name,const void *old,size_t old_n,const void *new_data,size_t new_n,
    struct atlas_vfat_recovery_report *out){
    if(!out)return r(AVX_INVALID,EINVAL,AVX_VALIDATE);
    memset(out,0,sizeof *out);
    char key[13];
    if(root<0||!guard||!guest_name(name,key)||(!old&&old_n)||(!new_data&&new_n))return r(AVX_INVALID,EINVAL,AVX_VALIDATE);
    if(old_n>AVX_MAX_FILE||new_n>AVX_MAX_FILE)return r(AVX_LIMIT,0,AVX_VALIDATE);
    struct byte_expectation e={old,new_data,old_n,new_n};
    return atlas_vfat_recovery_observe_guarded(root,guard,ctx,name,byte_match,&e,out);
}
result atlas_vfat_recovery_inspect(atlas_vfat_mount *mount,const char *name,
    const void *old,size_t old_n,const void *new_data,size_t new_n,
    struct atlas_vfat_recovery_report *out){
    if(!out)return r(AVX_INVALID,EINVAL,AVX_VALIDATE);
    memset(out,0,sizeof *out);
    int m=atlas_vfat_mount_check(mount);
    if(m!=AVM_OK)return r(m==AVM_READONLY?AVX_READONLY:AVX_LOST,ESTALE,AVX_VALIDATE);
    int fd=atlas_vfat_mount_dup_fd(mount);if(fd<0)return r(AVX_LOST,errno,AVX_VALIDATE);
    result z=atlas_vfat_recovery_inspect_guarded(fd,atlas_vfat_mount_guard,mount,name,old,old_n,new_data,new_n,out);
    close(fd);return z;
}
result atlas_vfat_exchange_prepare_eject(atlas_vfat_exchange *v){
    struct listing list;result z=scan(v,&list);if(z.code)return z;
    z=gate(v,AVX_EJECT);if(z.code)return z;
    if(fsync(v->fd)||syncfs(v->fd))return stop_unknown(v,io(errno,AVX_EJECT));
    z=gate(v,AVX_EJECT);if(z.code)return stop_unknown(v,z);
    if(close(v->fd)){v->fd=-1;return stop_unknown(v,io(errno,AVX_EJECT));}
    v->fd=-1;v->stopped=1;return z;
}
int atlas_vfat_exchange_matches_mount(atlas_vfat_exchange *v,atlas_vfat_mount *m){
    return v&&m&&v->fd>=0&&!v->stopped&&v->guard==atlas_vfat_mount_guard&&v->ctx==m;
}
void atlas_vfat_exchange_close(atlas_vfat_exchange *v){
    if(v){if(v->fd>=0)close(v->fd);free(v);}
}
const char *atlas_vfat_exchange_description(int code){
    switch(code){
        case AVX_OK:return "Operation verified";
        case AVX_INVALID:return "Invalid conservative 8.3 name or argument";
        case AVX_LOST:return "Original mount admission lost; start a new authorized session";
        case AVX_UNSUPPORTED:return "Unsupported directory entry or safe publication unavailable";
        case AVX_NOT_FOUND:return "File not found";
        case AVX_EXISTS:return "Target exists; original file not replaced";
        case AVX_READONLY:return "Exchange volume is read-only";
        case AVX_IO:return "File access, synchronization or readback failed";
        case AVX_LIMIT:return "Exchange size, file-count or output capacity exceeded";
        case AVX_UNKNOWN:return "Publication or flush outcome unverified; stop and inspect, do not retry";
        case AVX_RECOVERY:return "Staged or backup artifact retained or cleanup unverified; stop and inspect, do not retry";
        case AVX_NO_SPACE:return "Exchange volume has insufficient free space";
        case AVX_VERIFY:return "File content or digest does not match the independently expected bytes";
        case AVX_BUSY:return "Unresolved or active file service; verified drain required before release";
        default:return "Unknown exchange error";
    }
}
