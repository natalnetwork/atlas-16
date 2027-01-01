#define _GNU_SOURCE
#define _FILE_OFFSET_BITS 64
#include "atlas_vfat_preflight.h"
#include "atlas_vfat_preflight_internal.h"
#include "atlas_vfat_attach_target_internal.h"
#include "atlas_vfat_mount_internal.h"
#include "atlas_vfat_volume_receipt_internal.h"
#include "atlas_vfat_release_internal.h"
#include "atlas_vfat_device_scope_internal.h"
#include <errno.h>
#include <dirent.h>
#include <fcntl.h>
#include <linux/fs.h>
#include <linux/magic.h>
#include <linux/mount.h>
#include <linux/stat.h>
#include <openssl/crypto.h>
#include <openssl/evp.h>
#include <sys/statvfs.h>
#include <sys/syscall.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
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
        case AVPF_TRANSITION_REFUSED:return "Provisional read-only transition refused; no write authority";
        case AVPF_RO_DETACHED:return "Detached read-only mount verified; no namespace attachment or write authority";
        default:return "Unknown pre-mount scope error";
    }
}

/* A detached mount is not visible in the process mount namespace.
 * Keep it private and read-only; verify the exact same pinned block
 * device with the fresh checker after the VFS has obtained its claim.
 * Nothing here can remount writable, attach to a directory, or export
 * a descriptor. The protected environment must exclude competing
 * nonexclusive raw writers; no claim of hostile-root isolation. */
struct atlas_vfat_provisional_ro {
    atlas_vfat_preflight *p;
    int mount_fd,failed;
    uint64_t mount_id;
    ino_t root_ino;
};
static int pinned_path(const atlas_vfat_preflight *p,char path[64]){
    int n=snprintf(path,64,"/proc/self/fd/%d",p->nodefd);
    struct statfs fs;struct stat st;
    return n>0&&n<64&&!statfs("/proc/self/fd",&fs)&&
        (unsigned long)fs.f_type==PROC_SUPER_MAGIC&&
        !stat(path,&st)&&same_node(&p->node_state,&st);
}
static int mount_identity_matches(atlas_vfat_provisional_ro *r,int first,int readonly){
    if(!r||!r->p||r->mount_fd<0)return 0;
    atlas_vfat_preflight *p=r->p;struct stat st;struct statfs fs;struct statvfs v;struct statx sx;
    unsigned long flags=ST_NOSUID|ST_NODEV|ST_NOEXEC;
    if(fstat(r->mount_fd,&st)||!S_ISDIR(st.st_mode)||
       major(st.st_dev)!=p->maj||minor(st.st_dev)!=p->min||
       fstatfs(r->mount_fd,&fs)||(unsigned long)fs.f_type!=MSDOS_SUPER_MAGIC||
       fstatvfs(r->mount_fd,&v)||(v.f_flag&flags)!=flags||!!(v.f_flag&ST_RDONLY)!=readonly||
       statx(r->mount_fd,"",AT_EMPTY_PATH|AT_SYMLINK_NOFOLLOW,STATX_MNT_ID|STATX_TYPE|STATX_INO,&sx)||
       (sx.stx_mask&(STATX_MNT_ID|STATX_TYPE|STATX_INO))!=(STATX_MNT_ID|STATX_TYPE|STATX_INO)||
       !sx.stx_mnt_id||sx.stx_dev_major!=p->maj||sx.stx_dev_minor!=p->min||
       !S_ISDIR(sx.stx_mode)||sx.stx_ino!=(uint64_t)st.st_ino)
        return 0;
    if(first){r->mount_id=sx.stx_mnt_id;r->root_ino=st.st_ino;}
    else if(r->mount_id!=sx.stx_mnt_id||r->root_ino!=st.st_ino)return 0;
    return 1;
}
static int ro_mount_identity(atlas_vfat_provisional_ro *r,int first){
    return mount_identity_matches(r,first,1)?AVPF_RO_DETACHED:AVPF_TRANSITION_REFUSED;
}
static int competing_claim_refused(atlas_vfat_preflight *p){
    char path[64];if(!pinned_path(p,path))return AVPF_TRANSITION_REFUSED;
    int claim=open(path,O_RDONLY|O_EXCL|O_NONBLOCK|O_CLOEXEC);
    if(claim>=0){close(claim);return AVPF_TRANSITION_REFUSED;}
    if(errno!=EBUSY)return AVPF_TRANSITION_REFUSED;
    return AVPF_RO_DETACHED;
}
static int ro_identity(atlas_vfat_provisional_ro *r,int first){
    if(ro_mount_identity(r,first)!=AVPF_RO_DETACHED)return AVPF_TRANSITION_REFUSED;
    /* Original detached scope does not admit any mounted member. */
    if(atlas_vfat_preflight_check(r->p)!=AVPF_HELD_SCOPE_ONLY)return AVPF_TRANSITION_REFUSED;
    return competing_claim_refused(r->p);
}
int atlas_vfat_provisional_ro_check(atlas_vfat_provisional_ro *r){
    if(!r)return AVPF_INVALID;
    if(r->failed)return r->failed;
    int rc=ro_identity(r,0);if(rc!=AVPF_RO_DETACHED)r->failed=rc;
    return rc;
}
void atlas_vfat_provisional_ro_close(atlas_vfat_provisional_ro *r){
    if(!r)return;
    /* The mount is detached; close references, never pathname unmount. */
    if(r->mount_fd>=0)close(r->mount_fd);
    atlas_vfat_preflight_close(r->p);free(r);
}
int atlas_vfat_provisional_ro_open(atlas_vfat_preflight **owner,int checker,
    const uint8_t digest[32],unsigned ms,atlas_vfat_provisional_ro **out){
    if(!out)return AVPF_INVALID;
    *out=NULL;
    if(!owner||!*owner||!digest)return AVPF_INVALID;
    atlas_vfat_preflight *p=*owner;
    struct atlas_vfat_offline_report pre,post;
    int detail=AVO_INVALID;
    int rc=atlas_vfat_preflight_offline_check(p,checker,digest,ms,&detail,&pre);
    if(rc!=AVPF_HELD_SCOPE_ONLY)return rc;
#if defined(SYS_fsopen) && defined(SYS_fsconfig) && defined(SYS_fsmount)
    atlas_vfat_provisional_ro *r=calloc(1,sizeof *r);
    if(!r){p->failed=AVPF_TRANSITION_REFUSED;return p->failed;}
    r->mount_fd=-1;
    char path[64];int fs=-1;
    rc=AVPF_TRANSITION_REFUSED;
    if(!pinned_path(p,path))goto before;
    fs=(int)syscall(SYS_fsopen,"vfat",FSOPEN_CLOEXEC);
    if(fs<0)goto before;
    /* Explicit superblock RO before creation, then independent readonly
     * mount attributes. Fixed safe options, not caller or media text. */
    if(syscall(SYS_fsconfig,fs,FSCONFIG_SET_STRING,"source",path,0)||
       syscall(SYS_fsconfig,fs,FSCONFIG_SET_FLAG,"ro",NULL,0)||
       syscall(SYS_fsconfig,fs,FSCONFIG_SET_STRING,"shortname","winnt",0)||
       syscall(SYS_fsconfig,fs,FSCONFIG_SET_STRING,"utf8","1",0)||
       syscall(SYS_fsconfig,fs,FSCONFIG_SET_STRING,"errors","remount-ro",0)||
       atlas_vfat_preflight_check(p)!=AVPF_HELD_SCOPE_ONLY)goto before;
    /* Kernel VFS claim cannot coexist with a userspace exclusive claim.
     * Consume old scope at this boundary, then create a DETACHED RO
     * object only; the original node O_PATH and namespace remain pinned.
     * Do not present this as an atomic exclusion against hostile root. */
    *owner=NULL;r->p=p;
    int fd=p->fd;p->fd=-1;if(close(fd))goto after;
    if(syscall(SYS_fsconfig,fs,FSCONFIG_CMD_CREATE,NULL,NULL,0))goto after;
    r->mount_fd=(int)syscall(SYS_fsmount,fs,FSMOUNT_CLOEXEC,
        MOUNT_ATTR_RDONLY|MOUNT_ATTR_NOSUID|MOUNT_ATTR_NODEV|MOUNT_ATTR_NOEXEC);
    if(r->mount_fd<0)goto after;
    close(fs);fs=-1;
    /* Reopen same pinned block read-only while readonly VFS holds claim;
     * no writes, and no caller sees this internal nonexclusive FD. */
    if(!pinned_path(p,path))goto after;
    p->fd=open(path,O_RDONLY|O_NONBLOCK|O_CLOEXEC);
    if(p->fd<0||ro_identity(r,1)!=AVPF_RO_DETACHED)goto after;
    if(atlas_vfat_preflight_offline_check(p,checker,digest,ms,&detail,&post)!=AVPF_HELD_SCOPE_ONLY||
       pre.files!=post.files||pre.used_clusters!=post.used_clusters||
       ro_identity(r,0)!=AVPF_RO_DETACHED)goto after;
    *out=r;return AVPF_RO_DETACHED;
after:
    if(fs>=0)close(fs);
    atlas_vfat_provisional_ro_close(r);return rc;
before:
    if(fs>=0)close(fs);
    free(r);p->failed=rc;return rc;
#else
    p->failed=AVPF_TRANSITION_REFUSED;return p->failed;
#endif
}

#if defined(ATLAS_VFAT_ENABLE_STAGED_CANDIDATE)
/* Detached staged candidate: the only externally observable operation
 * remains read-only. No attached path, raw/mount FD, writer or grant
 * ever escapes. Internal callers must have sole trusted block ownership. */
struct atlas_vfat_staged_rw {
    atlas_vfat_provisional_ro *ro;
    atlas_vfat_transition_witness *witness;
    atlas_vfat_attach_target *target;
    atlas_vfat_mount *writer_mount;
    atlas_vfat_volume_receipt *receipt;
    atlas_vfat_exchange *writer;
    int direct_fd,status;
};
static int stage_direct_identity(atlas_vfat_staged_rw *s){
    atlas_vfat_preflight *p=s->ro->p;
    struct stat st;uint64_t seq=0,bytes=0;int sector=0;
    int flags=fcntl(s->direct_fd,F_GETFL);
    return actual_identity(p,0)==AVPF_HELD_SCOPE_ONLY&&
        flags>=0&&(flags&O_ACCMODE)==O_RDONLY&&(flags&O_DIRECT)&&
        !fstat(s->direct_fd,&st)&&same_node(&p->node_state,&st)&&
        !ioctl(s->direct_fd,BLKGETDISKSEQ,&seq)&&seq==p->diskseq&&
        !ioctl(s->direct_fd,BLKGETSIZE64,&bytes)&&bytes==p->bytes&&
        !ioctl(s->direct_fd,BLKSSZGET,&sector)&&sector==(int)p->sector;
}
static int stage_direct_read(void *ctx,uint64_t offset,void *dst,size_t bytes){
    atlas_vfat_staged_rw *s=ctx;atlas_vfat_preflight *p=s->ro->p;
    if(bytes!=p->sector||offset%p->sector||offset>p->bytes||bytes>p->bytes-offset||
       offset>INT64_MAX||!stage_direct_identity(s))return EIO;
    void *aligned=NULL;if(posix_memalign(&aligned,4096,bytes))return ENOMEM;
    ssize_t n;unsigned retries=0;
    do{n=pread(s->direct_fd,aligned,bytes,(off_t)offset);}
    while(n<0&&errno==EINTR&&retries++<7);
    int good=n==(ssize_t)bytes&&stage_direct_identity(s);
    if(good)memcpy(dst,aligned,bytes);
    free(aligned);return good?0:EIO;
}
static int stage_observe(atlas_vfat_staged_rw *s,int dirty){
    return ro_identity(s->ro,0)==AVPF_RO_DETACHED&&
        atlas_vfat_transition_witness_check(s->witness,stage_direct_read,s,dirty)==AVFH_TRANSITION_MATCH&&
        ro_identity(s->ro,0)==AVPF_RO_DETACHED;
}
static int stage_attached_identity(atlas_vfat_staged_rw *s){
    atlas_vfat_provisional_ro *r=s->ro;atlas_vfat_preflight *p=r->p;
    return ro_mount_identity(r,0)==AVPF_RO_DETACHED&&actual_identity(p,0)==AVPF_HELD_SCOPE_ONLY&&
        competing_claim_refused(p)==AVPF_RO_DETACHED&&
        atlas_vfat_attach_target_observe_mounted(s->target,r->mount_fd)==AVAT_OK&&
        atlas_vfat_unmounted_scope_observe_attached_ro(p->scope,ATLAS_VFAT_ATTACH_TARGET_PATH,r->mount_id)==AVDS_PRESENT;
}
static int stage_attached_observe(atlas_vfat_staged_rw *s){
    return stage_attached_identity(s)&&
        atlas_vfat_transition_witness_check(s->witness,stage_direct_read,s,1)==AVFH_TRANSITION_MATCH&&
        stage_attached_identity(s);
}
static int stage_active_identity(atlas_vfat_staged_rw *s){
    atlas_vfat_provisional_ro *r=s->ro;atlas_vfat_preflight *p=r->p;
    return mount_identity_matches(r,0,0)&&stage_direct_identity(s)&&
        competing_claim_refused(p)==AVPF_RO_DETACHED&&
        atlas_vfat_attach_target_observe_mounted(s->target,r->mount_fd)==AVAT_OK&&
        atlas_vfat_unmounted_scope_observe_attached_rw(p->scope,ATLAS_VFAT_ATTACH_TARGET_PATH,r->mount_id)==AVDS_PRESENT;
}
static int stage_writer_guard(void *ctx){
    atlas_vfat_staged_rw *s=ctx;
    if(!s||s->status!=AVST_ENABLED)return ESTALE;
    if(!stage_active_identity(s)){s->status=AVST_UNCERTAIN;return ESTALE;}
    return 0;
}
static int stage_active_observe(atlas_vfat_staged_rw *s){
    /* The additional four-sector raw observation is deliberately at
     * serialized operation boundaries, not in every inner data chunk.
     * Each inner exchange guard still checks original mount + scope. */
    return stage_active_identity(s)&&
        atlas_vfat_transition_witness_check_active(s->witness,stage_direct_read,s,1)==AVFH_ACTIVE_MATCH&&
        stage_active_identity(s)&&(!s->writer_mount||atlas_vfat_mount_check(s->writer_mount)==AVM_OK);
}
int atlas_vfat_staged_rw_check(atlas_vfat_staged_rw *s){
    if(!s)return AVST_INVALID;
    if(s->status==AVST_READY&&!stage_observe(s,1))s->status=AVST_UNCERTAIN;
    else if(s->status==AVST_ATTACHED_RO&&!stage_attached_observe(s))s->status=AVST_UNCERTAIN;
    else if(s->status==AVST_ENABLED&&!stage_active_observe(s))s->status=AVST_UNCERTAIN;
    return s->status;
}
void atlas_vfat_staged_rw_close(atlas_vfat_staged_rw *s){
    if(!s)return;
    atlas_vfat_exchange_close(s->writer);atlas_vfat_volume_receipt_close(s->receipt);atlas_vfat_mount_close(s->writer_mount);
    atlas_vfat_transition_witness_close(s->witness);
    atlas_vfat_attach_target_close(s->target);
    if(s->direct_fd>=0)close(s->direct_fd);
    atlas_vfat_provisional_ro_close(s->ro);free(s);
}
int atlas_vfat_staged_rw_open(atlas_vfat_provisional_ro **owner,atlas_vfat_staged_rw **out){
    if(!out)return AVST_INVALID;
    *out=NULL;
    if(!owner||!*owner||getuid()||geteuid())return AVST_INVALID;
    atlas_vfat_provisional_ro *r=*owner;
    if(atlas_vfat_provisional_ro_check(r)!=AVPF_RO_DETACHED)return AVST_REFUSED;
    atlas_vfat_staged_rw *s=calloc(1,sizeof *s);
    if(!s){r->failed=AVPF_TRANSITION_REFUSED;return AVST_REFUSED;}
    /* Consume the old public RO handle before any transition. Fence
     * accidental alias reads even though a trusted caller must not alias. */
    s->ro=r;s->direct_fd=-1;s->status=AVST_REFUSED;
    *owner=NULL;*out=s;r->failed=AVPF_TRANSITION_REFUSED;
#if defined(SYS_fspick) && defined(SYS_fsconfig)
    atlas_vfat_preflight *p=r->p;char path[64];
    if(!pinned_path(p,path))return s->status;
    s->direct_fd=open(path,O_RDONLY|O_DIRECT|O_NONBLOCK|O_CLOEXEC);
    if(s->direct_fd<0||!stage_direct_identity(s)||ro_identity(r,0)!=AVPF_RO_DETACHED||
       atlas_vfat_transition_witness_open(stage_direct_read,s,p->bytes,p->sector,&s->witness)!=AVFH_CLEAR||
       ro_identity(r,0)!=AVPF_RO_DETACHED)return s->status;
    int fs=(int)syscall(SYS_fspick,r->mount_fd,"",FSPICK_CLOEXEC|FSPICK_EMPTY_PATH);
    if(fs<0)return s->status;
    if(syscall(SYS_fsconfig,fs,FSCONFIG_SET_FLAG,"rw",NULL,0)||ro_identity(r,0)!=AVPF_RO_DETACHED){close(fs);return s->status;}
    /* Even a failed syscall may leave uncertain media state. No retry. */
    s->status=AVST_UNCERTAIN;
    long rc=syscall(SYS_fsconfig,fs,FSCONFIG_CMD_RECONFIGURE,NULL,NULL,0);
    int closed=close(fs);
    if(rc||closed||!stage_observe(s,1))return s->status;
    s->status=AVST_READY;
#endif
    return s->status;
}
int atlas_vfat_staged_rw_attach_ro(atlas_vfat_staged_rw *s,atlas_vfat_attach_target **owner){
    if(!s||!owner||!*owner)return AVST_INVALID;
    int checked=atlas_vfat_staged_rw_check(s);
    if(checked!=AVST_READY)return checked==AVST_UNCERTAIN?checked:AVST_REFUSED;
#if defined(SYS_move_mount)
    if(atlas_vfat_attach_target_check(*owner)!=AVAT_OK)return AVST_REFUSED;
    if(!stage_observe(s,1))return s->status=AVST_UNCERTAIN;
    int target=atlas_vfat_attach_target_borrow(*owner);
    if(target<0)return AVST_REFUSED;
    /* One operation after pinned mount + directory evidence. Ownership
     * consumed before the possible side effect. Never retry by pathname. */
    s->target=*owner;*owner=NULL;s->status=AVST_UNCERTAIN;
    if(syscall(SYS_move_mount,s->ro->mount_fd,"",target,"",MOVE_MOUNT_F_EMPTY_PATH|MOVE_MOUNT_T_EMPTY_PATH)||
       !stage_attached_observe(s))return s->status;
    s->status=AVST_ATTACHED_RO;
    return s->status;
#else
    return AVST_REFUSED;
#endif
}
int atlas_vfat_staged_rw_enable(atlas_vfat_staged_rw *s){
    if(!s)return AVST_INVALID;
    int checked=atlas_vfat_staged_rw_check(s);
    if(checked!=AVST_ATTACHED_RO)return checked==AVST_UNCERTAIN?checked:AVST_REFUSED;
#if defined(SYS_mount_setattr)
    atlas_vfat_provisional_ro *r=s->ro;
    struct mount_attr attr={.attr_clr=MOUNT_ATTR_RDONLY};
    s->status=AVST_UNCERTAIN;
    if(syscall(SYS_mount_setattr,r->mount_fd,"",AT_EMPTY_PATH,&attr,sizeof attr)||
       !stage_active_identity(s)||
       atlas_vfat_transition_witness_begin_active(s->witness,stage_direct_read,s)!=AVFH_TRANSITION_MATCH||
       !stage_active_identity(s))return s->status;
    /* No application write or returned capability until all original
     * witnesses are present and composed with the standard mount guard. */
    s->status=AVST_ENABLED;
    if(atlas_vfat_mount_open_bound(ATLAS_VFAT_ATTACH_TARGET_PATH,r->mount_id,r->p->maj,r->p->min,
       stage_writer_guard,s,&s->writer_mount)!=AVM_OK||
       atlas_vfat_volume_receipt_open_original(s->writer_mount,r->p->scope,&s->receipt)!=AVDS_PRESENT||
       atlas_vfat_exchange_open(s->writer_mount,&s->writer).code!=AVX_OK||
       !atlas_vfat_exchange_matches_mount(s->writer,s->writer_mount)||!stage_active_observe(s))
        s->status=AVST_UNCERTAIN;
    return s->status;
#else
    return AVST_REFUSED;
#endif
}
static struct atlas_vfat_exchange_result stage_xresult(int code,int error,int phase){
    return (struct atlas_vfat_exchange_result){code,error,phase};
}
static int stage_writer_ready(atlas_vfat_staged_rw *s){
    return s&&s->writer&&s->writer_mount&&s->receipt&&atlas_vfat_staged_rw_check(s)==AVST_ENABLED;
}
static struct atlas_vfat_exchange_result stage_writer_result(atlas_vfat_staged_rw *s,
    struct atlas_vfat_exchange_result z,int writing){
    if(z.code==AVX_UNKNOWN||z.code==AVX_RECOVERY||z.code==AVX_LOST||z.code==AVX_READONLY||z.code==AVX_IO){
        s->status=AVST_UNCERTAIN;return z;
    }
    if(!stage_writer_ready(s))return stage_xresult(writing?AVX_UNKNOWN:AVX_LOST,ESTALE,z.phase);
    return z;
}
struct atlas_vfat_exchange_result atlas_vfat_staged_rw_list(atlas_vfat_staged_rw *s,
    struct atlas_vfat_exchange_entry *out,size_t cap,size_t *count){
    if(!count)return stage_xresult(AVX_INVALID,EINVAL,AVX_VALIDATE);
    *count=0;if((!out&&cap)||cap>AVX_MAX_FILES)return stage_xresult(AVX_INVALID,EINVAL,AVX_VALIDATE);
    if(!stage_writer_ready(s))return stage_xresult(AVX_LOST,ESTALE,AVX_VALIDATE);
    struct atlas_vfat_exchange_entry candidate[AVX_MAX_FILES];size_t n=0;
    struct atlas_vfat_exchange_result z=atlas_vfat_exchange_list(s->writer,candidate,cap,&n);
    z=stage_writer_result(s,z,0);
    if(z.code==AVX_OK){if(n)memcpy(out,candidate,n*sizeof *out);*count=n;}
    return z;
}
struct atlas_vfat_exchange_result atlas_vfat_staged_rw_read(atlas_vfat_staged_rw *s,
    const char *name,void *out,size_t cap,size_t *count){
    if(!count)return stage_xresult(AVX_INVALID,EINVAL,AVX_VALIDATE);
    *count=0;if((!out&&cap)||cap>AVX_MAX_FILE)return stage_xresult(AVX_INVALID,EINVAL,AVX_VALIDATE);
    if(!stage_writer_ready(s))return stage_xresult(AVX_LOST,ESTALE,AVX_VALIDATE);
    void *candidate=malloc(cap?cap:1);if(!candidate)return stage_xresult(AVX_IO,ENOMEM,AVX_READ);
    size_t n=0;struct atlas_vfat_exchange_result z=atlas_vfat_exchange_read(s->writer,name,candidate,cap,&n);
    z=stage_writer_result(s,z,0);
    if(z.code==AVX_OK){if(n)memcpy(out,candidate,n);*count=n;}free(candidate);return z;
}
struct atlas_vfat_exchange_result atlas_vfat_staged_rw_create(atlas_vfat_staged_rw *s,
    const char *name,const void *data,size_t n){
    if(!stage_writer_ready(s))return stage_xresult(AVX_LOST,ESTALE,AVX_VALIDATE);
    return stage_writer_result(s,atlas_vfat_exchange_create(s->writer,name,data,n),1);
}
struct atlas_vfat_exchange_result atlas_vfat_staged_rw_replace(atlas_vfat_staged_rw *s,
    const char *name,const void *old,size_t old_n,const void *data,size_t n){
    if(!stage_writer_ready(s))return stage_xresult(AVX_LOST,ESTALE,AVX_VALIDATE);
    return stage_writer_result(s,atlas_vfat_exchange_replace(s->writer,name,old,old_n,data,n),1);
}
static struct atlas_vfat_exchange_result stage_intent_result(atlas_vfat_staged_rw *s,
    struct atlas_vfat_exchange_result z,int intent,int persisted,int started){
    z=stage_writer_result(s,z,1);
    if(z.code==AVX_OK&&(intent!=AVI_INTENT_OK||!persisted||!started)){
        s->status=AVST_UNCERTAIN;return stage_xresult(AVX_UNKNOWN,ESTALE,z.phase);
    }
    /* Existing, corrupt, uncertain or persisted-but-unresolved records
     * need explicit reconciliation; no automatic replay or deletion. */
    if(z.code!=AVX_OK&&(persisted||intent==AVI_INTENT_EXISTS||intent==AVI_INTENT_UNCERTAIN||intent==AVI_INTENT_CORRUPT))
        s->status=AVST_UNCERTAIN;
    return z;
}
int atlas_vfat_staged_rw_intent_create(atlas_vfat_staged_rw *s,const char *name,const void *data,size_t n,
    int root,atlas_vfat_exchange_guard_fn guard,void *ctx,const uint8_t txn[16],struct atlas_vfat_intent_create_result *out){
    if(!out)return AVX_INVALID;
    memset(out,0,sizeof *out);out->intent_code=AVI_INTENT_LOST;out->exchange=stage_xresult(AVX_LOST,ESTALE,AVX_VALIDATE);
    if(!stage_writer_ready(s))return AVX_LOST;
    (void)atlas_vfat_intent_create_new_guarded(s->writer,name,data,n,root,guard,ctx,txn,
        atlas_vfat_volume_receipt_observe,s->receipt,out);
    out->exchange=stage_intent_result(s,out->exchange,out->intent_code,out->intent_persisted,out->creation_started);
    return out->exchange.code;
}
int atlas_vfat_staged_rw_intent_replace(atlas_vfat_staged_rw *s,const char *name,const void *old,size_t old_n,const void *data,size_t n,
    int root,atlas_vfat_exchange_guard_fn guard,void *ctx,const uint8_t txn[16],struct atlas_vfat_intent_replace_result *out){
    if(!out)return AVX_INVALID;
    memset(out,0,sizeof *out);out->intent_code=AVI_INTENT_LOST;out->exchange=stage_xresult(AVX_LOST,ESTALE,AVX_VALIDATE);
    if(!stage_writer_ready(s))return AVX_LOST;
    (void)atlas_vfat_intent_replace_guarded(s->writer,name,old,old_n,data,n,root,guard,ctx,txn,
        atlas_vfat_volume_receipt_observe,s->receipt,out);
    out->exchange=stage_intent_result(s,out->exchange,out->intent_code,out->intent_persisted,out->replacement_started);
    return out->exchange.code;
}
static int stage_unmount(atlas_vfat_staged_rw *s,int active){
    atlas_vfat_provisional_ro *r=s->ro;atlas_vfat_preflight *p=r->p;
    s->status=AVST_UNCERTAIN;
    /* All mounted-root identity was verified immediately before this
     * operation. Release our mount pin (otherwise umount may be busy).
     * Sole trusted admin is required; no lazy/forced or repeated unmount. */
    int fd=r->mount_fd;r->mount_fd=-1;
    if(close(fd)||umount2(ATLAS_VFAT_ATTACH_TARGET_PATH,0))return s->status;
    if(atlas_vfat_attach_target_observe_uncovered(s->target)!=AVAT_OK||
       atlas_vfat_unmounted_scope_observe_unmounted(p->scope)!=AVDS_ABSENT_SCOPE_ONLY||
       (active?atlas_vfat_transition_witness_check_active(s->witness,stage_direct_read,s,0)!=AVFH_ACTIVE_MATCH:
               atlas_vfat_transition_witness_check(s->witness,stage_direct_read,s,0)!=AVFH_TRANSITION_MATCH)||
       actual_identity(p,0)!=AVPF_HELD_SCOPE_ONLY||
       atlas_vfat_unmounted_scope_observe_unmounted(p->scope)!=AVDS_ABSENT_SCOPE_ONLY||
       atlas_vfat_attach_target_observe_uncovered(s->target)!=AVAT_OK)return s->status;
    return s->status=active?AVST_UNMOUNTED_WRITES:AVST_UNMOUNTED_ROLLBACK;
}
int atlas_vfat_staged_rw_finish(atlas_vfat_staged_rw *s){
    if(!s)return AVST_INVALID;
    if(s->status==AVST_UNMOUNTED_WRITES)return s->status;
    if(!stage_writer_ready(s))return s->status==AVST_UNCERTAIN?s->status:AVST_REFUSED;
    if(atlas_vfat_exchange_prepare_eject(s->writer).code!=AVX_OK||!stage_active_observe(s))return s->status=AVST_UNCERTAIN;
    /* No new access after flush and seal; release all application mount
     * pins before the single ordinary unmount. */
    atlas_vfat_exchange_close(s->writer);s->writer=NULL;
    atlas_vfat_volume_receipt_close(s->receipt);s->receipt=NULL;
    atlas_vfat_mount_close(s->writer_mount);s->writer_mount=NULL;
    return stage_unmount(s,1);
}
int atlas_vfat_staged_rw_rollback(atlas_vfat_staged_rw *s){
    if(!s)return AVST_INVALID;
    int checked=atlas_vfat_staged_rw_check(s);
    if(checked==AVST_ATTACHED_RO)return stage_unmount(s,0);
    if(checked==AVST_ENABLED||checked==AVST_UNMOUNTED_WRITES)return AVST_REFUSED;
    if(checked!=AVST_READY)return s->status;
    s->status=AVST_UNCERTAIN;
#if defined(SYS_fspick) && defined(SYS_fsconfig)
    int fs=(int)syscall(SYS_fspick,s->ro->mount_fd,"",FSPICK_CLOEXEC|FSPICK_EMPTY_PATH);
    if(fs<0)return s->status;
    if(syscall(SYS_fsconfig,fs,FSCONFIG_SET_FLAG,"ro",NULL,0)||
       ro_identity(s->ro,0)!=AVPF_RO_DETACHED){close(fs);return s->status;}
    long rc=syscall(SYS_fsconfig,fs,FSCONFIG_CMD_RECONFIGURE,NULL,NULL,0);
    int closed=close(fs);
    if(rc||closed||!stage_observe(s,0))return s->status;
    s->status=AVST_ROLLED_BACK;
#endif
    return s->status;
}

#endif /* ATLAS_VFAT_ENABLE_STAGED_CANDIDATE */

/* Bounded copy from a verified detached root. No namespace attachment,
 * no returned capabilities, no fallback pathname, no write. A coherent
 * local candidate is copied to the caller only after all live witnesses. */
static int ro_file_stat(atlas_vfat_provisional_ro *r,int fd,struct stat *st){
    struct statx sx;
    if(fstat(fd,st)||statx(fd,"",AT_EMPTY_PATH|AT_SYMLINK_NOFOLLOW,
       STATX_MNT_ID|STATX_TYPE|STATX_INO,&sx)||
       (sx.stx_mask&(STATX_MNT_ID|STATX_TYPE|STATX_INO))!=(STATX_MNT_ID|STATX_TYPE|STATX_INO)||
       sx.stx_mnt_id!=r->mount_id||sx.stx_dev_major!=r->p->maj||
       sx.stx_dev_minor!=r->p->min||sx.stx_ino!=(uint64_t)st->st_ino)
        return AVRR_SCOPE_LOST;
    if(!S_ISREG(st->st_mode)||!S_ISREG(sx.stx_mode))return AVRR_NOT_REGULAR;
    if(st->st_size<0)return AVRR_IO;
    return AVRR_OK;
}
static int ro_finish(atlas_vfat_provisional_ro *r,int rc){
    if(atlas_vfat_provisional_ro_check(r)!=AVPF_RO_DETACHED)rc=AVRR_SCOPE_LOST;
    if(rc==AVRR_SCOPE_LOST)r->failed=AVPF_TRANSITION_REFUSED;
    return rc;
}
static int ro_name_ok(const char *name){
    return name_ok(name)&&name[strlen(name)-1]!='.';
}
static int ro_file_open(atlas_vfat_provisional_ro *r,const char *name,
    int *pin,int *fd,struct stat *before){
    *pin=*fd=-1;
    if(atlas_vfat_provisional_ro_check(r)!=AVPF_RO_DETACHED)return AVRR_SCOPE_LOST;
    *pin=openat(r->mount_fd,name,O_PATH|O_NOFOLLOW|O_CLOEXEC);
    if(*pin<0){
        int err=errno;return err==ENOENT?AVRR_NOT_FOUND:err==ELOOP?AVRR_NOT_REGULAR:AVRR_IO;
    }
    struct stat pinned;
    int rc=ro_file_stat(r,*pin,&pinned);
    if(rc!=AVRR_OK)return rc;
    char path[64];struct statfs proc;
    int n=snprintf(path,sizeof path,"/proc/self/fd/%d",*pin);
    if(n<=0||(size_t)n>=sizeof path||statfs("/proc/self/fd",&proc)||
       (unsigned long)proc.f_type!=PROC_SUPER_MAGIC)return AVRR_SCOPE_LOST;
    *fd=open(path,O_RDONLY|O_NONBLOCK|O_CLOEXEC);
    if(*fd<0)return AVRR_IO;
    rc=ro_file_stat(r,*fd,before);
    if(rc==AVRR_OK&&(pinned.st_ino!=before->st_ino||
       pinned.st_dev!=before->st_dev||pinned.st_size!=before->st_size))
        rc=AVRR_SCOPE_LOST;
    return rc;
}
static int ro_file_unchanged(atlas_vfat_provisional_ro *r,int fd,const struct stat *before){
    struct stat after;
    int rc=ro_file_stat(r,fd,&after);
    if(rc==AVRR_OK&&(before->st_dev!=after.st_dev||before->st_ino!=after.st_ino||
        before->st_size!=after.st_size||before->st_mtim.tv_sec!=after.st_mtim.tv_sec||
        before->st_mtim.tv_nsec!=after.st_mtim.tv_nsec||
        before->st_ctim.tv_sec!=after.st_ctim.tv_sec||
        before->st_ctim.tv_nsec!=after.st_ctim.tv_nsec))rc=AVRR_SCOPE_LOST;
    return rc;
}
static int ro_file_close(atlas_vfat_provisional_ro *r,int pin,int fd,int rc){
    if(fd>=0&&close(fd)&&rc==AVRR_OK)rc=AVRR_IO;
    if(pin>=0&&close(pin)&&rc==AVRR_OK)rc=AVRR_IO;
    return ro_finish(r,rc);
}
static int ro_pread_exact(int fd,void *out,size_t bytes,uint64_t offset){
    unsigned interrupted=0;ssize_t n;
    do{n=pread(fd,out,bytes,(off_t)offset);}while(n<0&&errno==EINTR&&interrupted++<7);
    return n==(ssize_t)bytes?AVRR_OK:AVRR_IO;
}
int atlas_vfat_provisional_ro_read(atlas_vfat_provisional_ro *r,const char *name,
    uint64_t offset,void *out,size_t cap,size_t *got){
    if(got)*got=0;
    if(out&&cap&&cap<=ATLAS_VFAT_RO_READ_MAX)memset(out,0,cap);
    if(!r||!out||!got||!cap||cap>ATLAS_VFAT_RO_READ_MAX||
       offset>INT64_MAX||!ro_name_ok(name))return AVRR_INVALID;
    int pin,fd;struct stat before;
    int rc=ro_file_open(r,name,&pin,&fd,&before);
    unsigned char data[ATLAS_VFAT_RO_READ_MAX]={0};size_t need=0;
    if(rc==AVRR_OK){
        uint64_t size=(uint64_t)before.st_size;
        if(offset<size){
            uint64_t left=size-offset;need=left<cap?(size_t)left:cap;
            rc=ro_pread_exact(fd,data,need,offset);
        }
    }
    if(rc==AVRR_OK)rc=ro_file_unchanged(r,fd,&before);
    rc=ro_file_close(r,pin,fd,rc);
    if(rc==AVRR_OK){memcpy(out,data,need);*got=need;}
    return rc;
}
int atlas_vfat_provisional_ro_capture(atlas_vfat_provisional_ro *r,const char *name,
    const uint8_t expected[32],void *out,size_t cap,size_t *got,uint8_t digest[32]){
    uint8_t want[32];if(expected)memcpy(want,expected,32);
    if(got)*got=0;
    if(digest)memset(digest,0,32);
    if(!r||!got||!digest||(!out&&cap)||cap>ATLAS_VFAT_RO_CAPTURE_MAX||
       !ro_name_ok(name))return AVRR_INVALID;
    int pin,fd;struct stat before;
    int rc=ro_file_open(r,name,&pin,&fd,&before);
    uint8_t *candidate=NULL,computed[32]={0};size_t size=0;
    if(rc==AVRR_OK){
        if((uint64_t)before.st_size>cap||(uint64_t)before.st_size>ATLAS_VFAT_RO_CAPTURE_MAX)
            rc=AVRR_LIMIT;
        else{
            size=(size_t)before.st_size;
            candidate=malloc(size?size:1);
            if(!candidate)rc=AVRR_IO;
        }
    }
    /* 64-KiB batches keep the file descriptor, inode and snapshot fixed.
     * Each batch is bracketed by live media checks. Caller never sees
     * partial bytes even when a check fails after a successful read. */
    for(size_t offset=0;rc==AVRR_OK&&offset<size;){
        if(atlas_vfat_provisional_ro_check(r)!=AVPF_RO_DETACHED){rc=AVRR_SCOPE_LOST;break;}
        size_t remain=size-offset,n=remain>65536?65536:remain;
        rc=ro_pread_exact(fd,candidate+offset,n,offset);
        if(atlas_vfat_provisional_ro_check(r)!=AVPF_RO_DETACHED)rc=AVRR_SCOPE_LOST;
        offset+=n;
    }
    if(rc==AVRR_OK)rc=ro_file_unchanged(r,fd,&before);
    if(rc==AVRR_OK){
        unsigned int n=0;
        if(EVP_Digest(candidate,size,computed,&n,EVP_sha256(),NULL)!=1||n!=32)rc=AVRR_HASH;
        else if(expected&&CRYPTO_memcmp(computed,want,32))rc=AVRR_DIGEST;
    }
    rc=ro_file_close(r,pin,fd,rc);
    if(rc==AVRR_OK){
        if(size)memcpy(out,candidate,size);
        memcpy(digest,computed,32);*got=size;
    }
    if(candidate){OPENSSL_cleanse(candidate,size);free(candidate);}
    OPENSSL_cleanse(want,sizeof want);
    OPENSSL_cleanse(computed,sizeof computed);
    return rc;
}

/* Compatible exchange subset, deliberately narrower than arbitrary FAT
 * long filenames. Windows device aliases and transaction artifacts are
 * not normal portable import names. */
static unsigned char fold_ascii(unsigned char c){
    return c>='a'&&c<='z'?(unsigned char)(c-'a'+'A'):c;
}
static int short_char(unsigned char c){
    return (c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='_'||c=='-';
}
static int short_name(const char *s,char out[13]){
    if(!s||!*s)return 0;
    unsigned stem=0,ext=0,n=0;int dot=0;
    for(;*s;++s){
        unsigned char c=fold_ascii((unsigned char)*s);
        if(c=='.'){if(dot||!stem)return 0;dot=1;}
        else{
            if(!short_char(c))return 0;
            if(dot){if(++ext>3)return 0;}else if(++stem>8)return 0;
        }
        if(n>=12)return 0;
        out[n++]=(char)c;
    }
    if(dot&&!ext)return 0;
    out[n]=0;
    if((stem==3&&(!memcmp(out,"CON",3)||!memcmp(out,"PRN",3)||!memcmp(out,"AUX",3)||!memcmp(out,"NUL",3)))||
       (stem==4&&(!memcmp(out,"COM",3)||!memcmp(out,"LPT",3))&&out[3]>='1'&&out[3]<='9'))return 0;
    return 1;
}
static int mask_compile(const char *s,char out[21]){
    if(!s){memcpy(out,"*",2);return 1;}
    if(!*s)return 0;
    size_t i=0;
    for(;*s;++s){
        unsigned char c=fold_ascii((unsigned char)*s);
        if(i>=20||!(short_char(c)||c=='.'||c=='*'||c=='?'))return 0;
        out[i++]=(char)c;
    }
    out[i]=0;return 1;
}
static int match_exact(const char *name,const char *mask,size_t m){
    /* Greedy star, bounded by 12-character name and 20-character mask. */
    size_t i=0,j=0,star=SIZE_MAX,retry=0,n=strlen(name);
    while(i<n){
        if(j<m&&(mask[j]=='?'||mask[j]==name[i])){++i;++j;}
        else if(j<m&&mask[j]=='*'){star=j++;retry=i;}
        else if(star!=SIZE_MAX){i=++retry;j=star+1;}
        else return 0;
    }
    while(j<m&&mask[j]=='*')++j;
    return j==m;
}
static int match_mask(const char *name,const char *mask){
    size_t n=strlen(mask);
    return match_exact(name,mask,n)||
        (n>=2&&mask[n-2]=='.'&&mask[n-1]=='*'&&!strchr(name,'.')&&match_exact(name,mask,n-2));
}
int atlas_vfat_ro_mask_match(const char *name,const char *mask){
    char c[13],m[21];
    if(!short_name(name,c)||!mask_compile(mask,m))return -1;
    return match_mask(c,m);
}
static int ro_dir_root(atlas_vfat_provisional_ro *r,int fd){
    struct stat s;struct statx sx;
    return !fstat(fd,&s)&&S_ISDIR(s.st_mode)&&s.st_ino==r->root_ino&&
        major(s.st_dev)==r->p->maj&&minor(s.st_dev)==r->p->min&&
        !statx(fd,"",AT_EMPTY_PATH|AT_SYMLINK_NOFOLLOW,STATX_MNT_ID|STATX_TYPE|STATX_INO,&sx)&&
        (sx.stx_mask&(STATX_MNT_ID|STATX_TYPE|STATX_INO))==(STATX_MNT_ID|STATX_TYPE|STATX_INO)&&
        sx.stx_mnt_id==r->mount_id&&sx.stx_ino==(uint64_t)r->root_ino&&
        S_ISDIR(sx.stx_mode)&&sx.stx_dev_major==r->p->maj&&sx.stx_dev_minor==r->p->min;
}
static int compare_entry(const void *a,const void *b){
    const struct atlas_vfat_ro_entry *x=a,*y=b;
    return strcmp(x->name,y->name);
}
int atlas_vfat_provisional_ro_list(atlas_vfat_provisional_ro *r,const char *mask,
    struct atlas_vfat_ro_entry *out,size_t cap,struct atlas_vfat_ro_dir_report *report){
    if(report)memset(report,0,sizeof *report);
    char compiled[21];
    if(!r||!report||(!out&&cap)||cap>ATLAS_VFAT_RO_DIR_MAX||!mask_compile(mask,compiled))
        return AVRR_INVALID;
    if(atlas_vfat_provisional_ro_check(r)!=AVPF_RO_DETACHED)return AVRR_SCOPE_LOST;
    int fd=openat(r->mount_fd,".",O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
    if(fd<0)return ro_finish(r,AVRR_IO);
    if(!ro_dir_root(r,fd)){close(fd);return ro_finish(r,AVRR_SCOPE_LOST);}
    DIR *dir=fdopendir(fd);
    if(!dir){close(fd);return ro_finish(r,AVRR_IO);}
    struct atlas_vfat_ro_dir_report candidate={0};
    struct atlas_vfat_ro_entry entries[ATLAS_VFAT_RO_DIR_MAX]={0};
    int rc=AVRR_OK;
    for(;;){
        errno=0;struct dirent *entry=readdir(dir);
        if(!entry){if(errno)rc=AVRR_IO;break;}
        const char *name=entry->d_name;
        if(!strcmp(name,".")||!strcmp(name,".."))continue;
        if(++candidate.examined>ATLAS_VFAT_RO_SCAN_MAX){rc=AVRR_LIMIT;break;}
        if(!(candidate.examined%32u)&&atlas_vfat_provisional_ro_check(r)!=AVPF_RO_DETACHED){
            rc=AVRR_SCOPE_LOST;break;
        }
        struct stat st;struct statx sx;
        if(fstatat(fd,name,&st,AT_SYMLINK_NOFOLLOW)||
           statx(fd,name,AT_SYMLINK_NOFOLLOW,STATX_MNT_ID|STATX_TYPE|STATX_INO,&sx)||
           (sx.stx_mask&(STATX_MNT_ID|STATX_TYPE|STATX_INO))!=(STATX_MNT_ID|STATX_TYPE|STATX_INO)||
           sx.stx_mnt_id!=r->mount_id||sx.stx_dev_major!=r->p->maj||sx.stx_dev_minor!=r->p->min||
           sx.stx_ino!=(uint64_t)st.st_ino||major(st.st_dev)!=r->p->maj||minor(st.st_dev)!=r->p->min||
           (sx.stx_mode&S_IFMT)!=(st.st_mode&S_IFMT)){rc=AVRR_SCOPE_LOST;break;}
        if(S_ISDIR(st.st_mode)){++candidate.directories;continue;}
        char canonical[13];
        if(!S_ISREG(st.st_mode)||st.st_size<0||!short_name(name,canonical)){
            ++candidate.unsupported;continue;
        }
        if(!strcmp(canonical,"ATLASNEW.TMP")||!strcmp(canonical,"ATLASOLD.BAK")){
            ++candidate.recovery_artifacts;continue;
        }
        if((uint64_t)st.st_size>ATLAS_VFAT_RO_CAPTURE_MAX){
            ++candidate.too_large;continue;
        }
        if(!match_mask(canonical,compiled))continue;
        if(candidate.matched>=cap||candidate.matched>=ATLAS_VFAT_RO_DIR_MAX){rc=AVRR_LIMIT;break;}
        struct atlas_vfat_ro_entry *e=&entries[candidate.matched++];
        memcpy(e->name,canonical,strlen(canonical)+1);e->size=(uint32_t)st.st_size;
    }
    if(!ro_dir_root(r,fd))rc=AVRR_SCOPE_LOST;
    if(closedir(dir)&&rc==AVRR_OK)rc=AVRR_IO;
    rc=ro_finish(r,rc);
    if(rc==AVRR_OK){
        qsort(entries,candidate.matched,sizeof *entries,compare_entry);
        for(unsigned i=1;i<candidate.matched;++i)
            if(!strcmp(entries[i-1].name,entries[i].name))return ro_finish(r,AVRR_SCOPE_LOST);
        if(candidate.matched)memcpy(out,entries,candidate.matched*sizeof *out);
        *report=candidate;
    }
    return rc;
}
