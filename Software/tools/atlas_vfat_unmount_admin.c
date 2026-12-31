#define _GNU_SOURCE
#include "atlas_vfat_unmount_admin.h"
#include "atlas_vfat_release_internal.h"
#include <errno.h>
#include <fcntl.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <unistd.h>

static struct atlas_vfat_unmount_result result(int code,int error,int observation){
    return (struct atlas_vfat_unmount_result){code,error,observation};
}
static int controlled_parent(int fd){
    struct stat s;
    return !fstat(fd,&s)&&S_ISDIR(s.st_mode)&&s.st_uid==0&&!(s.st_mode&(S_IWGRP|S_IWOTH));
}
/* Require a real absolute path with no symlink in any component. In the
 * separately held root-admin lease all ancestor directories are protected
 * from unprivileged renames. The final mounted filesystem may have a
 * different uid/mode, so only its parents require root ownership.
 * No open volume descriptors remain when umount2 runs. */
static int protected_path(const char *path){
    if(!path||path[0]!='/'||!path[1])return 0;
    int fd=open("/",O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);
    if(fd<0)return 0;
    int ok=0;
    for(const char *s=path+1;*s;){
        if(!controlled_parent(fd))goto done;
        const char *end=strchr(s,'/');size_t n=end?(size_t)(end-s):strlen(s);
        if(!n||n>NAME_MAX||(n==1&&s[0]=='.')||(n==2&&s[0]=='.'&&s[1]=='.')||(end&&!end[1]))goto done;
        char component[NAME_MAX+1];memcpy(component,s,n);component[n]=0;
        int next=openat(fd,component,O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);
        if(next<0)goto done;
        close(fd);fd=next;
        if(!end){ok=1;break;}
        s=end+1;
    }
done:
    close(fd);return ok;
}
struct atlas_vfat_unmount_result atlas_vfat_unmount_admin(
    atlas_vfat_release *ticket,const atlas_vfat_device_scope *scope,const atlas_vfat_admin_guard *guard){
    if(!ticket||!ticket->prepared||!scope)return result(AVUA_NOT_PREPARED,EINVAL,AVDS_NOT_PREPARED);
    if(ticket->unmount_attempted)return result(AVUA_ALREADY_ATTEMPTED,EALREADY,AVDS_NOT_PREPARED);
    if(!guard||geteuid()!=0||atlas_vfat_admin_guard_held(guard,ticket)!=1)
        return result(AVUA_REFUSED,EPERM,AVDS_NOT_PREPARED);
    int observed=atlas_vfat_device_scope_check(scope,ticket);
    if(observed!=AVDS_PRESENT)return result(AVUA_REFUSED,ESTALE,observed);
    if(!protected_path(ticket->path))return result(AVUA_REFUSED,EACCES,observed);
    /* Reopen and verify the actual vfat root/ID, not just mountinfo, then
     * discard the short-lived witness before attempting ordinary unmount. */
    atlas_vfat_mount *fresh=NULL;
    int rc=atlas_vfat_mount_open(ticket->path,ticket->id,ticket->major,ticket->minor,&fresh);
    if(rc!=AVM_OK||!fresh){atlas_vfat_mount_close(fresh);return result(AVUA_REFUSED,ESTALE,AVDS_CHANGED);}
    atlas_vfat_mount_close(fresh);
    if(atlas_vfat_admin_guard_held(guard,ticket)!=1)return result(AVUA_REFUSED,EPERM,observed);
    observed=atlas_vfat_device_scope_check(scope,ticket);
    if(observed!=AVDS_PRESENT)return result(AVUA_REFUSED,ESTALE,observed);
    if(atlas_vfat_admin_guard_held(guard,ticket)!=1)return result(AVUA_REFUSED,EPERM,observed);
    /* No force, no lazy detach, no external process or raw USB command.
     * Even EINTR consumes this ticket: never replay an uncertain syscall. */
    ticket->unmount_attempted=1;
    int syscall_result=umount2(ticket->path,UMOUNT_NOFOLLOW);
    int error=syscall_result?errno:0;
    observed=atlas_vfat_device_scope_check(scope,ticket);
    int held=atlas_vfat_admin_guard_held(guard,ticket)==1;
    if(!held)return result(AVUA_UNCERTAIN,error?error:EPERM,observed);
    if(!syscall_result&&observed==AVDS_ABSENT_SCOPE_ONLY)return result(AVUA_UNMOUNTED_SCOPE_ONLY,0,observed);
    if(syscall_result&&error==EBUSY&&observed==AVDS_PRESENT)return result(AVUA_BUSY,error,observed);
    return result(AVUA_UNCERTAIN,error?error:ESTALE,observed);
}
const char *atlas_vfat_unmount_description(int code){
    switch(code){
        case AVUA_UNMOUNTED_SCOPE_ONLY:return "Normal unmount and complete disk absence confirmed in captured namespace only";
        case AVUA_REFUSED:return "Unmount refused before syscall; inspect administrator authority and live evidence";
        case AVUA_BUSY:return "Kernel reports busy; no replay, inspect open handles and obtain fresh admission";
        case AVUA_UNCERTAIN:return "Unmount outcome not qualified; do not retry or remove media";
        case AVUA_ALREADY_ATTEMPTED:return "This release ticket already attempted unmount; no automatic retry";
        default:return "No prepared original release ticket and device scope";
    }
}
