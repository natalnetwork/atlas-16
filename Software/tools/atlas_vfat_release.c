#define _GNU_SOURCE
#include "atlas_vfat_release_internal.h"
#include "atlas_internal_ext4_mountinfo.h"
#include <errno.h>
#include <fcntl.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/statfs.h>
#include <linux/magic.h>
#include <unistd.h>
#define MAX_MOUNTINFO (2u*1024u*1024u)
#define MAX_ROW 8192u
#define MAX_ROWS 65536u

static int decimal(const char *s,uint64_t limit,uint64_t *out){
    if(!s||!*s)return 0;
    uint64_t n=0;
    for(;*s;s++){
        if(*s<'0'||*s>'9')return 0;
        unsigned d=(unsigned)(*s-'0');if(d>limit||n>(limit-d)/10)return 0;
        n=n*10+d;
    }
    *out=n;return 1;
}
static int path_valid(const char *p){
    if(!p||p[0]!='/'||!p[1]||strlen(p)>=PATH_MAX)return 0;
    for(const char *s=p+1;*s;){
        const char *end=strchr(s,'/');size_t n=end?(size_t)(end-s):strlen(s);
        if(!n||n>NAME_MAX||(n==1&&s[0]=='.')||(n==2&&s[0]=='.'&&s[1]=='.')||(end&&!end[1]))return 0;
        if(!end)break;
        s=end+1;
    }
    return 1;
}
static int decode(const char *p,char out[PATH_MAX]){
    size_t n=0;
    while(*p){
        char ch=*p++;
        if(ch=='\\'){
            if(strlen(p)<3)return 0;
            if(!memcmp(p,"040",3))ch=' ';
            else if(!memcmp(p,"011",3))ch='\t';
            else if(!memcmp(p,"012",3))ch='\n';
            else if(!memcmp(p,"134",3))ch='\\';
            else return 0;
            p+=3;
        }
        if(n>=PATH_MAX-1)return 0;
        out[n++]=ch;
    }
    out[n]=0;return n&&out[0]=='/';
}
static int opt(const char *p,const char *name){
    size_t len=strlen(name);
    while(*p){
        const char *end=strchr(p,',');size_t n=end?(size_t)(end-p):strlen(p);
        if(n==len&&!memcmp(p,name,n))return 1;
        if(!end)break;
        p=end+1;
    }
    return 0;
}
static int exact_options(const char *mount,const char *super){
    return opt(mount,"rw")&&opt(super,"rw")&&!opt(mount,"ro")&&!opt(super,"ro")&&
        opt(mount,"nosuid")&&opt(mount,"nodev")&&opt(mount,"noexec")&&
        !opt(mount,"suid")&&!opt(mount,"dev")&&!opt(mount,"exec");
}
static int transition_options(const char *mount,const char *super){
    return opt(mount,"ro")&&opt(super,"rw")&&!opt(mount,"rw")&&!opt(super,"ro")&&
        opt(mount,"nosuid")&&opt(mount,"nodev")&&opt(mount,"noexec")&&
        !opt(mount,"suid")&&!opt(mount,"dev")&&!opt(mount,"exec");
}
static int cmp_id(const void *a,const void *b){
    uint64_t x=*(const uint64_t *)a,y=*(const uint64_t *)b;
    return x<y?-1:x>y?1:0;
}
static int mountinfo_check(const char *buf,size_t len,const char *path,uint64_t id,uint32_t major,uint32_t minor,
                           const struct atlas_vfat_device_id *disk,size_t members,int namespace_only,int transition_ro,const char *expected_fs,int private_scope){
    if(!namespace_only&&(!path_valid(path)||!id))return AVR_INVALID;
    if(!buf||!len||len>MAX_MOUNTINFO||buf[len-1]!='\n'||memchr(buf,0,len))return AVR_UNAVAILABLE;
    uint64_t *ids=malloc(MAX_ROWS*sizeof *ids);if(!ids)return AVR_UNAVAILABLE;
    size_t count=0,pathlen=namespace_only?0:strlen(path);int original=0,alias=0,conflict=0,changed=0,sawroot=0,busy=0,propagating=0;
    int result=AVR_UNAVAILABLE;
    for(size_t pos=0;pos<len;){
        const char *end=memchr(buf+pos,'\n',len-pos);
        if(!end)goto done;
        size_t n=(size_t)(end-(buf+pos));
        if(!n||n>MAX_ROW||count==MAX_ROWS||memchr(buf+pos,'\r',n)||memchr(buf+pos,'\t',n))goto done;
        char line[MAX_ROW+1];memcpy(line,buf+pos,n);line[n]=0;pos+=n+1;
        char *save=NULL,*first=strtok_r(line," ",&save),*parent=strtok_r(NULL," ",&save);
        char *device=strtok_r(NULL," ",&save),*root=strtok_r(NULL," ",&save);
        char *point=strtok_r(NULL," ",&save),*opts=strtok_r(NULL," ",&save);
        uint64_t rowid,parentid,maj,min;
        if(!decimal(first,UINT64_MAX,&rowid)||!rowid||!decimal(parent,UINT64_MAX,&parentid)||!parentid||
           !device||!root||!point||!opts)goto done;
        ids[count++]=rowid;
        char *colon=strchr(device,':');if(!colon)goto done;*colon=0;
        if(!decimal(device,UINT32_MAX,&maj)||!decimal(colon+1,UINT32_MAX,&min))goto done;
        char decoded_root[PATH_MAX],decoded_point[PATH_MAX];
        if(!decode(root,decoded_root)||!decode(point,decoded_point))goto done;
        char *separator;
        while((separator=strtok_r(NULL," ",&save))&&strcmp(separator,"-")){
            if(!disk&&!namespace_only&&!private_scope)continue;
            if(!strcmp(separator,"unbindable"))continue;
            if(!strncmp(separator,"shared:",7)||!strncmp(separator,"master:",7)||!strncmp(separator,"propagate_from:",15)){
                uint64_t value=0;
                if(!decimal(strchr(separator,':')+1,UINT64_MAX,&value)||!value)goto done;
                propagating=1;
            }else goto done;
        }
        if(!separator)goto done;
        char *fs=strtok_r(NULL," ",&save),*source=strtok_r(NULL," ",&save),*super=strtok_r(NULL," ",&save);
        if(!fs||!source||!super||strtok_r(NULL," ",&save))goto done;
        if(!strcmp(decoded_point,"/"))sawroot=1;
        if(namespace_only==1)continue;
        if(namespace_only==2){
            for(size_t i=0;i<members;i++)
                if(maj==disk[i].major&&min==disk[i].minor)busy=1;
            continue;
        }
        int same_device=maj==major&&min==minor;
        if(!same_device&&disk)
            for(size_t i=0;i<members;i++)
                if(maj==disk[i].major&&min==disk[i].minor)busy=1;
        if(rowid==id){
            if(!same_device||strcmp(decoded_point,path)||strcmp(decoded_root,"/")||strcmp(fs,expected_fs)||!(transition_ro?transition_options(opts,super):exact_options(opts,super)))changed=1;
            else original=1;
        }else{
            if(same_device)alias=1;
            if(!strcmp(decoded_point,path)||(!strncmp(decoded_point,path,pathlen)&&decoded_point[pathlen]=='/'))conflict=1;
        }
    }
    if(!sawroot)goto done;
    qsort(ids,count,sizeof *ids,cmp_id);
    for(size_t i=1;i<count;i++)if(ids[i]==ids[i-1])goto done;
    result=changed?AVR_IDENTITY_CHANGED:conflict?AVR_PATH_CONFLICT:alias?AVR_DEVICE_ALIAS:
           propagating?AVR_PROPAGATING:busy?AVR_DISK_BUSY:original?AVR_PRESENT:AVR_ABSENT_SCOPE_ONLY;
done:
    free(ids);return result;
}
static int valid_unmounted_ids(const struct atlas_vfat_device_id *disk,size_t members){
    if(!disk||!members||members>256)return 0;
    for(size_t i=0;i<members;i++){
        if(!disk[i].major)return 0;
        for(size_t j=0;j<i;j++)
            if(disk[i].major==disk[j].major&&disk[i].minor==disk[j].minor)return 0;
    }
    return 1;
}
int atlas_vfat_unmounted_mountinfo_check(const char *buf,size_t len,
    const struct atlas_vfat_device_id *disk,size_t members){
    if(!valid_unmounted_ids(disk,members))return AVR_INVALID;
    return mountinfo_check(buf,len,NULL,0,0,0,disk,members,2,0,"vfat",0);
}
int atlas_vfat_attached_ro_mountinfo_check(const char *buf,size_t len,const char *path,uint64_t id,
    uint32_t major,uint32_t minor,const struct atlas_vfat_device_id *disk,size_t members){
    if(!valid_unmounted_ids(disk,members))return AVR_INVALID;
    int seen=0;for(size_t i=0;i<members;i++)if(disk[i].major==major&&disk[i].minor==minor)seen=1;
    if(!seen)return AVR_INVALID;
    return mountinfo_check(buf,len,path,id,major,minor,disk,members,0,1,"vfat",0);
}
int atlas_vfat_release_mountinfo_check(const char *buf,size_t len,const char *path,uint64_t id,uint32_t major,uint32_t minor){
    return mountinfo_check(buf,len,path,id,major,minor,NULL,0,0,0,"vfat",0);
}
/* Pure internal ext4 candidate scope; caller supplies independently
 * trusted device and mount identity, not guest or label-derived values. */
int atlas_internal_ext4_mountinfo_check(const char *buf,size_t len,uint64_t id,uint32_t major,uint32_t minor){
    if(!id||!major)return AVR_INVALID;
    return mountinfo_check(buf,len,"/run/atlas16/internal",id,major,minor,NULL,0,0,0,"ext4",1);
}
static int current_ns(const atlas_vfat_release *ticket){
    struct stat s,pinned;
    return ticket->ns_fd>=0&&!fstat(ticket->ns_fd,&pinned)&&
        pinned.st_dev==ticket->ns_dev&&pinned.st_ino==ticket->ns_ino&&
        !stat("/proc/self/ns/mnt",&s)&&s.st_dev==ticket->ns_dev&&s.st_ino==ticket->ns_ino;
}
/* Fixed procfs only, EOF required. A partial buffer, oversized namespace
 * or namespace switch is never interpreted as an absent mount. */
static int observe_mode(const atlas_vfat_release *ticket,const struct atlas_vfat_device_id *disk,size_t members,int namespace_only,int transition_ro){
    if(!ticket||(!disk&&members)||(disk&&!members))return AVR_INVALID;
    if(!current_ns(ticket))return AVR_NAMESPACE_CHANGED;
    char *buf=malloc(MAX_MOUNTINFO+1u);if(!buf)return AVR_UNAVAILABLE;
    int result=AVR_UNAVAILABLE,fd=open("/proc/self/mountinfo",O_RDONLY|O_CLOEXEC|O_NONBLOCK);
    if(fd<0)goto done;
    if(disk||namespace_only){
        struct statfs fs;
        if(fstatfs(fd,&fs)||(unsigned long)fs.f_type!=PROC_SUPER_MAGIC){close(fd);goto done;}
    }
    size_t n=0;unsigned interrupted=0;
    while(n<=MAX_MOUNTINFO){
        ssize_t got=read(fd,buf+n,MAX_MOUNTINFO+1u-n);
        if(got<0&&errno==EINTR&&interrupted++<7)continue;
        if(got<0)break;
        if(!got){
            if(!current_ns(ticket))result=AVR_NAMESPACE_CHANGED;
            else result=mountinfo_check(buf,n,ticket->path,ticket->id,ticket->major,ticket->minor,disk,members,namespace_only,transition_ro,"vfat",0);
            break;
        }
        interrupted=0;n+=(size_t)got;
    }
    close(fd);
done:
    free(buf);return result;
}
int atlas_vfat_attached_ro_observe_scope(const atlas_vfat_release *ticket,
    const struct atlas_vfat_device_id *disk,size_t members){
    if(!ticket||!valid_unmounted_ids(disk,members))return AVR_INVALID;
    int seen=0;for(size_t i=0;i<members;i++)if(disk[i].major==ticket->major&&disk[i].minor==ticket->minor)seen=1;
    if(!seen)return AVR_INVALID;
    return observe_mode(ticket,disk,members,0,1);
}
int atlas_vfat_release_observe_scope(const atlas_vfat_release *ticket,const struct atlas_vfat_device_id *disk,size_t members){
    return observe_mode(ticket,disk,members,0,0);
}
int atlas_vfat_unmounted_observe_scope(const atlas_vfat_release *ticket,
    const struct atlas_vfat_device_id *disk,size_t members){
    if(!valid_unmounted_ids(disk,members))return AVR_INVALID;
    return observe_mode(ticket,disk,members,2,0);
}
int atlas_vfat_private_namespace(const atlas_vfat_release *ticket){
    return observe_mode(ticket,NULL,0,1,0)==AVR_ABSENT_SCOPE_ONLY;
}
static int observe_internal(const atlas_vfat_release *ticket){
    return atlas_vfat_release_observe_scope(ticket,NULL,0);
}
static struct atlas_vfat_exchange_result res(int code,int error){
    return (struct atlas_vfat_exchange_result){code,error,AVX_EJECT};
}
struct atlas_vfat_exchange_result atlas_vfat_exchange_prepare_release(
    atlas_vfat_mount **mount,atlas_vfat_exchange **exchange,atlas_vfat_release_ready_fn ready,void *ctx,atlas_vfat_release **out){
    if(out)*out=NULL;
    if(!out||!mount||!exchange||!ready||!atlas_vfat_exchange_matches_mount(*exchange,*mount))return res(AVX_INVALID,EINVAL);
    if(ready(ctx)!=1)return res(AVX_BUSY,EBUSY);
    atlas_vfat_release *ticket=calloc(1,sizeof *ticket);if(!ticket)return res(AVX_IO,ENOMEM);
    ticket->ns_fd=-1;
    int rc=atlas_vfat_mount_release_identity(*mount,ticket);
    if(rc!=AVM_OK){atlas_vfat_release_close(ticket);return res(AVX_LOST,ESTALE);}
    // Keep an nsfs reference, not a removable-volume descriptor. Prevent
    // namespace identity reuse while the ticket is being checked.
    ticket->ns_fd=open("/proc/self/ns/mnt",O_RDONLY|O_CLOEXEC);
    if(observe_internal(ticket)!=AVR_PRESENT){atlas_vfat_release_close(ticket);return res(AVX_RECOVERY,ESTALE);}
    struct atlas_vfat_exchange_result z=atlas_vfat_exchange_prepare_eject(*exchange);
    if(z.code!=AVX_OK){atlas_vfat_release_close(ticket);return z;}
    // The exchange descriptor is now closed. Verify both the independently
    // trusted drain and original namespace again before consuming ownership.
    if(ready(ctx)!=1||atlas_vfat_mount_check(*mount)!=AVM_OK||observe_internal(ticket)!=AVR_PRESENT){
        atlas_vfat_release_close(ticket);return res(AVX_UNKNOWN,ESTALE);
    }
    atlas_vfat_exchange_close(*exchange);*exchange=NULL;
    atlas_vfat_mount_close(*mount);*mount=NULL;
    ticket->prepared=1;*out=ticket;return res(AVX_OK,0);
}
int atlas_vfat_release_observe(const atlas_vfat_release *ticket){
    return ticket&&ticket->prepared?observe_internal(ticket):AVR_NOT_PREPARED;
}
int atlas_vfat_release_precheck(const atlas_vfat_release *ticket){return atlas_vfat_release_observe(ticket);}
void atlas_vfat_release_close(atlas_vfat_release *ticket){if(ticket){if(ticket->ns_fd>=0)close(ticket->ns_fd);free(ticket);}}
const char *atlas_vfat_release_description(int status){
    switch(status){
        case AVR_PRESENT:return "Original mount still present, no conflicting alias in this namespace";
        case AVR_ABSENT_SCOPE_ONLY:return "Original mount absent in this namespace only; physical removal unverified";
        case AVR_DEVICE_ALIAS:return "Another mount of the same partition is present";
        case AVR_PATH_CONFLICT:return "Replacement or descendant mount at the original path";
        case AVR_IDENTITY_CHANGED:return "Original mount identity or options changed; inspect";
        case AVR_UNAVAILABLE:return "Incomplete or invalid mount evidence";
        case AVR_NAMESPACE_CHANGED:return "Mount namespace changed or unavailable";
        case AVR_NOT_PREPARED:return "No successfully prepared release ticket";
        default:return "Invalid release evidence argument";
    }
}
