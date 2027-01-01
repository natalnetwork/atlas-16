#define _GNU_SOURCE
#include "atlas_internal_journal_scope.h"
#include "atlas_internal_ext4_mountinfo.h"
#include "atlas_vfat_retained_status_internal.h"
#include <errno.h>
#include <fcntl.h>
#include <linux/magic.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/statfs.h>
#include <unistd.h>
#define ROOT "/run/atlas16/internal"
#define JOURNAL ROOT "/atlas16/journal/vfat-intent"
#define TABLE_MAX (2u*1024u*1024u)
struct atlas_internal_journal_scope {
    atlas_mount_witness *root,*journal;
    int rootfd,journalfd,lost;
    uint64_t id;
    uint32_t major,minor;
};
static int dir_ok(int fd,struct stat *s){
    struct statfs fs;
    return fd>=0&&!fstat(fd,s)&&S_ISDIR(s->st_mode)&&s->st_uid==0&&s->st_gid==0&&
        (s->st_mode&07777)==0700&&!fstatfs(fd,&fs)&&(unsigned long)fs.f_type==EXT4_SUPER_MAGIC;
}
static int table_ok(atlas_internal_journal_scope *s){
    char *buf=malloc(TABLE_MAX+1u);if(!buf)return 0;
    int fd=open("/proc/self/mountinfo",O_RDONLY|O_CLOEXEC|O_NONBLOCK);
    int ok=0;size_t n=0;unsigned interrupted=0;
    if(fd>=0){while(n<TABLE_MAX+1u){
        ssize_t r=read(fd,buf+n,TABLE_MAX+1u-n);
        if(r<0&&errno==EINTR&&++interrupted<16)continue;
        if(r<0)break;
        if(!r){ok=atlas_internal_ext4_mountinfo_check(buf,n,s->id,s->major,s->minor)==AVR_PRESENT;break;}
        n+=(size_t)r;interrupted=0;
    }if(close(fd))ok=0;}
    free(buf);return ok;
}
int atlas_internal_journal_scope_check(atlas_internal_journal_scope *s){
    if(!s)return AVI_INTENT_INVALID;
    if(s->lost)return AVI_INTENT_LOST;
    struct stat r,j;int ok=geteuid()==0&&dir_ok(s->rootfd,&r)&&dir_ok(s->journalfd,&j)&&
        r.st_ino==2&&r.st_dev==j.st_dev&&
        !atlas_mount_witness_guard_scope(s->root,s->rootfd,s->id,s->major,s->minor)&&
        !atlas_mount_witness_guard_scope(s->journal,s->journalfd,s->id,s->major,s->minor)&&table_ok(s)&&
        !atlas_mount_witness_guard_scope(s->root,s->rootfd,s->id,s->major,s->minor)&&
        !atlas_mount_witness_guard_scope(s->journal,s->journalfd,s->id,s->major,s->minor);
    if(!ok){s->lost=1;return AVI_INTENT_LOST;}
    return AVI_INTENT_OK;
}
void atlas_internal_journal_scope_close(atlas_internal_journal_scope *s){
    if(!s)return;
    if(s->rootfd>=0)close(s->rootfd);
    if(s->journalfd>=0)close(s->journalfd);
    atlas_mount_witness_close(s->root);atlas_mount_witness_close(s->journal);
    free(s);
}
int atlas_internal_journal_scope_open(uint64_t id,uint32_t major,uint32_t minor,atlas_internal_journal_scope **out){
    if(!out)return AVI_INTENT_INVALID;
    *out=NULL;if(!id||!major||geteuid()!=0)return AVI_INTENT_INVALID;
    atlas_internal_journal_scope *s=calloc(1,sizeof *s);if(!s)return AVI_INTENT_IO;
    s->rootfd=s->journalfd=-1;s->id=id;s->major=major;s->minor=minor;
    if(atlas_mount_witness_open(ROOT,&s->root)!=AMW_OK||atlas_mount_witness_open(JOURNAL,&s->journal)!=AMW_OK)goto fail;
    s->rootfd=atlas_mount_witness_dup_fd(s->root);s->journalfd=atlas_mount_witness_dup_fd(s->journal);
    if(atlas_internal_journal_scope_check(s)!=AVI_INTENT_OK)goto fail;
    *out=s;return AVI_INTENT_OK;
fail:atlas_internal_journal_scope_close(s);return AVI_INTENT_LOST;
}
static int journal_guard(void *context,int fd){
    atlas_internal_journal_scope *s=context;
    if(atlas_internal_journal_scope_check(s)!=AVI_INTENT_OK)return ESTALE;
    if(atlas_mount_witness_guard_scope(s->journal,fd,s->id,s->major,s->minor)){s->lost=1;return ESTALE;}
    return 0;
}
int atlas_internal_journal_scope_status(atlas_internal_journal_scope *s,struct atlas_vfat_retained_status *out){
    return atlas_vfat_retained_status_observe_guarded(s?s->journalfd:-1,journal_guard,s,out);
}
