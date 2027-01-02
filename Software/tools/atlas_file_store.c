/* DOS2j: actual C regular-image generation backend. No raw device
 * access or physical USB/FAT32 claim. */
#define _GNU_SOURCE
#include "atlas_file_store.h"
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <openssl/crypto.h>
#include <openssl/evp.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/file.h>
#include <sys/random.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <unistd.h>

enum { SECTOR=512, MAX_SECTORS=32767, MAX_BYTES=MAX_SECTORS*SECTOR, MAX_MARKER=512, MAX_FILES=256 };
#define LOCK ".atlas-lock"
#define CURRENT "CURRENT"
struct atlas_store {
    int dir;unsigned retries;atlas_store_hook hook;void *hook_context;
    atlas_store_guard guard;void *guard_context;
    uint8_t blocked_read[MAX_SECTORS],blocked_write[MAX_SECTORS];
};
typedef struct { char name[17];uint16_t base,sectors;uint32_t len;const uint8_t *data; } entry;
typedef struct { uint16_t count,total;entry item[MAX_FILES]; } volume;
typedef struct { atlas_fwr_receipt r;uint8_t *bytes;volume v;struct stat info; } snapshot;
typedef struct { atlas_store *s;atlas_fwr_result *r;unsigned phase,guard_sectors;bool attempted;const volume *layout; } txn;

static uint16_t rd16(const uint8_t *p){return (uint16_t)((uint16_t)p[0]|((uint16_t)p[1]<<8));}
static void wr16(uint8_t *p,uint16_t v){p[0]=(uint8_t)v;p[1]=(uint8_t)(v>>8);}
static bool zero(const void *p,size_t n){const uint8_t *b=p;for(size_t i=0;i<n;i++)if(b[i])return false;return true;}
static uint16_t sum16(const uint8_t *p,size_t n){uint32_t v=0;for(size_t i=0;i<n;i+=2)v+=rd16(p+i);return (uint16_t)v;}
static bool sha(const void *p,size_t n,uint8_t out[32]){unsigned k=0;return EVP_Digest(p,n,out,&k,EVP_sha256(),NULL)==1&&k==32;}
static uint32_t sectors(uint32_t n){return (uint32_t)(((uint64_t)n+SECTOR-1)/SECTOR);}
static bool valid_name(const char n[17]){
    if(!n[0]||n[16])return false;
    for(unsigned i=0;i<16;i++){
        unsigned char c=(unsigned char)n[i];if(!c)return zero(n+i,17-i);
        if((c>='A'&&c<='Z')||(c>='0'&&c<='9'))continue;
        if(!i||(c!='.'&&c!='_'&&c!='-'))return false;
    }return true;
}
static bool good_receipt(const atlas_fwr_receipt *r){
    char prefix[22];int n=snprintf(prefix,sizeof prefix,"GEN-%016" PRIX64 "-",r->generation);
    if(n!=21||r->sectors<2||r->sectors>MAX_SECTORS||memcmp(prefix,r->image_name,21)||memcmp(r->image_name+53,".IMG",5))return false;
    for(unsigned i=21;i<53;i++){char c=r->image_name[i];if(!((c>='0'&&c<='9')||(c>='a'&&c<='f')))return false;}return true;
}
static bool same(const atlas_fwr_receipt *a,const atlas_fwr_receipt *b){
    return a->generation==b->generation&&a->sectors==b->sectors&&
        !memcmp(a->image_name,b->image_name,58)&&!memcmp(a->digest,b->digest,32);
}
static bool parse_volume(const uint8_t *b,size_t n,volume *v){
    if(n<2*SECTOR||n>MAX_BYTES||n%SECTOR||rd16(b)!=0x5441||rd16(b+2)!=0x5346||rd16(b+4)!=1||rd16(b+6)!=1||
       sum16(b,SECTOR)||!zero(b+22,SECTOR-22))return false;
    uint16_t total=rd16(b+8),ds=rd16(b+12),count=rd16(b+14),start=rd16(b+16);
    unsigned canonical=count?(count+15u)/16u:1u;
    if(total!=n/SECTOR||rd16(b+10)!=1||count>MAX_FILES||ds!=canonical||start!=1u+ds||start>total)return false;
    size_t dir_bytes=(size_t)ds*SECTOR;
    if(sum16(b+SECTOR,dir_bytes)!=rd16(b+18)||!zero(b+SECTOR+(size_t)count*32,dir_bytes-(size_t)count*32))return false;
    memset(v,0,sizeof *v);v->count=count;v->total=total;uint32_t next=start;
    for(unsigned i=0;i<count;i++){
        const uint8_t *r=b+SECTOR+i*32u;entry *e=&v->item[i];uint16_t nl=rd16(r+2);
        if(rd16(r)!=1||rd16(r+30)||nl<1||nl>16||!zero(r+4+nl,16-nl))return false;
        memcpy(e->name,r+4,nl);
        if(strlen(e->name)!=nl||!valid_name(e->name)||(i&&strcmp(v->item[i-1].name,e->name)>=0))return false;
        e->base=rd16(r+20);e->sectors=rd16(r+22);e->len=(uint32_t)rd16(r+24)|((uint32_t)rd16(r+26)<<16);
        if(e->sectors!=sectors(e->len))return false;
        if(!e->sectors){if(e->base||e->len||rd16(r+28))return false;}
        else{
            if(e->base!=next||next+e->sectors>total)return false;
            size_t bytes=(size_t)e->sectors*SECTOR;e->data=b+(size_t)e->base*SECTOR;
            if(e->len>bytes||!zero(e->data+e->len,bytes-e->len)||sum16(e->data,bytes)!=rd16(r+28))return false;
            next+=e->sectors;
        }
    }
    return next==total;
}
static bool sig(const struct stat *a,const struct stat *b){
    return a->st_dev==b->st_dev&&a->st_ino==b->st_ino&&a->st_size==b->st_size&&a->st_mode==b->st_mode&&a->st_nlink==b->st_nlink&&
        a->st_mtim.tv_sec==b->st_mtim.tv_sec&&a->st_mtim.tv_nsec==b->st_mtim.tv_nsec&&
        a->st_ctim.tv_sec==b->st_ctim.tv_sec&&a->st_ctim.tv_nsec==b->st_ctim.tv_nsec;
}
static bool regular(const struct stat *st){return S_ISREG(st->st_mode)&&st->st_uid==geteuid()&&st->st_nlink==1&&!(st->st_mode&022);}
static int pin(int dir,const char *name,int flags,struct stat *info){
    int p=openat(dir,name,O_PATH|O_CLOEXEC|O_NOFOLLOW);if(p<0)return -1;
    struct stat a,b;int fd=-1;
    if(fstat(p,&a)==0&&regular(&a)){
        char path[64];int n=snprintf(path,sizeof path,"/proc/self/fd/%d",p);
        if(n>0&&n<(int)sizeof path){fd=open(path,flags|O_CLOEXEC|O_NONBLOCK);
            if(fd>=0&&(fstat(fd,&b)||!regular(&b)||!sig(&a,&b))){close(fd);fd=-1;}
            else if(fd>=0&&info)*info=b;}
    }else errno=EINVAL;
    close(p);return fd;
}
static uint16_t fail(txn *t,uint16_t code,int err,uint32_t lba,unsigned attempt){
    atlas_fwr_result *r=t->r;r->code=code;r->outcome=t->attempted?FWR_UNKNOWN:FWR_UNCHANGED;
    r->phase=(uint8_t)t->phase;r->attempts=(uint8_t)attempt;r->os_errno=(uint16_t)(err>=0&&err<=UINT16_MAX?err:0);r->lba=lba;
    memset(r->affected,0,17);
    if(t->layout&&lba!=UINT32_MAX)for(unsigned i=0;i<t->layout->count;i++){
        const entry *e=&t->layout->item[i];
        if(e->sectors&&lba>=e->base&&lba<(uint32_t)e->base+e->sectors){memcpy(r->affected,e->name,17);break;}
    }
    return code;
}
/* Original named mount must remain independently qualified. The pinned
 * directory FD avoids switching to any replacement path; if a race
 * occurs around CURRENT replacement, the old uncertainty rules apply. */
static bool guard_ok(txn *t){
    int e=t->s->guard?t->s->guard(t->s->guard_context,t->s->dir):0;
    if(!e)return true;
    fail(t,e==EROFS?FWR_WRITE_PROTECTED:FWR_ACCESS,e,UINT32_MAX,0);return false;
}
// Pinned FD prevents redirection to a replacement path. Check the
// expensive path/mount proof at each phase, flush and publication, and
// every 32 successful transfers (at most 16 KiB between checks). Hooks
// can change the test fixture at any transfer: always check after them.
// This is a count bound, not a Linux I/O latency guarantee.
static bool transfer_guard(txn *t,bool completed){
    if(!t->s->guard)return true;
    if(completed)t->guard_sectors++;
    return (!t->s->hook&&(t->guard_sectors%32)!=0)||guard_ok(t);
}
static bool event(txn *t,unsigned phase){
    t->phase=phase;int e=t->s->hook?t->s->hook(t->s->hook_context,AS_CHECKPOINT,phase,UINT32_MAX,0):0;
    if(e){fail(t,FWR_IO,e,UINT32_MAX,0);return false;}return guard_ok(t);
}
static bool transient(int e){return e==EINTR||e==EAGAIN||e==EIO||e==ETIMEDOUT;}
static bool transfer(txn *t,int fd,uint8_t *buf,size_t n,off_t off,uint32_t lba,bool write_){
    for(unsigned attempt=1;attempt<=t->s->retries;attempt++){
        int e=t->s->hook?t->s->hook(t->s->hook_context,write_?AS_WRITE:AS_READ,t->phase,lba,attempt):0;
        if(!e){
            if(!transfer_guard(t,false))return false;
            ssize_t k=write_?pwrite(fd,buf,n,off):pread(fd,buf,n,off);
            if(k==(ssize_t)n)return transfer_guard(t,true);
            e=k<0?errno:EIO;
        }
        if(transient(e)&&attempt<t->s->retries)continue;
        uint16_t c=write_?FWR_WRITE_IO:FWR_READ_IO;
        if(e==ETIMEDOUT)c=write_?FWR_WRITE_TIMEOUT:FWR_READ_TIMEOUT;
        else if(write_&&(e==EROFS||e==EACCES||e==EPERM))c=FWR_WRITE_PROTECTED;
        else if(write_&&e==ENOSPC)c=FWR_NO_SPACE;
        fail(t,c,e,lba,attempt);return false;
    }return false;
}
static bool synced(txn *t,int fd){
    if(!guard_ok(t))return false;
    if(!fsync(fd))return guard_ok(t);
    int e=errno;fail(t,e==ENOSPC?FWR_NO_SPACE:e==EROFS?FWR_WRITE_PROTECTED:FWR_IO,e,UINT32_MAX,0);return false;
}
static int lock_store(txn *t,bool exclusive){
    if(!guard_ok(t))return -1;
    int fd=pin(t->s->dir,LOCK,O_RDWR,NULL);if(fd<0){fail(t,FWR_ACCESS,errno,UINT32_MAX,0);return -1;}
    if(flock(fd,(exclusive?LOCK_EX:LOCK_SH)|LOCK_NB)){
        int e=errno;close(fd);fail(t,e==EWOULDBLOCK||e==EAGAIN?FWR_BUSY:FWR_ACCESS,e,UINT32_MAX,0);return -1;
    }if(!guard_ok(t)){close(fd);return -1;}return fd;
}
static const char hex[]="0123456789abcdef";
static void hexify(const uint8_t *p,size_t n,char *out){for(size_t i=0;i<n;i++){out[2*i]=hex[p[i]>>4];out[2*i+1]=hex[p[i]&15];}out[2*n]=0;}
static int unhex(char c){return c>='0'&&c<='9'?c-'0':c>='a'&&c<='f'?c-'a'+10:-1;}
static size_t encode_marker(const atlas_fwr_receipt *r,uint8_t out[MAX_MARKER]){
    if(!good_receipt(r))return 0;
    char d[65];hexify(r->digest,32,d);
    int n=snprintf((char*)out,MAX_MARKER,"{\"format\":\"ATLAS_GENERATION_1\",\"generation\":%" PRIu64 ",\"image_name\":\"%s\",\"sectors\":%" PRIu32 ",\"sha256\":\"%s\"}\n",r->generation,r->image_name,r->sectors,d);
    return n>0&&n<MAX_MARKER?(size_t)n:0;
}
static bool take(const uint8_t **p,const uint8_t *end,const char *lit){
    size_t n=strlen(lit);if((size_t)(end-*p)<n||memcmp(*p,lit,n))return false;*p+=n;return true;
}
static bool decimal(const uint8_t **p,const uint8_t *end,uint64_t *v){
    const uint8_t *q=*p;*v=0;if(q==end||*q<'0'||*q>'9')return false;
    if(*q=='0'){q++;if(q<end&&*q>='0'&&*q<='9')return false;*p=q;return true;}
    while(q<end&&*q>='0'&&*q<='9'){
        uint64_t d=(uint64_t)(*q-'0');if(*v>(UINT64_MAX-d)/10)return false;*v=*v*10+d;q++;
    }*p=q;return true;
}
static bool decode_marker(const uint8_t *b,size_t n,atlas_fwr_receipt *r){
    const uint8_t *p=b,*end=b+n;uint64_t s;memset(r,0,sizeof *r);
    if(!take(&p,end,"{\"format\":\"ATLAS_GENERATION_1\",\"generation\":")||!decimal(&p,end,&r->generation)||
       !take(&p,end,",\"image_name\":\"")||end-p<57)return false;
    memcpy(r->image_name,p,57);p+=57;
    if(!take(&p,end,"\",\"sectors\":")||!decimal(&p,end,&s)||s>UINT32_MAX||!take(&p,end,",\"sha256\":\"")||end-p<64)return false;
    r->sectors=(uint32_t)s;
    for(unsigned i=0;i<32;i++){int a=unhex((char)p[2*i]),z=unhex((char)p[2*i+1]);if(a<0||z<0)return false;r->digest[i]=(uint8_t)(a*16+z);}p+=64;
    uint8_t canonical[MAX_MARKER];return take(&p,end,"\"}\n")&&p==end&&encode_marker(r,canonical)==n&&!memcmp(canonical,b,n);
}
static bool read_marker(txn *t,const char *name,atlas_fwr_receipt *r,struct stat *info){
    struct stat a,b;int fd=pin(t->s->dir,name,O_RDONLY,&a);
    if(fd<0){fail(t,FWR_INVALID_MARKER,errno,UINT32_MAX,0);return false;}
    uint8_t raw[MAX_MARKER];bool ok=false;
    if(a.st_size<=0||a.st_size>MAX_MARKER)fail(t,FWR_INVALID_MARKER,0,UINT32_MAX,0);
    else if(transfer(t,fd,raw,(size_t)a.st_size,0,UINT32_MAX,false)){
        if(fstat(fd,&b)||!sig(&a,&b)||!decode_marker(raw,(size_t)a.st_size,r))fail(t,FWR_INVALID_MARKER,0,UINT32_MAX,0);
        else{ok=true;if(info)*info=b;}
    }close(fd);return ok;
}
static void free_snapshot(snapshot *s){free(s->bytes);memset(s,0,sizeof *s);}
static bool read_image(txn *t,const char *name,const atlas_fwr_receipt *r,const uint8_t *expected,bool immutable,snapshot *out){
    struct stat a,b;int fd=pin(t->s->dir,name,O_RDONLY,&a);bool ok=false;memset(out,0,sizeof *out);
    if(fd<0){fail(t,FWR_INVALID_IMAGE,errno,UINT32_MAX,0);return false;}
    if(flock(fd,LOCK_SH|LOCK_NB)){fail(t,FWR_IMAGE_LOCKED,errno,UINT32_MAX,0);goto done;}
    if((immutable&&(a.st_mode&0222))||a.st_size!=(off_t)r->sectors*SECTOR){fail(t,FWR_INVALID_IMAGE,0,UINT32_MAX,0);goto done;}
    size_t n=(size_t)r->sectors*SECTOR;out->bytes=malloc(n);
    if(!out->bytes){fail(t,FWR_BACKEND_FAILURE,ENOMEM,UINT32_MAX,0);goto done;}
    for(uint32_t i=0;i<r->sectors;i++){
        if(t->s->blocked_read[i]){fail(t,FWR_BLOCKED_READ,0,i,0);goto done;}
        uint8_t *p=out->bytes+(size_t)i*SECTOR;
        if(!transfer(t,fd,p,SECTOR,(off_t)i*SECTOR,i,false))goto done;
        if(expected&&memcmp(p,expected+(size_t)i*SECTOR,SECTOR)){fail(t,FWR_VERIFY_MISMATCH,0,i,1);goto done;}
    }
    uint8_t digest[32];
    if(fstat(fd,&b)||!sig(&a,&b)||!sha(out->bytes,n,digest)||CRYPTO_memcmp(digest,r->digest,32)||!parse_volume(out->bytes,n,&out->v)){
        fail(t,FWR_INVALID_IMAGE,0,UINT32_MAX,0);goto done;
    }
    out->r=*r;out->info=b;ok=true;
done:
    close(fd);if(!ok)free_snapshot(out);return ok;
}
static bool read_snapshot(txn *t,snapshot *s){
    atlas_fwr_receipt r;return read_marker(t,CURRENT,&r,NULL)&&read_image(t,r.image_name,&r,NULL,true,s);
}
static int compare_entry(const void *a,const void *b){return strcmp(((const entry*)a)->name,((const entry*)b)->name);}
static uint8_t *build_image(txn *t,const volume *old,const char *name,const uint8_t *data,uint32_t len,int replace,volume *newv){
    volume v=*old;unsigned i;
    for(i=0;i<v.count;i++)if(!strcmp(v.item[i].name,name))break;
    if(i<v.count&&!replace){fail(t,FWR_ACCESS,EEXIST,UINT32_MAX,0);return NULL;}
    if(i==v.count){if(i==MAX_FILES){fail(t,FWR_NO_SPACE,ENOSPC,UINT32_MAX,0);return NULL;}v.count++;}
    memset(&v.item[i],0,sizeof v.item[i]);memcpy(v.item[i].name,name,strlen(name));v.item[i].data=data;v.item[i].len=len;
    qsort(v.item,v.count,sizeof(entry),compare_entry);
    unsigned ds=v.count?(v.count+15u)/16u:1u;uint32_t next=1u+ds;
    for(i=0;i<v.count;i++){uint32_t n=sectors(v.item[i].len);if(n>MAX_SECTORS-next){fail(t,FWR_NO_SPACE,ENOSPC,UINT32_MAX,0);return NULL;}next+=n;}
    uint8_t *b=calloc(next,SECTOR);if(!b){fail(t,FWR_BACKEND_FAILURE,ENOMEM,UINT32_MAX,0);return NULL;}
    uint32_t total=next;next=1u+ds;
    for(i=0;i<v.count;i++){
        entry *e=&v.item[i];uint32_t n=sectors(e->len);uint8_t *r=b+SECTOR+i*32u;unsigned nl=(unsigned)strlen(e->name);
        wr16(r,1);wr16(r+2,(uint16_t)nl);memcpy(r+4,e->name,nl);wr16(r+20,n?(uint16_t)next:0);wr16(r+22,(uint16_t)n);
        wr16(r+24,(uint16_t)e->len);wr16(r+26,(uint16_t)(e->len>>16));
        if(n){memcpy(b+(size_t)next*SECTOR,e->data,e->len);wr16(r+28,sum16(b+(size_t)next*SECTOR,(size_t)n*SECTOR));next+=n;}
    }
    wr16(b,0x5441);wr16(b+2,0x5346);wr16(b+4,1);wr16(b+6,1);wr16(b+8,(uint16_t)total);wr16(b+10,1);
    wr16(b+12,(uint16_t)ds);wr16(b+14,v.count);wr16(b+16,(uint16_t)(1u+ds));wr16(b+18,sum16(b+SECTOR,(size_t)ds*SECTOR));
    wr16(b+20,(uint16_t)(0u-sum16(b,SECTOR)));
    if(!parse_volume(b,(size_t)total*SECTOR,newv)){free(b);fail(t,FWR_VERIFY_MISMATCH,0,UINT32_MAX,0);return NULL;}
    for(i=0;i<v.count;i++)if(strcmp(v.item[i].name,newv->item[i].name)||v.item[i].len!=newv->item[i].len||
       (v.item[i].len&&memcmp(v.item[i].data,newv->item[i].data,v.item[i].len))){free(b);fail(t,FWR_VERIFY_MISMATCH,0,UINT32_MAX,0);return NULL;}
    return b;
}
static bool random_hex(char out[33]){
    uint8_t b[16];size_t i=0;unsigned interruptions=0;
    while(i<sizeof b){ssize_t n=getrandom(b+i,sizeof b-i,GRND_NONBLOCK);if(n<0&&errno==EINTR&&interruptions++<7)continue;if(n<=0)return false;i+=(size_t)n;}
    hexify(b,sizeof b,out);return true;
}
static int stage(txn *t,const char *prefix,char name[64]){
    if(!guard_ok(t))return -1;
    char id[33];if(!random_hex(id)){fail(t,FWR_IO,errno,UINT32_MAX,0);return -1;}
    int n=snprintf(name,64,"%s%s",prefix,id);if(n<=0||n>=64){fail(t,FWR_INVALID,0,UINT32_MAX,0);return -1;}
    int fd=openat(t->s->dir,name,O_RDWR|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);
    if(fd<0){int e=errno;name[0]=0;fail(t,e==ENOSPC?FWR_NO_SPACE:e==EROFS?FWR_WRITE_PROTECTED:FWR_WRITE_IO,e,UINT32_MAX,0);}
    return fd;
}
static bool verify_identity(txn *t,const char *name,const struct stat *info){
    if(!guard_ok(t))return false;
    struct stat a;if(fstatat(t->s->dir,name,&a,AT_SYMLINK_NOFOLLOW)||!regular(&a)||!sig(&a,info)){
        fail(t,FWR_VERIFY_MISMATCH,0,UINT32_MAX,0);return false;}return true;
}
static bool stage_generation(txn *t,const uint8_t *image,const atlas_fwr_receipt *r){
    char name[64]={0};snapshot readback={0};struct stat witnessed,sealed;int fd=-1;bool ok=false;
    t->phase=FWR_PHASE_PREFLIGHT;
    for(uint32_t i=0;i<r->sectors;i++){
        if(t->s->blocked_write[i]){fail(t,FWR_BLOCKED_WRITE,0,i,0);return false;}
        if(t->s->blocked_read[i]){fail(t,FWR_BLOCKED_READ,0,i,0);return false;}
    }
    t->phase=FWR_PHASE_IMAGE_WRITE;fd=stage(t,".stage-image-",name);if(fd<0)goto done;
    for(uint32_t i=0;i<r->sectors;i++)if(!transfer(t,fd,(uint8_t*)image+(size_t)i*SECTOR,SECTOR,(off_t)i*SECTOR,i,true))goto done;
    if(!synced(t,fd)||fstat(fd,&witnessed)){if(!t->r->code)fail(t,FWR_IO,errno,UINT32_MAX,0);
        goto done;}
    if(!event(t,FWR_PHASE_IMAGE_SYNCED))goto done;
    t->phase=FWR_PHASE_IMAGE_READBACK;
    if(!read_image(t,name,r,image,false,&readback)||!sig(&witnessed,&readback.info)){
        if(!t->r->code)fail(t,FWR_VERIFY_MISMATCH,0,UINT32_MAX,0);
        goto done;
    }
    free_snapshot(&readback);t->phase=FWR_PHASE_IMAGE_SEAL;
    if(fchmod(fd,0400)||!synced(t,fd)||fstat(fd,&sealed)){if(!t->r->code)fail(t,FWR_IO,errno,UINT32_MAX,0);
        goto done;}
    if(!event(t,FWR_PHASE_IMAGE_VERIFIED)||!verify_identity(t,name,&sealed))goto done;
    if(renameat2(t->s->dir,name,t->s->dir,r->image_name,RENAME_NOREPLACE)){fail(t,FWR_WRITE_IO,errno,UINT32_MAX,0);goto done;}
    name[0]=0;
    if(!event(t,FWR_PHASE_GENERATION_LINKED)||!synced(t,t->s->dir)||!event(t,FWR_PHASE_GENERATION_DIR_SYNCED))goto done;
    t->phase=FWR_PHASE_GENERATION_REOPEN;if(!read_image(t,r->image_name,r,image,true,&readback))goto done;
    ok=true;
done:
    free_snapshot(&readback);if(fd>=0)close(fd);if(name[0])unlinkat(t->s->dir,name,0);return ok;
}
static bool stage_pointer(txn *t,const atlas_fwr_receipt *r,char name[64],struct stat *info){
    uint8_t b[MAX_MARKER];size_t n=encode_marker(r,b);int fd=-1;bool ok=false;struct stat before;
    t->phase=FWR_PHASE_POINTER_WRITE;fd=stage(t,".stage-current-",name);if(fd<0)return false;
    if(!n||!transfer(t,fd,b,n,0,UINT32_MAX,true)||!synced(t,fd)||fstat(fd,&before)){
        if(!t->r->code)fail(t,FWR_IO,errno,UINT32_MAX,0);
        goto done;
    }
    if(!event(t,FWR_PHASE_POINTER_SYNCED))goto done;
    t->phase=FWR_PHASE_POINTER_READBACK;atlas_fwr_receipt found;
    if(!read_marker(t,name,&found,info)||!same(&found,r)||!sig(&before,info)){
        if(!t->r->code)fail(t,FWR_VERIFY_MISMATCH,0,UINT32_MAX,0);
        goto done;
    }
    if(!event(t,FWR_PHASE_POINTER_VERIFIED))goto done;
    ok=true;
done:
    close(fd);return ok;
}
static void result_blank(atlas_fwr_result *r){memset(r,0,sizeof *r);r->lba=UINT32_MAX;}
static uint16_t admit(void *ctx,const atlas_fwr_receipt *prior,atlas_fwr_catalog *c){
    atlas_store *s=ctx;atlas_fwr_result r;result_blank(&r);txn t={.s=s,.r=&r,.phase=FWR_PHASE_LOCK};
    int lock=lock_store(&t,false);snapshot old={0};uint16_t code=r.code;
    if(lock<0)return code;
    t.phase=FWR_PHASE_READ_CURRENT;
    if(!read_snapshot(&t,&old))code=r.code;
    else if(!guard_ok(&t))code=r.code;
    else if(!same(prior,&old.r))code=FWR_STALE_GENERATION;
    else{
        memset(c,0,sizeof *c);c->count=old.v.count;c->observed=old.r;
        for(unsigned i=0;i<c->count;i++)memcpy(c->names[i],old.v.item[i].name,17);
        code=FWR_OK;
    }
    free_snapshot(&old);close(lock);return code;
}
uint16_t atlas_store_catalog(atlas_store *s,const atlas_fwr_receipt *prior,atlas_fwr_catalog *c){
    if(!c)return FWR_INVALID_REQUEST;
    memset(c,0,sizeof *c);
    if(!s||!prior||!good_receipt(prior))return FWR_INVALID_REQUEST;
    if(!s->guard)return FWR_ACCESS;
    uint16_t code=admit(s,prior,c);
    if(code!=FWR_OK)memset(c,0,sizeof *c);
    return code;
}
static int inspect(void *ctx,atlas_fwr_result *r){
    atlas_store *s=ctx;result_blank(r);txn t={.s=s,.r=r,.phase=FWR_PHASE_LOCK};int lock=lock_store(&t,false);
    if(lock<0)return 0;
    t.phase=FWR_PHASE_READ_CURRENT;snapshot snap={0};
    if(read_snapshot(&t,&snap)&&guard_ok(&t)){r->receipt=snap.r;r->code=FWR_OK;r->outcome=FWR_NONE;}
    free_snapshot(&snap);close(lock);return 0;
}
uint16_t atlas_store_read_file(atlas_store *s,const atlas_fwr_receipt *prior,
    const char *name,void *output,size_t cap,size_t *count,atlas_fwr_result *r){
    if(count)*count=0;
    if(!r)return FWR_INVALID_REQUEST;
    result_blank(r);txn t={.s=s,.r=r,.phase=FWR_PHASE_REQUEST};
    char bounded[17]={0};size_t nl=name?strnlen(name,17):0;
    if(!s||!count||(!output&&cap)||!prior||!good_receipt(prior)||!nl||nl>16)
        return fail(&t,FWR_INVALID_REQUEST,EINVAL,UINT32_MAX,0);
    if(!s->guard)return fail(&t,FWR_ACCESS,EACCES,UINT32_MAX,0);
    memcpy(bounded,name,nl);if(!valid_name(bounded))return fail(&t,FWR_BAD_NAME,EINVAL,UINT32_MAX,0);
    t.phase=FWR_PHASE_LOCK;int lock=lock_store(&t,false);if(lock<0)return r->code;
    snapshot snap={0};t.phase=FWR_PHASE_READ_CURRENT;
    if(!read_snapshot(&t,&snap))goto done;
    if(!same(prior,&snap.r)){fail(&t,FWR_STALE_GENERATION,0,UINT32_MAX,0);goto done;}
    const entry *file=NULL;
    for(unsigned i=0;i<snap.v.count;i++)
        if(!strcmp(bounded,snap.v.item[i].name)){file=&snap.v.item[i];break;}
    if(!file){fail(&t,FWR_ACCESS,ENOENT,UINT32_MAX,0);memcpy(r->affected,bounded,17);goto done;}
    if(file->len>cap||file->len>ATLAS_FWR_MAX_FILE){
        fail(&t,FWR_BAD_LENGTH,0,UINT32_MAX,0);memcpy(r->affected,bounded,17);goto done;
    }
    if(!guard_ok(&t))goto done;
    if(file->len)memcpy(output,file->data,file->len);
    *count=file->len;r->receipt=snap.r;r->outcome=FWR_NONE;
done:
    free_snapshot(&snap);close(lock);return r->code;
}
static int save(void *ctx,const atlas_fwr_receipt *prior,const char *name,int replace,const uint8_t *data,uint32_t len,
    atlas_durable_propose propose,void *proposal_ctx,atlas_fwr_result *r){
    atlas_store *s=ctx;result_blank(r);txn t={.s=s,.r=r,.phase=FWR_PHASE_REQUEST};
    char bounded[17]={0};size_t nl=name?strnlen(name,17):0;
    if(!prior||!good_receipt(prior)||!nl||nl>16||!propose||(replace!=0&&replace!=1)||len>ATLAS_FWR_MAX_FILE||(!data&&len)){
        fail(&t,FWR_INVALID_REQUEST,0,UINT32_MAX,0);return 0;
    }
    memcpy(bounded,name,nl);if(!valid_name(bounded)){fail(&t,FWR_INVALID_REQUEST,0,UINT32_MAX,0);return 0;}
    t.phase=FWR_PHASE_LOCK;int lock=lock_store(&t,true);if(lock<0)return 0;
    snapshot old={0},again={0},newer={0};uint8_t *image=NULL;volume newv;atlas_fwr_receipt proposed={0};
    char pointer[64]={0};struct stat info;bool committed=false;
    t.phase=FWR_PHASE_READ_CURRENT;
    if(!read_snapshot(&t,&old))goto done;
    if(!same(prior,&old.r)){fail(&t,FWR_STALE_GENERATION,0,UINT32_MAX,0);goto done;}
    t.phase=FWR_PHASE_PREPARE;
    image=build_image(&t,&old.v,bounded,data,len,replace,&newv);if(!image)goto done;
    if(newv.total==old.v.total&&!memcmp(image,old.bytes,(size_t)newv.total*SECTOR)){
        if(!guard_ok(&t))goto done;
        result_blank(r);r->receipt=old.r;r->outcome=FWR_COMMITTED;committed=true;goto done;
    }
    if(prior->generation==UINT64_MAX){fail(&t,FWR_GENERATION_EXHAUSTED,0,UINT32_MAX,0);goto done;}
    proposed.generation=prior->generation+1;proposed.sectors=newv.total;
    char id[33];if(!random_hex(id)||!sha(image,(size_t)newv.total*SECTOR,proposed.digest)){
        fail(&t,FWR_IO,errno,UINT32_MAX,0);goto done;
    }
    int z=snprintf(proposed.image_name,sizeof proposed.image_name,"GEN-%016" PRIX64 "-%s.IMG",proposed.generation,id);
    if(z!=57){fail(&t,FWR_INVALID,0,UINT32_MAX,0);goto done;}
    t.layout=&newv;
    if(!stage_generation(&t,image,&proposed)||!stage_pointer(&t,&proposed,pointer,&info)||!event(&t,FWR_PHASE_BEFORE_COMMIT))goto done;
    t.phase=FWR_PHASE_PRIOR_RECHECK;t.layout=&old.v;
    if(!read_snapshot(&t,&again))goto done;
    if(!same(&again.r,&old.r)||memcmp(again.bytes,old.bytes,(size_t)old.v.total*SECTOR)){fail(&t,FWR_STALE_GENERATION,0,UINT32_MAX,0);goto done;}
    free_snapshot(&again);t.layout=&newv;t.phase=FWR_PHASE_GENERATION_PRECOMMIT_RECHECK;
    if(!read_image(&t,proposed.image_name,&proposed,image,true,&newer)||!verify_identity(&t,pointer,&info))goto done;
    free_snapshot(&newer);
    // Durable note of verified exact proposed generation BEFORE any
    // pointer replacement. A refused note leaves CURRENT untouched.
    if(propose(proposal_ctx,&proposed)!=AJ_OK){fail(&t,FWR_IO,EIO,UINT32_MAX,0);goto done;}
    t.phase=FWR_PHASE_POINTER_COMMIT;
    if(!verify_identity(&t,pointer,&info))goto done;
    t.attempted=true;
    if(!event(&t,FWR_PHASE_POINTER_COMMIT))goto done;
    if(renameat(t.s->dir,pointer,t.s->dir,CURRENT)){fail(&t,FWR_WRITE_IO,errno,UINT32_MAX,0);goto done;}
    pointer[0]=0;
    if(!event(&t,FWR_PHASE_POINTER_REPLACED)||!synced(&t,t.s->dir)||!event(&t,FWR_PHASE_POINTER_DIR_SYNCED)||!event(&t,FWR_PHASE_BEFORE_FINAL_READ))goto done;
    if(!read_snapshot(&t,&newer))goto done;
    if(!same(&newer.r,&proposed)||memcmp(newer.bytes,image,(size_t)newv.total*SECTOR)){fail(&t,FWR_VERIFY_MISMATCH,0,UINT32_MAX,0);goto done;}
    if(!guard_ok(&t))goto done;
    result_blank(r);r->receipt=proposed;r->outcome=FWR_COMMITTED;committed=true;
done:
    if(!committed){if(!r->code)fail(&t,FWR_BACKEND_FAILURE,0,UINT32_MAX,0);if(t.attempted)r->receipt=proposed;}
    free_snapshot(&newer);free_snapshot(&again);free_snapshot(&old);free(image);
    if(pointer[0])unlinkat(s->dir,pointer,0);
    close(lock);return 0;
}
static bool valid_open(unsigned retries,const uint16_t *br,size_t nr,const uint16_t *bw,size_t nw){
    if(!(retries>=1&&retries<=8&&nr<=MAX_SECTORS&&nw<=MAX_SECTORS&&(br||!nr)&&(bw||!nw)))return false;
    for(size_t i=0;i<nr;i++)if(br[i]>=MAX_SECTORS)return false;
    for(size_t i=0;i<nw;i++)if(bw[i]>=MAX_SECTORS)return false;
    return true;
}
static uint16_t store_fd(int fd,unsigned retries,const uint16_t *br,size_t nr,const uint16_t *bw,size_t nw,
    atlas_store_hook hook,void *context,atlas_store_guard guard,void *guard_context,atlas_store **out){
    atlas_store *s=calloc(1,sizeof *s);if(!s)return FWR_ALLOC;
    s->dir=-1;s->retries=retries;s->hook=hook;s->hook_context=context;s->guard=guard;s->guard_context=guard_context;
    uint16_t code=FWR_INVALID_REQUEST;struct stat st;
    for(size_t i=0;i<nr;i++){if(br[i]>=MAX_SECTORS)goto fail;s->blocked_read[br[i]]=1;}
    for(size_t i=0;i<nw;i++){if(bw[i]>=MAX_SECTORS)goto fail;s->blocked_write[bw[i]]=1;}
    code=FWR_ACCESS;s->dir=fcntl(fd,F_DUPFD_CLOEXEC,3);
    if(s->dir<0||fstat(s->dir,&st)||!S_ISDIR(st.st_mode)||st.st_uid!=geteuid()||(st.st_mode&07777)!=0700)goto fail;
    if(guard&&guard(guard_context,s->dir))goto fail;
    int lock=pin(s->dir,LOCK,O_RDWR,NULL);if(lock<0)goto fail;close(lock);
    if(guard&&guard(guard_context,s->dir))goto fail;
    *out=s;return FWR_OK;
fail:
    atlas_store_close(s);return code;
}
uint16_t atlas_store_open(const char *path,unsigned retries,const uint16_t *br,size_t nr,const uint16_t *bw,size_t nw,atlas_store_hook hook,void *context,atlas_store **out){
    if(!out)return FWR_INVALID_REQUEST;
    *out=NULL;if(!path||!valid_open(retries,br,nr,bw,nw))return FWR_INVALID_REQUEST;
    int fd=open(path,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
    if(fd<0)return FWR_ACCESS;
    uint16_t rc=store_fd(fd,retries,br,nr,bw,nw,hook,context,NULL,NULL,out);close(fd);return rc;
}
uint16_t atlas_store_open_guarded(int fd,unsigned retries,const uint16_t *br,size_t nr,const uint16_t *bw,size_t nw,
    atlas_store_hook hook,void *context,atlas_store_guard guard,void *guard_context,atlas_store **out){
    if(!out)return FWR_INVALID_REQUEST;
    *out=NULL;if(fd<0||!guard||!valid_open(retries,br,nr,bw,nw))return FWR_INVALID_REQUEST;
    return store_fd(fd,retries,br,nr,bw,nw,hook,context,guard,guard_context,out);
}
void atlas_store_close(atlas_store *s){if(!s)return;if(s->dir>=0)close(s->dir);free(s);}
int atlas_store_backend(atlas_store *s,atlas_durable_backend *b){
    if(!s||!b)return -1;
    atlas_durable_backend backend={.context=s,.admit=admit,.save=save,.inspect=inspect};*b=backend;return 0;
}
