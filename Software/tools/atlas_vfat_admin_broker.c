#define _GNU_SOURCE
#include "atlas_vfat_admin_broker.h"
#include "atlas_vfat_release_internal.h"
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/magic.h>
#include <sched.h>
#include <stdatomic.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/statfs.h>
#include <unistd.h>

struct atlas_vfat_admin_broker {
    pid_t pid;
    int old_fd,fenced,busy;
    dev_t old_dev;ino_t old_ino;
    atlas_vfat_release ns;
    const atlas_vfat_admin_guard *active_guard;
};
struct atlas_vfat_admin_guard {
    atlas_vfat_admin_broker *broker;
    atlas_file_hps_release_lease *lease;
    const atlas_vfat_release *ticket;
};
static _Atomic unsigned attempted;
static int ns_fd_identity(int fd,struct stat *s){
    struct statfs fs;
    return fd>=0&&!fstat(fd,s)&&!fstatfs(fd,&fs)&&(unsigned long)fs.f_type==NSFS_MAGIC;
}
static int same_ns(const struct stat *a,const struct stat *b){
    return a->st_dev==b->st_dev&&a->st_ino==b->st_ino;
}
static int single_task(void){
    int fd=open("/proc/self/task",O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);
    if(fd<0)return 0;
    struct statfs fs;if(fstatfs(fd,&fs)||(unsigned long)fs.f_type!=PROC_SUPER_MAGIC){close(fd);return 0;}
    DIR *d=fdopendir(fd);if(!d){close(fd);return 0;}
    unsigned count=0;int ok=1;
    for(;;){
        errno=0;struct dirent *e=readdir(d);
        if(!e){if(errno)ok=0;break;}
        if(!strcmp(e->d_name,".")||!strcmp(e->d_name,".."))continue;
        char *end=NULL;errno=0;long tid=strtol(e->d_name,&end,10);
        if(errno||!end||*end||tid!=(long)getpid()||++count!=1){ok=0;break;}
    }
    closedir(d);return ok&&count==1;
}
static int privileged_process(void){
    if(getuid()||geteuid()||!single_task())return 0;
    int fd=open("/proc/self/ns/user",O_RDONLY|O_CLOEXEC);struct stat current,init;
    int result=ns_fd_identity(fd,&current)&&!stat("/proc/1/ns/user",&init)&&same_ns(&current,&init);
    if(fd>=0)close(fd);
    return result;
}
static int broker_current(const atlas_vfat_admin_broker *b){
    if(!b||b->fenced||b->pid!=getpid()||!privileged_process())return 0;
    struct stat old,pinned,current;
    return ns_fd_identity(b->old_fd,&old)&&old.st_dev==b->old_dev&&old.st_ino==b->old_ino&&
           ns_fd_identity(b->ns.ns_fd,&pinned)&&pinned.st_dev==b->ns.ns_dev&&pinned.st_ino==b->ns.ns_ino&&
           !same_ns(&old,&pinned)&&!stat("/proc/self/ns/mnt",&current)&&same_ns(&pinned,&current)&&
           atlas_vfat_private_namespace(&b->ns);
}
void atlas_vfat_admin_broker_close(atlas_vfat_admin_broker *b){
    if(!b)return;
    /* Namespace creation is a one-way dedicated process transition.
     * Never setns back into the original namespace or unmount implicitly. */
    if(b->busy)return;
    if(b->old_fd>=0)close(b->old_fd);
    if(b->ns.ns_fd>=0)close(b->ns.ns_fd);
    free(b);
}
int atlas_vfat_admin_broker_enter(atlas_vfat_admin_broker **out){
    if(!out)return AVAB_REFUSED;
    *out=NULL;
    if(atomic_load(&attempted)||!privileged_process())return AVAB_REFUSED;
    atlas_vfat_admin_broker *b=calloc(1,sizeof *b);if(!b)return AVAB_REFUSED;
    b->old_fd=b->ns.ns_fd=-1;b->pid=getpid();
    b->old_fd=open("/proc/self/ns/mnt",O_RDONLY|O_CLOEXEC);
    struct stat old,current,pinned;
    if(!ns_fd_identity(b->old_fd,&old)||stat("/proc/self/ns/mnt",&current)||!same_ns(&old,&current)){
        atlas_vfat_admin_broker_close(b);return AVAB_REFUSED;
    }
    b->old_dev=old.st_dev;b->old_ino=old.st_ino;
    if(atomic_exchange(&attempted,1)){atlas_vfat_admin_broker_close(b);return AVAB_REFUSED;}
    /* One actual namespace creation attempt only. Propagation changes
     * occur only after a distinct, pinned new namespace was observed.
     * No filesystem or device mount, no setns, no vendor MMIO. */
    if(unshare(CLONE_NEWNS))goto fenced;
    b->ns.ns_fd=open("/proc/self/ns/mnt",O_RDONLY|O_CLOEXEC);
    if(!ns_fd_identity(b->ns.ns_fd,&pinned)||same_ns(&old,&pinned)||
       stat("/proc/self/ns/mnt",&current)||!same_ns(&pinned,&current))goto fenced;
    b->ns.ns_dev=pinned.st_dev;b->ns.ns_ino=pinned.st_ino;
    if(mount(NULL,"/",NULL,MS_REC|MS_PRIVATE,NULL)||!broker_current(b))goto fenced;
    *out=b;return AVAB_OK_SCOPE_ONLY;
fenced:
    atlas_vfat_admin_broker_close(b);return AVAB_FENCED;
}
static int prep_ready(void *ctx){
    atlas_vfat_admin_guard *g=ctx;
    if(!g||!broker_current(g->broker)||!g->broker->busy)return 0;
    return atlas_file_hps_release_check(g->lease);
}
int atlas_vfat_admin_guard_held(const atlas_vfat_admin_guard *g,const atlas_vfat_release *ticket){
    /* Opaque stack guard created only for this one broker call. No
     * caller-provided function or flag can supply native drain evidence. */
    if(!g||!ticket||!g->broker||g->ticket!=ticket||g->broker->active_guard!=g||
       ticket->ns_dev!=g->broker->ns.ns_dev||ticket->ns_ino!=g->broker->ns.ns_ino)return 0;
    if(!broker_current(g->broker)||!g->broker->busy||!atlas_file_hps_release_check(g->lease)){
        g->broker->fenced=1;return 0;
    }
    return 1;
}
struct atlas_vfat_broker_result atlas_vfat_admin_broker_release(
    atlas_vfat_admin_broker *b,atlas_file_hps_service *service,atlas_vfat_mount **mount,atlas_vfat_exchange **exchange){
    struct atlas_vfat_broker_result z={AVAB_REFUSED,AVDS_NOT_PREPARED,AVX_INVALID,0,AVUA_NOT_PREPARED,0,SUP_INVALID};
    if(!b)return z;
    if(b->fenced||!broker_current(b)){b->fenced=1;z.code=AVAB_FENCED;return z;}
    if(b->busy||!service||!mount||!*mount||!exchange||!*exchange)return z;
    b->busy=1;
    atlas_file_hps_release_lease *lease=NULL;
    atlas_vfat_device_scope *scope=NULL;atlas_vfat_release *ticket=NULL;
    int verified=0;
    z.service_code=atlas_file_hps_release_begin(service,&lease);
    if(z.service_code!=SUP_OK){
        z.code=z.service_code==SUP_DENIED?AVAB_SERVICE_BUSY:AVAB_FENCED;
        if(z.code==AVAB_FENCED)b->fenced=1;
        goto done;
    }
    atlas_vfat_admin_guard guard={b,lease,NULL};
    z.scope=atlas_vfat_device_scope_open(*mount,&scope);
    if(z.scope!=AVDS_PRESENT){
        /* No preparation/flush started; a fresh actual gate and private
         * namespace still permit release of the service-only lease. */
        verified=broker_current(b);goto finish;
    }
    struct atlas_vfat_exchange_result p=atlas_vfat_exchange_prepare_release(mount,exchange,prep_ready,&guard,&ticket);
    z.prepare_code=p.code;z.prepare_error=p.error;
    if(p.code!=AVX_OK||!ticket){z.code=AVAB_PREPARE_FAILED;goto finish;}
    guard.ticket=ticket;b->active_guard=&guard;
    struct atlas_vfat_unmount_result u=atlas_vfat_unmount_admin(ticket,scope,&guard);
    z.unmount_code=u.code;z.unmount_error=u.error;z.scope=u.observation;
    verified=u.code==AVUA_UNMOUNTED_SCOPE_ONLY&&u.observation==AVDS_ABSENT_SCOPE_ONLY&&atlas_vfat_admin_guard_held(&guard,ticket);
    z.code=verified?AVAB_OK_SCOPE_ONLY:AVAB_UNCERTAIN;
finish:
    b->active_guard=NULL;
    z.service_code=atlas_file_hps_release_end(&lease,verified);
    if(z.service_code!=SUP_OK){
        b->fenced=1;
        if(z.code==AVAB_OK_SCOPE_ONLY||z.code==AVAB_REFUSED)z.code=AVAB_UNCERTAIN;
    }
done:
    atlas_vfat_release_close(ticket);atlas_vfat_device_scope_close(scope);
    b->busy=0;return z;
}
const char *atlas_vfat_broker_description(int code){
    switch(code){
        case AVAB_OK_SCOPE_ONLY:return "Normal unmount and native drain verified in isolated namespace only; physical removal unverified";
        case AVAB_FENCED:return "Administrator broker fenced; terminate and inspect before a fresh admission";
        case AVAB_SERVICE_BUSY:return "Native file service not exclusively idle and drained";
        case AVAB_PREPARE_FAILED:return "External preparation incomplete; broker and service fenced, inspect before retry";
        case AVAB_UNCERTAIN:return "Unmount or service release uncertain; no replay and no physical removal";
        default:return "Administrator admission refused; no unmount attempted";
    }
}
