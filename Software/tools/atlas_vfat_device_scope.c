#define _GNU_SOURCE
#include "atlas_vfat_device_scope.h"
#include "atlas_vfat_device_scope_internal.h"
#include "atlas_sd_layout_live.h"
#include "atlas_vfat_release_internal.h"
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/magic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/statfs.h>
#include <unistd.h>

#define MAX_MEMBERS 256u
#define MAX_ENTRIES 8192u
#define ATTR_CAP 96u
struct member {
    struct atlas_vfat_device_id id;
    uint64_t partition,start,size;
    dev_t st_dev;
    ino_t ino;
};
struct disk_inventory {
    uint64_t diskseq;
    size_t count;
    struct member members[MAX_MEMBERS];
};
struct atlas_vfat_device_scope {
    atlas_vfat_release original;
    struct disk_inventory inventory;
};
static int same_id(struct atlas_vfat_device_id a,struct atlas_vfat_device_id b){
    return a.major==b.major&&a.minor==b.minor;
}
static int sysfs_fd(int fd,struct stat *s){
    struct statfs fs;
    return fd>=0&&!fstat(fd,s)&&!fstatfs(fd,&fs)&&(unsigned long)fs.f_type==SYSFS_MAGIC;
}
static int decimal(const char *s,uint64_t limit,uint64_t *out){
    if(!s||!*s)return 0;
    uint64_t n=0;
    for(;*s;s++){
        if(*s<'0'||*s>'9')return 0;
        unsigned d=(unsigned)(*s-'0');
        if(d>limit||n>(limit-d)/10)return 0;
        n=n*10+d;
    }
    *out=n;return 1;
}
/* EOF required; no oversized, truncated or binary attributes. Returns 1
 * present, 0 absent, -1 malformed/other failure. */
static int attribute(int fd,const char *name,char out[ATTR_CAP]){
    int a=openat(fd,name,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
    if(a<0)return errno==ENOENT?0:-1;
    struct stat s,parent;
    size_t n=0;unsigned interrupted=0;int result=-1;
    if(!sysfs_fd(a,&s)||!S_ISREG(s.st_mode)||fstat(fd,&parent)||s.st_dev!=parent.st_dev)goto done;
    while(n<ATTR_CAP){
        ssize_t got=read(a,out+n,ATTR_CAP-n);
        if(got<0&&errno==EINTR&&interrupted++<7)continue;
        if(got<0)break;
        if(!got){
            if(n&&out[n-1]=='\n'&&!memchr(out,0,n)&&!memchr(out,'\n',n-1)){
                out[n-1]=0;result=1;
            }
            break;
        }
        n+=(size_t)got;interrupted=0;
    }
done:
    close(a);return result;
}
static int attr_number(int fd,const char *name,uint64_t *value){
    char a[ATTR_CAP];
    return attribute(fd,name,a)==1&&decimal(a,UINT64_MAX,value);
}
static int attr_dev(int fd,struct atlas_vfat_device_id *id){
    char a[ATTR_CAP];uint64_t major,minor;
    if(attribute(fd,"dev",a)!=1)return 0;
    char *colon=strchr(a,':');if(!colon)return 0;*colon=0;
    if(!decimal(a,UINT32_MAX,&major)||!decimal(colon+1,UINT32_MAX,&minor))return 0;
    id->major=(uint32_t)major;id->minor=(uint32_t)minor;return 1;
}
static int open_dev(struct atlas_vfat_device_id id){
    char path[80];
    int n=snprintf(path,sizeof path,"/sys/dev/block/%u:%u",id.major,id.minor);
    if(n<=0||(size_t)n>=sizeof path){errno=EINVAL;return -1;}
    /* The only permitted symlink is the kernel's sysfs device-number
     * lookup. Verify sysfs type and the dev attribute after opening. */
    return open(path,O_RDONLY|O_DIRECTORY|O_CLOEXEC);
}
static int canonical_member(int fd,struct member *member){
    struct stat s,link_s;
    if(!sysfs_fd(fd,&s)||!S_ISDIR(s.st_mode)||!attr_dev(fd,&member->id))return 0;
    int link=open_dev(member->id);
    if(link<0)return 0;
    int ok=sysfs_fd(link,&link_s)&&s.st_dev==link_s.st_dev&&s.st_ino==link_s.st_ino;
    close(link);
    if(ok){member->st_dev=s.st_dev;member->ino=s.st_ino;}
    return ok;
}
static int empty_directory(int fd,const char *name){
    int d=openat(fd,name,O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);
    struct stat s,parent;
    if(d<0)return -1;
    if(!sysfs_fd(d,&s)||fstat(fd,&parent)||s.st_dev!=parent.st_dev){close(d);return -1;}
    DIR *dir=fdopendir(d);if(!dir){close(d);return -1;}
    int result=1;
    for(;;){
        errno=0;struct dirent *e=readdir(dir);
        if(!e){if(errno)result=-1;break;}
        if(strcmp(e->d_name,".")&&strcmp(e->d_name,"..")){result=0;break;}
    }
    closedir(dir);return result;
}
static int member_cmp(const void *a,const void *b){
    const struct member *x=a,*y=b;
    if(x->id.major!=y->id.major)return x->id.major<y->id.major?-1:1;
    return x->id.minor<y->id.minor?-1:x->id.minor>y->id.minor?1:0;
}
static int member_same(const struct member *a,const struct member *b){
    return same_id(a->id,b->id)&&a->partition==b->partition&&a->start==b->start&&
           a->size==b->size&&a->st_dev==b->st_dev&&a->ino==b->ino;
}
static int inventory_same(const struct disk_inventory *a,const struct disk_inventory *b){
    if(a->diskseq!=b->diskseq||a->count!=b->count)return 0;
    for(size_t i=0;i<a->count;i++)if(!member_same(a->members+i,b->members+i))return 0;
    return 1;
}
static int capture_inventory_mode(struct atlas_vfat_device_id selected,struct disk_inventory *out,int whole_layout){
    memset(out,0,sizeof *out);
    int target=open_dev(selected);
    if(target<0)return errno==ENOENT?AVDS_CHANGED:AVDS_UNAVAILABLE;
    int disk=-1,listfd=-1,result=AVDS_UNAVAILABLE;
    DIR *dir=NULL;struct member target_mem={0},parent={0};
    char part[ATTR_CAP];
    if(!canonical_member(target,&target_mem)||!same_id(target_mem.id,selected))goto done;
    int has_part=attribute(target,"partition",part);
    if(has_part<0||(has_part&&(!decimal(part,UINT32_MAX,&target_mem.partition)||!target_mem.partition)))goto done;
    if(!attr_number(target,"size",&target_mem.size)||!target_mem.size)goto done;
    if(has_part&&!attr_number(target,"start",&target_mem.start))goto done;
    disk=openat(target,has_part?"..":".",O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);
    if(disk<0||!canonical_member(disk,&parent)||attribute(disk,"partition",part)!=0||
       !attr_number(disk,"diskseq",&out->diskseq)||!out->diskseq||
       !attr_number(disk,"size",&parent.size)||!parent.size||
       (has_part&&same_id(parent.id,target_mem.id)))goto done;
    int holders=empty_directory(disk,"holders"),slaves=empty_directory(disk,"slaves");
    if(holders<0||slaves<0)goto done;
    if(!holders||!slaves){result=AVDS_BUSY;goto done;}
    out->members[out->count++]=parent;
    listfd=openat(disk,".",O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);
    if(listfd<0)goto done;
    dir=fdopendir(listfd);if(!dir)goto done;listfd=-1;
    size_t entries=0;int seen_target=!has_part&&member_same(&parent,&target_mem);
    for(;;){
        errno=0;struct dirent *e=readdir(dir);
        if(!e){if(errno)goto done;break;}
        if(!strcmp(e->d_name,".")||!strcmp(e->d_name,".."))continue;
        if(++entries>MAX_ENTRIES)goto done;
        struct stat ent;
        if(fstatat(disk,e->d_name,&ent,AT_SYMLINK_NOFOLLOW))goto done;
        if(!S_ISDIR(ent.st_mode))continue;
        int child=openat(disk,e->d_name,O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);
        if(child<0)goto done;
        struct member m={0};struct stat cs;
        int valid=sysfs_fd(child,&cs)&&cs.st_dev==ent.st_dev&&cs.st_ino==ent.st_ino&&cs.st_dev==parent.st_dev;
        int hp=valid?attribute(child,"partition",part):-1;
        if(hp==0){
            /* The disk also contains queue/, power/, holders/, etc. An
             * actual block member must not disappear as a nonpartition. */
            if(attribute(child,"dev",part)!=0)hp=-1;
            close(child);if(hp<0)goto done;continue;
        }
        valid=hp==1&&decimal(part,UINT32_MAX,&m.partition)&&m.partition&&
                canonical_member(child,&m)&&attr_number(child,"start",&m.start)&&
                attr_number(child,"size",&m.size)&&m.size&&m.start<=parent.size&&m.size<=parent.size-m.start;
        int hold=valid?empty_directory(child,"holders"):-1;
        close(child);
        if(!valid||hold<0||out->count==MAX_MEMBERS)goto done;
        if(!hold){result=AVDS_BUSY;goto done;}
        for(size_t i=0;i<out->count;i++){
            if(same_id(out->members[i].id,m.id)||out->members[i].partition==m.partition)goto done;
        }
        if(same_id(m.id,selected)){if(seen_target||!member_same(&m,&target_mem))goto done;seen_target=1;}
        out->members[out->count++]=m;
    }
    if(!seen_target)goto done;
    /* A whole-device filesystem overlapping enumerated partitions is
     * not this conservative exchange profile. */
    if(!has_part&&out->count>1&&!whole_layout){result=AVDS_BUSY;goto done;}
    if(whole_layout&&has_part)goto done;
    uint64_t last_seq=0;
    if(!attr_number(disk,"diskseq",&last_seq)||last_seq!=out->diskseq)goto done;
    qsort(out->members,out->count,sizeof out->members[0],member_cmp);
    result=AVDS_PRESENT;
done:
    if(dir)closedir(dir);
    if(listfd>=0)close(listfd);
    if(disk>=0)close(disk);
    close(target);return result;
}
static int capture_inventory(struct atlas_vfat_device_id selected,struct disk_inventory *out){
    return capture_inventory_mode(selected,out,0);
}
/* Separate data-layout observation only. Do not relax the existing
 * whole-disk exchange/release policy. Extract all four child identities
 * from the same canonical parent inventory, ordered by partition index. */
int atlas_sd_layout_inventory(struct atlas_sd_device d,uint64_t seq,
                              uint64_t sectors,struct atlas_sd_layout_evidence *e){
    if(!e)return 0;
    memset(e,0,sizeof *e);
    struct disk_inventory inv;
    const struct atlas_vfat_device_id selected={d.major,d.minor};
    if(!d.major||!seq||!sectors||capture_inventory_mode(selected,&inv,1)!=AVDS_PRESENT||
       inv.diskseq!=seq||inv.count!=5)return 0;
    unsigned seen=0,parent=0;
    for(size_t i=0;i<inv.count;i++){
        const struct member *m=inv.members+i;
        if(!m->partition){
            if(parent++||!same_id(m->id,selected)||m->size!=sectors)return 0;
            continue;
        }
        if(m->partition>4)return 0;
        unsigned index=(unsigned)m->partition-1;
        if(seen&(1u<<index))return 0;
        seen|=1u<<index;
        e->parts[index]=(struct atlas_sd_layout_part){.index=index+1,
            .device={m->id.major,m->id.minor},.parent=d,.start=m->start,.size=m->size};
    }
    if(parent!=1||seen!=15)return 0;
    e->disk=d;e->diskseq=seq;e->part_count=4;e->sector_bytes=512;e->total_sectors=sectors;
    return 1;
}
/* Conservative profile refuses active swap globally (even unrelated):
 * swapfiles/device mappings can be outside the visible mount table. */
static int swaps_clear(void){
    int fd=open("/proc/swaps",O_RDONLY|O_CLOEXEC|O_NONBLOCK);
    if(fd<0)return AVDS_UNAVAILABLE;
    struct statfs fs;
    if(fstatfs(fd,&fs)||(unsigned long)fs.f_type!=PROC_SUPER_MAGIC){close(fd);return AVDS_UNAVAILABLE;}
    char buf[4096];size_t n=0;unsigned interrupted=0;int result=AVDS_UNAVAILABLE;
    while(n<sizeof buf){
        ssize_t got=read(fd,buf+n,sizeof buf-n);
        if(got<0&&errno==EINTR&&interrupted++<7)continue;
        if(got<0)break;
        if(!got){
            if(!n||buf[n-1]!='\n'||memchr(buf,0,n))break;
            char *line=memchr(buf,'\n',n);*line=0;
            char *save=NULL,*names[]={"Filename","Type","Size","Used","Priority"};
            int valid=1;
            for(size_t i=0;i<sizeof names/sizeof names[0];i++){
                char *word=strtok_r(i?NULL:buf," \t",&save);
                if(!word||strcmp(word,names[i])){valid=0;break;}
            }
            if(valid&&!strtok_r(NULL," \t",&save))result=(size_t)(line-buf)+1==n?AVDS_PRESENT:AVDS_SWAP_ACTIVE;
            break;
        }
        n+=(size_t)got;interrupted=0;
    }
    close(fd);return result;
}
static int same_ticket(const atlas_vfat_release *a,const atlas_vfat_release *b){
    return a&&b&&a->admission&&a->admission==b->admission&&a->id==b->id&&a->major==b->major&&a->minor==b->minor&&
           a->ns_dev==b->ns_dev&&a->ns_ino==b->ns_ino&&!strcmp(a->path,b->path);
}
static int observation(const atlas_vfat_release *ticket,const struct disk_inventory *inventory){
    struct atlas_vfat_device_id ids[MAX_MEMBERS];
    for(size_t i=0;i<inventory->count;i++)ids[i]=inventory->members[i].id;
    switch(atlas_vfat_release_observe_scope(ticket,ids,inventory->count)){
        case AVR_PRESENT:return AVDS_PRESENT;
        case AVR_ABSENT_SCOPE_ONLY:return AVDS_ABSENT_SCOPE_ONLY;
        case AVR_DEVICE_ALIAS:case AVR_DISK_BUSY:return AVDS_BUSY;
        case AVR_PROPAGATING:return AVDS_PROPAGATING;
        case AVR_IDENTITY_CHANGED:case AVR_PATH_CONFLICT:case AVR_NAMESPACE_CHANGED:return AVDS_CHANGED;
        default:return AVDS_UNAVAILABLE;
    }
}
static int verified_scope(const atlas_vfat_device_scope *scope,const atlas_vfat_release *ticket){
    if(!same_ticket(&scope->original,ticket))return AVDS_CHANGED;
    struct disk_inventory now;
    struct atlas_vfat_device_id selected={ticket->major,ticket->minor};
    int observed=AVDS_UNAVAILABLE;
    for(unsigned i=0;i<2;i++){
        int rc=capture_inventory(selected,&now);
        if(rc!=AVDS_PRESENT)return rc;
        if(!inventory_same(&scope->inventory,&now))return AVDS_CHANGED;
        rc=swaps_clear();if(rc!=AVDS_PRESENT)return rc;
        rc=observation(ticket,&now);
        if(rc!=AVDS_PRESENT&&rc!=AVDS_ABSENT_SCOPE_ONLY)return rc;
        if(i&&rc!=observed)return AVDS_CHANGED;
        observed=rc;
    }
    /* Always verify the original identity after both mount observations,
     * not merely before the final kernel read. */
    int rc=capture_inventory(selected,&now);
    if(rc!=AVDS_PRESENT)return rc;
    return inventory_same(&scope->inventory,&now)?observed:AVDS_CHANGED;
}
int atlas_vfat_device_scope_open(atlas_vfat_mount *mount,atlas_vfat_device_scope **out){
    if(!out)return AVDS_UNAVAILABLE;
    *out=NULL;
    atlas_vfat_device_scope *scope=calloc(1,sizeof *scope);if(!scope)return AVDS_UNAVAILABLE;
    scope->original.ns_fd=-1;
    if(atlas_vfat_mount_release_identity(mount,&scope->original)!=AVM_OK){
        atlas_vfat_device_scope_close(scope);return AVDS_CHANGED;
    }
    scope->original.ns_fd=open("/proc/self/ns/mnt",O_RDONLY|O_CLOEXEC);
    struct atlas_vfat_device_id selected={scope->original.major,scope->original.minor};
    int rc=capture_inventory(selected,&scope->inventory);
    if(rc==AVDS_PRESENT)rc=verified_scope(scope,&scope->original);
    if(rc==AVDS_ABSENT_SCOPE_ONLY)rc=AVDS_CHANGED;
    if(rc==AVDS_PRESENT&&atlas_vfat_mount_check(mount)!=AVM_OK)rc=AVDS_CHANGED;
    if(rc!=AVDS_PRESENT){atlas_vfat_device_scope_close(scope);return rc;}
    *out=scope;return rc;
}
int atlas_vfat_device_scope_check(const atlas_vfat_device_scope *scope,const atlas_vfat_release *ticket){
    if(!scope||!ticket||!ticket->prepared)return AVDS_NOT_PREPARED;
    /* The separate pinned namespace is retained from the live mount
     * admission. A release ticket from another admission cannot match. */
    struct stat ns;
    if(scope->original.ns_fd<0||fstat(scope->original.ns_fd,&ns)||
       ns.st_dev!=scope->original.ns_dev||ns.st_ino!=scope->original.ns_ino)return AVDS_CHANGED;
    return verified_scope(scope,ticket);
}
static void put32(uint8_t *p,uint32_t v){for(unsigned n=0;n<4;n++)p[n]=(uint8_t)(v>>(8*n));}
static void put64(uint8_t *p,uint64_t v){for(unsigned n=0;n<8;n++)p[n]=(uint8_t)(v>>(8*n));}
static void inventory_wire(const struct disk_inventory *inventory,uint32_t major,uint32_t minor,
    uint8_t out[ATLAS_VFAT_SCOPE_WIRE_MAX],size_t *count){
    put64(out,inventory->diskseq);put32(out+8,(uint32_t)inventory->count);put32(out+12,major);put32(out+16,minor);
    for(size_t n=0;n<inventory->count;n++){
        const struct member *m=inventory->members+n;uint8_t *p=out+20+n*48;
        put32(p,m->id.major);put32(p+4,m->id.minor);put64(p+8,m->partition);put64(p+16,m->start);
        put64(p+24,m->size);put64(p+32,(uint64_t)m->st_dev);put64(p+40,(uint64_t)m->ino);
    }
    *count=20+inventory->count*48;
}
int atlas_vfat_device_scope_live_wire(const atlas_vfat_device_scope *scope,atlas_vfat_mount *mount,int fd,
    uint8_t out[ATLAS_VFAT_SCOPE_WIRE_MAX],size_t *count){
    if(count)*count=0;
    if(out)memset(out,0,ATLAS_VFAT_SCOPE_WIRE_MAX);
    if(!scope||!mount||fd<0||!out||!count)return AVDS_UNAVAILABLE;
    if(atlas_vfat_mount_guard(mount,fd))return AVDS_CHANGED;
    atlas_vfat_release current;
    if(atlas_vfat_mount_release_identity(mount,&current)!=AVM_OK)return AVDS_CHANGED;
    if(!same_ticket(&scope->original,&current))return AVDS_CHANGED;
    int rc=verified_scope(scope,&scope->original);if(rc!=AVDS_PRESENT)return rc==AVDS_ABSENT_SCOPE_ONLY?AVDS_CHANGED:rc;
    if(atlas_vfat_mount_guard(mount,fd))return AVDS_CHANGED;
    /* The original process admission remains required above, but is not
     * included in the persistent same-boot disk identity. Do not equate
     * an admission counter or mount ID with a device identity. */
    inventory_wire(&scope->inventory,current.major,current.minor,out,count);return AVDS_PRESENT;
}
void atlas_vfat_device_scope_close(atlas_vfat_device_scope *scope){
    if(scope){if(scope->original.ns_fd>=0)close(scope->original.ns_fd);free(scope);}
}
const char *atlas_vfat_device_scope_description(int code){
    switch(code){
        case AVDS_PRESENT:return "Original mount and exact disk inventory present in captured namespace";
        case AVDS_ABSENT_SCOPE_ONLY:return "Disk and partition mounts absent in captured namespace only; physical removal unverified";
        case AVDS_BUSY:return "Another disk member mount or block-layer holder/slave is present";
        case AVDS_PROPAGATING:return "Shared/slave mount namespace; unmount propagation not excluded";
        case AVDS_CHANGED:return "Original disk, partition, mount or namespace identity changed";
        case AVDS_SWAP_ACTIVE:return "Active swap detected; exclusive exchange profile not qualified";
        case AVDS_NOT_PREPARED:return "Require live device scope and prepared release ticket";
        default:return "Complete kernel device or mount evidence unavailable";
    }
}

/* Unlike a release ticket, this witness starts with no mount at all.
 * It carries only pinned namespace and exact whole-disk inventory.
 * Missing, busy, changed, or ambiguous observations fence it. */
struct atlas_vfat_unmounted_scope {
    atlas_vfat_release ns;
    struct atlas_vfat_device_id selected;
    struct disk_inventory inventory;
    uint64_t attached_id;
    char attached_path[PATH_MAX];
    int failed,attached_rw,released;
};
static int unmounted_observation(const atlas_vfat_unmounted_scope *s){
    struct atlas_vfat_device_id ids[MAX_MEMBERS];
    for(size_t i=0;i<s->inventory.count;i++)ids[i]=s->inventory.members[i].id;
    switch(atlas_vfat_unmounted_observe_scope(&s->ns,ids,s->inventory.count)){
        case AVR_ABSENT_SCOPE_ONLY:return AVDS_ABSENT_SCOPE_ONLY;
        case AVR_DISK_BUSY:case AVR_DEVICE_ALIAS:return AVDS_BUSY;
        case AVR_PROPAGATING:return AVDS_PROPAGATING;
        case AVR_NAMESPACE_CHANGED:return AVDS_CHANGED;
        default:return AVDS_UNAVAILABLE;
    }
}
static int unmounted_verify(const atlas_vfat_unmounted_scope *s){
    struct disk_inventory now;
    for(unsigned i=0;i<2;i++){
        int rc=capture_inventory(s->selected,&now);
        if(rc!=AVDS_PRESENT)return rc;
        if(!inventory_same(&s->inventory,&now))return AVDS_CHANGED;
        rc=swaps_clear();if(rc!=AVDS_PRESENT)return rc;
        rc=unmounted_observation(s);if(rc!=AVDS_ABSENT_SCOPE_ONLY)return rc;
    }
    int rc=capture_inventory(s->selected,&now);
    if(rc!=AVDS_PRESENT)return rc;
    if(!inventory_same(&s->inventory,&now))return AVDS_CHANGED;
    /* Check namespace and no mounted member last, after final inventory. */
    return unmounted_observation(s);
}
int atlas_vfat_unmounted_scope_open(uint32_t maj,uint32_t min,uint64_t diskseq,
    uint64_t bytes,atlas_vfat_unmounted_scope **out){
    if(!out)return AVDS_UNAVAILABLE;
    *out=NULL;
    if(!maj||!diskseq||!bytes||bytes%512)return AVDS_UNAVAILABLE;
    atlas_vfat_unmounted_scope *s=calloc(1,sizeof *s);if(!s)return AVDS_UNAVAILABLE;
    s->ns.ns_fd=-1;s->selected=(struct atlas_vfat_device_id){maj,min};
    s->ns.ns_fd=open("/proc/self/ns/mnt",O_RDONLY|O_CLOEXEC);
    struct stat ns;struct statfs fs;
    int rc=AVDS_UNAVAILABLE;
    if(s->ns.ns_fd<0||fstat(s->ns.ns_fd,&ns)||fstatfs(s->ns.ns_fd,&fs)||
        (unsigned long)fs.f_type!=NSFS_MAGIC)goto fail;
    s->ns.ns_dev=ns.st_dev;s->ns.ns_ino=ns.st_ino;
    rc=capture_inventory(s->selected,&s->inventory);
    if(rc!=AVDS_PRESENT)goto fail;
    if(s->inventory.diskseq!=diskseq){rc=AVDS_CHANGED;goto fail;}
    int exact=0;
    for(size_t i=0;i<s->inventory.count;i++)
        if(same_id(s->selected,s->inventory.members[i].id)&&
           s->inventory.members[i].size==bytes/512)exact=1;
    if(!exact){rc=AVDS_CHANGED;goto fail;}
    rc=unmounted_verify(s);
    if(rc!=AVDS_ABSENT_SCOPE_ONLY)goto fail;
    *out=s;return rc;
fail:
    atlas_vfat_unmounted_scope_close(s);return rc;
}
int atlas_vfat_unmounted_scope_check(atlas_vfat_unmounted_scope *s){
    if(!s)return AVDS_UNAVAILABLE;
    if(s->failed)return s->failed;
    if(s->attached_id){s->failed=AVDS_CHANGED;return s->failed;}
    int rc=unmounted_verify(s);
    if(rc!=AVDS_ABSENT_SCOPE_ONLY)s->failed=rc;
    return rc;
}
static int unmounted_observe_attached(atlas_vfat_unmounted_scope *s,
    const char *path,uint64_t mount_id,int rw){
    if(!s)return AVDS_UNAVAILABLE;
    if(s->failed)return s->failed;
    if(!path||!mount_id||strnlen(path,PATH_MAX)>=PATH_MAX||
       s->released||(rw&&!s->attached_id)||(!rw&&s->attached_rw)||
       (s->attached_id&&(s->attached_id!=mount_id||strcmp(s->attached_path,path)))){
        s->failed=AVDS_CHANGED;return s->failed;
    }
    atlas_vfat_release observed=s->ns;
    observed.id=mount_id;observed.major=s->selected.major;observed.minor=s->selected.minor;
    memcpy(observed.path,path,strlen(path)+1);
    /* Deliberately no prepared flag or admission serial. The temporary
     * parser ticket is only a namespace/mount observation. */
    struct atlas_vfat_device_id ids[MAX_MEMBERS];
    for(size_t i=0;i<s->inventory.count;i++)ids[i]=s->inventory.members[i].id;
    struct disk_inventory now;int rc=AVDS_UNAVAILABLE;
    for(unsigned i=0;i<2;++i){
        rc=capture_inventory(s->selected,&now);
        if(rc!=AVDS_PRESENT)goto fail;
        if(!inventory_same(&s->inventory,&now)){rc=AVDS_CHANGED;goto fail;}
        rc=swaps_clear();if(rc!=AVDS_PRESENT)goto fail;
        int observed_rc=rw?atlas_vfat_release_observe_scope(&observed,ids,s->inventory.count):
                            atlas_vfat_attached_ro_observe_scope(&observed,ids,s->inventory.count);
        switch(observed_rc){
        case AVR_PRESENT:break;
        case AVR_DEVICE_ALIAS:case AVR_DISK_BUSY:rc=AVDS_BUSY;goto fail;
        case AVR_PROPAGATING:rc=AVDS_PROPAGATING;goto fail;
        case AVR_ABSENT_SCOPE_ONLY:case AVR_IDENTITY_CHANGED:case AVR_PATH_CONFLICT:
        case AVR_NAMESPACE_CHANGED:rc=AVDS_CHANGED;goto fail;
        default:rc=AVDS_UNAVAILABLE;goto fail;
        }
    }
    rc=capture_inventory(s->selected,&now);if(rc!=AVDS_PRESENT)goto fail;
    if(!inventory_same(&s->inventory,&now)){rc=AVDS_CHANGED;goto fail;}
    int last=rw?atlas_vfat_release_observe_scope(&observed,ids,s->inventory.count):
                atlas_vfat_attached_ro_observe_scope(&observed,ids,s->inventory.count);
    if(last!=AVR_PRESENT){
        rc=AVDS_CHANGED;goto fail;
    }
    s->attached_id=mount_id;memcpy(s->attached_path,path,strlen(path)+1);
    if(rw)s->attached_rw=1;
    return AVDS_PRESENT;
fail:
    s->failed=rc;return rc;
}
int atlas_vfat_unmounted_scope_observe_attached_ro(atlas_vfat_unmounted_scope *s,
    const char *path,uint64_t mount_id){return unmounted_observe_attached(s,path,mount_id,0);}
int atlas_vfat_unmounted_scope_observe_attached_rw(atlas_vfat_unmounted_scope *s,
    const char *path,uint64_t mount_id){return unmounted_observe_attached(s,path,mount_id,1);}
int atlas_vfat_unmounted_scope_live_wire(atlas_vfat_unmounted_scope *s,atlas_vfat_mount *mount,int fd,
    uint8_t out[ATLAS_VFAT_SCOPE_WIRE_MAX],size_t *count){
    if(count)*count=0;
    if(out)memset(out,0,ATLAS_VFAT_SCOPE_WIRE_MAX);
    if(!s||!mount||fd<0||!out||!count)return AVDS_UNAVAILABLE;
    if(s->failed)return s->failed;
    if(!s->attached_rw||s->released||atlas_vfat_mount_guard(mount,fd)){
        if(!s->failed)s->failed=AVDS_CHANGED;
        return s->failed;
    }
    atlas_vfat_release current;
    if(atlas_vfat_mount_release_identity(mount,&current)!=AVM_OK||!current.admission||
       current.id!=s->attached_id||current.major!=s->selected.major||current.minor!=s->selected.minor||
       current.ns_dev!=s->ns.ns_dev||current.ns_ino!=s->ns.ns_ino||strcmp(current.path,s->attached_path)){
        if(!s->failed)s->failed=AVDS_CHANGED;
        return s->failed;
    }
    int rc=atlas_vfat_unmounted_scope_observe_attached_rw(s,current.path,current.id);
    if(rc!=AVDS_PRESENT)return rc;
    if(atlas_vfat_mount_guard(mount,fd)){
        if(!s->failed)s->failed=AVDS_CHANGED;
        return s->failed;
    }
    inventory_wire(&s->inventory,current.major,current.minor,out,count);return AVDS_PRESENT;
}
int atlas_vfat_unmounted_scope_observe_unmounted(atlas_vfat_unmounted_scope *s){
    if(!s)return AVDS_UNAVAILABLE;
    if(s->failed)return s->failed;
    if(!s->attached_id)return s->failed=AVDS_CHANGED;
    int rc=unmounted_verify(s);
    if(rc!=AVDS_ABSENT_SCOPE_ONLY)return s->failed=rc;
    s->released=1;return rc;
}
void atlas_vfat_unmounted_scope_close(atlas_vfat_unmounted_scope *s){
    if(s){if(s->ns.ns_fd>=0)close(s->ns.ns_fd);free(s);}
}
