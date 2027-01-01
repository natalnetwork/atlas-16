#define _GNU_SOURCE
#include "atlas_vfat_intent.h"
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/magic.h>
#include <openssl/crypto.h>
#include <openssl/evp.h>
#include <stdio.h>
#include <string.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <sys/statfs.h>
#include <unistd.h>
#define RECORD "INTENT.AVI"
enum {WIRE=184,CHECK=152};
static const unsigned char magic[8]={'A','T','V','F','I','1',0,0};
static const unsigned char new_magic[8]={'A','T','V','F','I','2',0,0};
struct scope {int fd;dev_t device;atlas_vfat_exchange_guard_fn guard;void *ctx;};
static int zero(const void *p,size_t n){const uint8_t *b=p;for(size_t i=0;i<n;i++)if(b[i])return 0;return 1;}
static int hash(const void *p,size_t n,uint8_t out[32]){unsigned k=0;return EVP_Digest(p,n,out,&k,EVP_sha256(),NULL)==1&&k==32;}
static void wr32(uint8_t *p,uint32_t v){for(int i=0;i<4;i++)p[i]=(uint8_t)(v>>(i*8));}
static uint32_t rd32(const uint8_t *p){uint32_t v=0;for(int i=0;i<4;i++)v|=(uint32_t)p[i]<<(8*i);return v;}
static int name_ok(const char name[13]){
    const char *end=memchr(name,0,13);if(!end||end==name||!zero(end,13-(size_t)(end-name)))return 0;
    unsigned stem=0,ext=0;int dot=0;
    for(const char *p=name;p<end;p++){
        char c=*p;
        if(c=='.'){if(dot||!stem)return 0;dot=1;continue;}
        if(!((c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='_'||c=='-'))return 0;
        if(dot){if(++ext>3)return 0;}else if(++stem>8)return 0;
    }
    if(dot&&!ext)return 0;
    if((stem==3&&(!memcmp(name,"CON",3)||!memcmp(name,"PRN",3)||!memcmp(name,"AUX",3)||!memcmp(name,"NUL",3)))||
       (stem==4&&(!memcmp(name,"COM",3)||!memcmp(name,"LPT",3))&&name[3]>='1'&&name[3]<='9'))return 0;
    return strcmp(name,"ATLASNEW.TMP")&&strcmp(name,"ATLASOLD.BAK");
}
static int valid(const struct atlas_vfat_intent *i){return i&&!zero(i->transaction,16)&&!zero(i->volume_receipt,32)&&name_ok(i->name)&&i->old.size<=AVX_MAX_FILE&&i->new_content.size<=AVX_MAX_FILE;}
static int encode(const struct atlas_vfat_intent *i,uint8_t b[WIRE],int create){
    memset(b,0,WIRE);memcpy(b,create?new_magic:magic,8);memcpy(b+8,i->transaction,16);memcpy(b+24,i->volume_receipt,32);memcpy(b+56,i->name,13);
    wr32(b+69,i->old.size);memcpy(b+73,i->old.digest,32);wr32(b+105,i->new_content.size);memcpy(b+109,i->new_content.digest,32);
    return hash(b,CHECK,b+CHECK);
}
static int decode(const uint8_t b[WIRE],struct atlas_vfat_intent *i,int create){
    uint8_t check[32];if(memcmp(b,create?new_magic:magic,8)||!zero(b+141,CHECK-141)||!hash(b,CHECK,check)||CRYPTO_memcmp(check,b+CHECK,32))return 0;
    memset(i,0,sizeof *i);memcpy(i->transaction,b+8,16);memcpy(i->volume_receipt,b+24,32);memcpy(i->name,b+56,13);
    i->old.size=rd32(b+69);memcpy(i->old.digest,b+73,32);i->new_content.size=rd32(b+105);memcpy(i->new_content.digest,b+109,32);
    return valid(i)&&(!create||zero(b+69,36));
}
static int root_ok(int fd,dev_t *device){
    struct stat s;struct statfs fs;
    if(fstat(fd,&s)||fstatfs(fd,&fs))return 0;
    if(!S_ISDIR(s.st_mode)||s.st_uid!=geteuid()||(s.st_mode&07777)!=0700||fs.f_type==MSDOS_SUPER_MAGIC)return 0;
    *device=s.st_dev;return 1;
}
static int observe(struct scope *s){dev_t d;if(s->guard(s->ctx,s->fd)||!root_ok(s->fd,&d)||d!=s->device)return AVI_INTENT_LOST;return AVI_INTENT_OK;}
static int scope_open(struct scope *s,int root,atlas_vfat_exchange_guard_fn guard,void *ctx,int exclusive){
    s->fd=-1;s->guard=guard;s->ctx=ctx;
    if(root<0||!guard)return AVI_INTENT_INVALID;
    if(guard(ctx,root))return AVI_INTENT_LOST;
    if(!root_ok(root,&s->device))return AVI_INTENT_INVALID;
    int fd=openat(root,".",O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW|O_NOATIME);
    if(fd<0)return AVI_INTENT_IO;
    s->fd=fd;int rc=observe(s);
    if(!rc&&flock(fd,(exclusive?LOCK_EX:LOCK_SH)|LOCK_NB))rc=(errno==EWOULDBLOCK||errno==EAGAIN)?AVI_INTENT_BUSY:AVI_INTENT_IO;
    if(!rc)rc=observe(s);
    if(rc){close(fd);s->fd=-1;}
    return rc;
}
/* Dedicated transaction directory: no unrelated entries, no recovery
 * artifacts silently accepted. Independent offset + no atime change. */
static int listing(struct scope *s,int expected_record){
    int rc=observe(s);if(rc)return rc;
    int fd=openat(s->fd,".",O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW|O_NOATIME);
    if(fd<0)return AVI_INTENT_IO;
    DIR *d=fdopendir(fd);if(!d){close(fd);return AVI_INTENT_IO;}
    int found=0,other=0;
    for(;;){errno=0;struct dirent *e=readdir(d);if(!e){if(errno)rc=AVI_INTENT_IO;break;}
        if(!strcmp(e->d_name,".")||!strcmp(e->d_name,".."))continue;
        if(!strcmp(e->d_name,RECORD))found++;else other++;
        if(other||found>1)break;
    }
    if(closedir(d)&&!rc)rc=AVI_INTENT_IO;
    if(!rc)rc=observe(s);
    if(rc)return rc;
    if(!expected_record)return found||other?AVI_INTENT_EXISTS:AVI_INTENT_OK;
    if(other||found>1)return AVI_INTENT_CORRUPT;
    return found?AVI_INTENT_OK:AVI_INTENT_NOT_FOUND;
}
static int regular(struct scope *s,const struct stat *st){return st->st_dev==s->device&&S_ISREG(st->st_mode)&&st->st_uid==geteuid()&&(st->st_mode&07777)==0600&&st->st_nlink==1&&st->st_size==WIRE;}
static int same(const struct stat *a,const struct stat *b){return a->st_dev==b->st_dev&&a->st_ino==b->st_ino&&a->st_size==b->st_size&&a->st_ctim.tv_sec==b->st_ctim.tv_sec&&a->st_ctim.tv_nsec==b->st_ctim.tv_nsec&&a->st_mtim.tv_sec==b->st_mtim.tv_sec&&a->st_mtim.tv_nsec==b->st_mtim.tv_nsec;}
static int transfer(int fd,uint8_t *b,int write_mode){
    size_t off=0;unsigned interrupts=0;
    while(off<WIRE){ssize_t n=write_mode?write(fd,b+off,WIRE-off):read(fd,b+off,WIRE-off);
        if(n<0&&errno==EINTR&&++interrupts<=16)continue;
        if(n<=0)return 0;
        off+=(size_t)n;
    }
    return 1;
}
static int read_wire(struct scope *s,uint8_t b[WIRE]){
    int rc=listing(s,1);if(rc)return rc;
    int pin=openat(s->fd,RECORD,O_PATH|O_CLOEXEC|O_NOFOLLOW);
    if(pin<0)return AVI_INTENT_CORRUPT;
    struct stat start,end,named;int fd=-1;
    if(fstat(pin,&start)||!regular(s,&start))rc=AVI_INTENT_CORRUPT;
    if(!rc){char path[64];int n=snprintf(path,sizeof path,"/proc/self/fd/%d",pin);
        if(n<=0||(size_t)n>=sizeof path)rc=AVI_INTENT_IO;
        else{fd=open(path,O_RDONLY|O_NONBLOCK|O_NOATIME|O_CLOEXEC);if(fd<0)rc=AVI_INTENT_IO;}}
    if(!rc&&(fstat(fd,&end)||!regular(s,&end)||!same(&start,&end)))rc=AVI_INTENT_CORRUPT;
    if(!rc&&!transfer(fd,b,0))rc=AVI_INTENT_IO;
    if(!rc&&(fstat(fd,&end)||!regular(s,&end)||!same(&start,&end)||fstatat(s->fd,RECORD,&named,AT_SYMLINK_NOFOLLOW)||!regular(s,&named)||!same(&start,&named)))rc=AVI_INTENT_CORRUPT;
    if(fd>=0&&close(fd)&&!rc)rc=AVI_INTENT_IO;
    close(pin);
    if(!rc)rc=listing(s,1);
    if(!rc&&(fstatat(s->fd,RECORD,&named,AT_SYMLINK_NOFOLLOW)||!regular(s,&named)||!same(&start,&named)))rc=AVI_INTENT_CORRUPT;
    if(!rc)rc=observe(s);
    return rc;
}
static int create_record(int root,atlas_vfat_exchange_guard_fn guard,void *ctx,const struct atlas_vfat_intent *i,int create){
    if(!valid(i))return AVI_INTENT_INVALID;
    uint8_t wire[WIRE],actual[WIRE];if(!encode(i,wire,create))return AVI_INTENT_IO;
    struct scope s;int rc=scope_open(&s,root,guard,ctx,1);if(rc)return rc;
    rc=listing(&s,0);
    if(!rc)rc=observe(&s);
    if(rc){close(s.fd);return rc;}
    int fd=openat(s.fd,RECORD,O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);
    if(fd<0){rc=errno==EEXIST?AVI_INTENT_EXISTS:AVI_INTENT_IO;close(s.fd);return rc;}
    if(!rc)rc=observe(&s);
    if(!rc&&(!transfer(fd,wire,1)||fsync(fd)))rc=AVI_INTENT_IO;
    struct stat original,named;
    if(!rc&&(fstat(fd,&original)||!regular(&s,&original)))rc=AVI_INTENT_CORRUPT;
    if(close(fd)&&!rc)rc=AVI_INTENT_IO;
    if(!rc&&fsync(s.fd))rc=AVI_INTENT_IO;
    if(!rc)rc=read_wire(&s,actual);
    if(!rc&&(CRYPTO_memcmp(wire,actual,WIRE)||fstatat(s.fd,RECORD,&named,AT_SYMLINK_NOFOLLOW)||!same(&original,&named)))rc=AVI_INTENT_CORRUPT;
    if(!rc)rc=observe(&s);
    if(close(s.fd)&&!rc)rc=AVI_INTENT_IO;
    return rc?AVI_INTENT_UNCERTAIN:AVI_INTENT_OK;
}
static int read_record(int root,atlas_vfat_exchange_guard_fn guard,void *ctx,const uint8_t txn[16],const uint8_t volume[32],struct atlas_vfat_intent *out,int create){
    if(!out)return AVI_INTENT_INVALID;
    /* Preserve input identities if they alias the caller's result. */
    uint8_t t[16],v[32];if(txn)memcpy(t,txn,16);if(volume)memcpy(v,volume,32);
    memset(out,0,sizeof *out);if(!txn||!volume||zero(t,16)||zero(v,32))return AVI_INTENT_INVALID;
    struct scope s;int rc=scope_open(&s,root,guard,ctx,0);if(rc)return rc;
    uint8_t wire[WIRE];struct atlas_vfat_intent i;
    rc=read_wire(&s,wire);
    if(!rc&&!decode(wire,&i,create))rc=AVI_INTENT_CORRUPT;
    if(!rc&&(CRYPTO_memcmp(t,i.transaction,16)||CRYPTO_memcmp(v,i.volume_receipt,32)))rc=AVI_INTENT_MISMATCH;
    if(!rc)rc=observe(&s);
    if(close(s.fd)&&!rc)rc=AVI_INTENT_IO;
    if(!rc)*out=i;
    return rc;
}

int atlas_vfat_intent_create_guarded(int root,atlas_vfat_exchange_guard_fn guard,void *ctx,const struct atlas_vfat_intent *i){
    return create_record(root,guard,ctx,i,0);
}
int atlas_vfat_intent_read_guarded(int root,atlas_vfat_exchange_guard_fn guard,void *ctx,const uint8_t txn[16],const uint8_t volume[32],struct atlas_vfat_intent *out){
    return read_record(root,guard,ctx,txn,volume,out,0);
}
int atlas_vfat_new_intent_create_guarded(int root,atlas_vfat_exchange_guard_fn guard,void *ctx,const struct atlas_vfat_new_intent *in){
    if(!in)return AVI_INTENT_INVALID;
    struct atlas_vfat_intent i={0};memcpy(i.transaction,in->transaction,16);memcpy(i.volume_receipt,in->volume_receipt,32);memcpy(i.name,in->name,13);i.new_content=in->new_content;
    return create_record(root,guard,ctx,&i,1);
}
int atlas_vfat_new_intent_read_guarded(int root,atlas_vfat_exchange_guard_fn guard,void *ctx,const uint8_t txn[16],const uint8_t volume[32],struct atlas_vfat_new_intent *out){
    if(!out)return AVI_INTENT_INVALID;
    struct atlas_vfat_intent i;int rc=read_record(root,guard,ctx,txn,volume,&i,1);
    memset(out,0,sizeof *out);if(rc)return rc;
    memcpy(out->transaction,i.transaction,16);memcpy(out->volume_receipt,i.volume_receipt,32);memcpy(out->name,i.name,13);out->new_content=i.new_content;
    return AVI_INTENT_OK;
}

int atlas_vfat_intent_summary_guarded(int root,atlas_vfat_exchange_guard_fn guard,void *ctx,
                                    struct atlas_vfat_intent_summary *out){
    if(!out)return AVI_INTENT_INVALID;
    memset(out,0,sizeof *out);
    struct scope s;int rc=scope_open(&s,root,guard,ctx,0);if(rc)return rc;
    uint8_t wire[WIRE];struct atlas_vfat_intent i;
    rc=read_wire(&s,wire);
    int create=0;
    if(!rc){
        create=!memcmp(wire,new_magic,sizeof new_magic);
        if(!decode(wire,&i,create))rc=AVI_INTENT_CORRUPT;
    }
    if(!rc)rc=observe(&s);
    if(close(s.fd)&&!rc)rc=AVI_INTENT_IO;
    if(!rc){
        out->profile=create?AVI_PROFILE_CREATE:AVI_PROFILE_REPLACE;
        memcpy(out->name,i.name,sizeof out->name);
        out->old_size=i.old.size;out->new_size=i.new_content.size;
        memcpy(out->old_digest,i.old.digest,32);
        memcpy(out->new_digest,i.new_content.digest,32);
    }
    OPENSSL_cleanse(wire,sizeof wire);OPENSSL_cleanse(&i,sizeof i);
    return rc;
}
