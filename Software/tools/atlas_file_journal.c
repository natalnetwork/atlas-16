/* DOS2h candidate: strict canonical epoch and write-intent journal.
 * Linux local POSIX regular-file semantics, no raw devices or guest paths. */
#define _GNU_SOURCE
#include "atlas_file_journal.h"
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <openssl/crypto.h>
#include <openssl/evp.h>
#include <stdbool.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <unistd.h>

#define MARKER "EPOCH.AEJ"
#define LOCK "EPOCH.LCK"
#define TEMP ".epoch.tmp"
enum { WIRE=440, CHECK=408 };
struct atlas_journal {
    int dir,lock;
    bool poisoned;
    atomic_bool service_claimed;
    atlas_journal_snapshot s;
    atlas_journal_hook hook;
    void *hook_context;
    atlas_journal_guard guard;void *guard_context;
};
static uint16_t le16(const uint8_t *b){return (uint16_t)((uint16_t)b[0]|((uint16_t)b[1]<<8));}
static uint32_t le32(const uint8_t *b){return (uint32_t)b[0]|((uint32_t)b[1]<<8)|((uint32_t)b[2]<<16)|((uint32_t)b[3]<<24);}
static uint64_t le64(const uint8_t *b){return (uint64_t)le32(b)|((uint64_t)le32(b+4)<<32);}
static void wr16(uint8_t *b,uint16_t v){b[0]=(uint8_t)v;b[1]=(uint8_t)(v>>8);}
static void wr32(uint8_t *b,uint32_t v){for(unsigned i=0;i<4;i++)b[i]=(uint8_t)(v>>(i*8));}
static void wr64(uint8_t *b,uint64_t v){wr32(b,(uint32_t)v);wr32(b+4,(uint32_t)(v>>32));}
static bool zero(const void *p,size_t n)
{
    const uint8_t *b=p;for(size_t i=0;i<n;i++)if(b[i])return false;return true;
}
static bool sha(const void *p,size_t n,uint8_t out[32])
{
    unsigned len=0;return EVP_Digest(p,n,out,&len,EVP_sha256(),NULL)==1&&len==32;
}
static bool name16(const char n[17])
{
    if(!n[0]||n[16])return false;
    for(unsigned i=0;i<16;i++){
        unsigned char c=(unsigned char)n[i];
        if(!c)return zero(n+i,17-i);
        if((c>='A'&&c<='Z')||(c>='0'&&c<='9'))continue;
        if(!i||(c!='.'&&c!='_'&&c!='-'))return false;
    }
    return true;
}
static bool good_receipt(const atlas_fwr_receipt *r)
{
    char prefix[22];int n=snprintf(prefix,sizeof prefix,"GEN-%016" PRIX64 "-",r->generation);
    if(n!=21||r->sectors<2||r->sectors>32767||memcmp(prefix,r->image_name,21)||
       memcmp(r->image_name+53,".IMG",5))return false;
    for(unsigned i=21;i<53;i++){
        char c=r->image_name[i];if(!((c>='0'&&c<='9')||(c>='a'&&c<='f')))return false;
    }
    return true;
}
static bool same(const atlas_fwr_receipt *a,const atlas_fwr_receipt *b)
{
    return a->generation==b->generation&&a->sectors==b->sectors&&
        !memcmp(a->image_name,b->image_name,58)&&!memcmp(a->digest,b->digest,32);
}
static bool empty(const atlas_fwr_receipt *r)
{
    return !r->generation&&!r->sectors&&zero(r->image_name,58)&&zero(r->digest,32);
}
static bool possible(const atlas_fwr_receipt *a,const atlas_fwr_receipt *b)
{
    return good_receipt(b)&&(same(a,b)||(a->generation!=UINT64_MAX&&b->generation==a->generation+1));
}
static void encode_receipt(uint8_t *b,const atlas_fwr_receipt *r)
{
    wr64(b,r->generation);wr32(b+8,r->sectors);memcpy(b+12,r->image_name,58);memcpy(b+70,r->digest,32);
}
static void decode_receipt(const uint8_t *b,atlas_fwr_receipt *r)
{
    r->generation=le64(b);r->sectors=le32(b+8);memcpy(r->image_name,b+12,58);memcpy(r->digest,b+70,32);
}
static bool valid(const atlas_journal_snapshot *s)
{
    if(!s->boot||s->phase>AJ_RESOLVED||s->replace>1)return false;
    if(s->phase==AJ_CLEAR)return !s->origin_boot&&!s->lease&&!s->owner&&!s->outcome&&!s->replace&&
        !s->length&&zero(s->name,17)&&zero(s->digest,32)&&empty(&s->prior)&&empty(&s->proposed)&&empty(&s->observed);
    if(!s->serial||!s->origin_boot||s->origin_boot>s->boot||!s->lease||!s->owner||
       s->length>ATLAS_FWR_MAX_FILE||!name16(s->name)||!good_receipt(&s->prior)||
       (!empty(&s->proposed)&&!possible(&s->prior,&s->proposed)))return false;
    if(s->phase==AJ_PENDING)return s->outcome==AJ_NONE&&empty(&s->observed);
    return good_receipt(&s->observed)&&((s->outcome==AJ_PRIOR&&same(&s->prior,&s->observed))||
        (s->outcome==AJ_PROPOSED&&!empty(&s->proposed)&&!same(&s->prior,&s->observed)&&same(&s->proposed,&s->observed)));
}
static bool encode(const atlas_journal_snapshot *s,uint8_t b[WIRE])
{
    if(!valid(s))return false;
    memset(b,0,WIRE);memcpy(b,"AEJ1",4);b[4]=1;b[5]=s->phase;b[6]=s->outcome;b[7]=s->replace;
    wr64(b+8,s->boot);wr64(b+16,s->serial);wr64(b+24,s->origin_boot);wr64(b+32,s->lease);wr16(b+40,s->owner);
    wr32(b+44,s->length);memcpy(b+48,s->digest,32);memcpy(b+80,s->name,16);
    encode_receipt(b+96,&s->prior);encode_receipt(b+198,&s->proposed);encode_receipt(b+300,&s->observed);
    return sha(b,CHECK,b+CHECK);
}
static bool decode(const uint8_t b[WIRE],atlas_journal_snapshot *s)
{
    uint8_t d[32],canonical[WIRE];
    if(memcmp(b,"AEJ1",4)||b[4]!=1||!zero(b+42,2)||!zero(b+402,6)||
       !sha(b,CHECK,d)||CRYPTO_memcmp(d,b+CHECK,32))return false;
    memset(s,0,sizeof *s);s->phase=b[5];s->outcome=b[6];s->replace=b[7];
    s->boot=le64(b+8);s->serial=le64(b+16);s->origin_boot=le64(b+24);s->lease=le64(b+32);s->owner=le16(b+40);
    s->length=le32(b+44);memcpy(s->digest,b+48,32);memcpy(s->name,b+80,16);
    decode_receipt(b+96,&s->prior);decode_receipt(b+198,&s->proposed);decode_receipt(b+300,&s->observed);
    return encode(s,canonical)&&!memcmp(b,canonical,WIRE);
}
static bool regular(const struct stat *st)
{
    return S_ISREG(st->st_mode)&&st->st_uid==geteuid()&&st->st_nlink==1&&(st->st_mode&07777)==0600;
}
/* O_PATH first so symlinks, devices, FIFOs or sockets never get opened
 * for actual I/O. Trusted directory has no hostile external writers. */
static int pin_regular(int dir,const char *name,int flags)
{
    int p=openat(dir,name,O_PATH|O_CLOEXEC|O_NOFOLLOW);
    if(p<0)return -1;
    struct stat a,b;int fd=-1;
    if(fstat(p,&a)==0&&regular(&a)){
        char path[64];int n=snprintf(path,sizeof path,"/proc/self/fd/%d",p);
        if(n>0&&n<(int)sizeof path){
            fd=open(path,flags|O_CLOEXEC|O_NONBLOCK);
            if(fd>=0&&(fstat(fd,&b)||!regular(&b)||a.st_dev!=b.st_dev||a.st_ino!=b.st_ino)){close(fd);fd=-1;}
        }
    }
    close(p);return fd;
}
static bool full_write(int fd,const uint8_t *b,size_t n)
{
    unsigned interruptions=0;
    while(n){ssize_t k=write(fd,b,n);if(k<0&&errno==EINTR&&interruptions++<7)continue;if(k<=0)return false;b+=k;n-=(size_t)k;}
    return true;
}
static bool full_read(int fd,uint8_t b[WIRE])
{
    struct stat st;if(fstat(fd,&st)||!regular(&st)||st.st_size!=WIRE)return false;
    size_t i=0;unsigned interruptions=0;
    while(i<WIRE){ssize_t k=pread(fd,b+i,WIRE-i,(off_t)i);if(k<0&&errno==EINTR&&interruptions++<7)continue;if(k<=0)return false;i+=(size_t)k;}
    return true;
}
static bool marker(int dir,uint8_t b[WIRE])
{
    int fd=pin_regular(dir,MARKER,O_RDONLY);if(fd<0)return false;
    bool ok=full_read(fd,b);close(fd);return ok;
}
static bool journal_live(const atlas_journal *j)
{
    return !j->guard||j->guard(j->guard_context,j->dir)==0;
}
static bool checkpoint(atlas_journal *j,unsigned op,unsigned step)
{
    return (!j->hook||j->hook(j->hook_context,op,step)==0)&&journal_live(j);
}
static int persist(atlas_journal *j,const atlas_journal_snapshot *s,unsigned op,bool init)
{
    uint8_t b[WIRE],back[WIRE],prior[WIRE];int fd=-1;struct stat st;
    if(j->poisoned||!journal_live(j)){j->poisoned=true;return AJ_FENCE;}
    if(!encode(s,b)||(!init&&!encode(&j->s,prior)))return AJ_INVALID;
    fd=openat(j->dir,TEMP,O_RDWR|O_CREAT|O_EXCL|O_CLOEXEC|O_NOFOLLOW,0600);
    if(fd<0||fstat(fd,&st)||!regular(&st)||!checkpoint(j,op,AJ_TEMP_OPEN))goto fail;
    if(!full_write(fd,b,WIRE)||!checkpoint(j,op,AJ_TEMP_WRITTEN))goto fail;
    if(fsync(fd)||!checkpoint(j,op,AJ_TEMP_SYNCED))goto fail;
    if(!full_read(fd,back)||memcmp(back,b,WIRE)||!checkpoint(j,op,AJ_TEMP_VERIFIED))goto fail;
    if(!init&&(!marker(j->dir,back)||memcmp(back,prior,WIRE)))goto fail;
    if(!checkpoint(j,op,AJ_PRIOR_RECHECKED))goto fail;
    if(init){if(renameat2(j->dir,TEMP,j->dir,MARKER,RENAME_NOREPLACE))goto fail;}
    else if(renameat(j->dir,TEMP,j->dir,MARKER))goto fail;
    if(!checkpoint(j,op,AJ_REPLACED)||fsync(j->dir)||!marker(j->dir,back)||memcmp(b,back,WIRE)||
       !checkpoint(j,op,AJ_DIRECTORY_VERIFIED))goto fail;
    if(close(fd)){fd=-1;goto fail;}
    j->s=*s;return AJ_OK;
fail:
    if(fd>=0)close(fd);
    /* Do not attempt rollback after a possibly successful rename. Keep
     * known pending evidence and stop this service until verified reopen. */
    j->poisoned=true;return AJ_IO;
}
static bool is_empty_dir(int fd)
{
    int d=dup(fd);if(d<0)return false;DIR *p=fdopendir(d);if(!p){close(d);return false;}
    bool ok=true;struct dirent *e;errno=0;
    while((e=readdir(p)))if(strcmp(e->d_name,".")&&strcmp(e->d_name,"..")){ok=false;break;}
    if(errno)ok=false;
    closedir(p);return ok;
}
static bool remove_stale_temp(int dir)
{
    struct stat st;
    if(fstatat(dir,TEMP,&st,AT_SYMLINK_NOFOLLOW))return errno==ENOENT;
    if(!regular(&st))return false;
    /* This exact named temporary is only created under the held lock;
     * a failed old operation can leave it behind. Never restore it. */
    return unlinkat(dir,TEMP,0)==0&&fsync(dir)==0;
}
static int journal_open_fd(int root_fd,int create,atlas_journal_hook hook,void *context,
    atlas_journal_guard guard,void *guard_context,atlas_journal **out)
{
    if(!out)return AJ_INVALID;
    *out=NULL;
    if(root_fd<0||(create!=0&&create!=1))return AJ_INVALID;
    atlas_journal *j=calloc(1,sizeof *j);if(!j)return AJ_IO;
    atomic_init(&j->service_claimed,false);j->dir=-1;j->lock=-1;j->hook=hook;j->hook_context=context;j->guard=guard;j->guard_context=guard_context;int code=AJ_CORRUPT;struct stat st;
    j->dir=openat(root_fd,".",O_DIRECTORY|O_RDONLY|O_CLOEXEC|O_NOFOLLOW);
    if(j->dir<0||fstat(j->dir,&st)||!S_ISDIR(st.st_mode)||st.st_uid!=geteuid()||(st.st_mode&07777)!=0700)goto fail;
    if(!journal_live(j))goto fail;
    if(create){
        if(!is_empty_dir(j->dir))goto fail;
        j->lock=openat(j->dir,LOCK,O_RDWR|O_CREAT|O_EXCL|O_CLOEXEC|O_NOFOLLOW,0600);
        if(j->lock<0||fstat(j->lock,&st)||!regular(&st))goto fail;
    }else{
        j->lock=pin_regular(j->dir,LOCK,O_RDWR);if(j->lock<0)goto fail;
    }
    if(flock(j->lock,LOCK_EX|LOCK_NB)){code=(errno==EWOULDBLOCK||errno==EAGAIN)?AJ_BUSY:AJ_IO;goto fail;}
    if(!journal_live(j))goto fail;
    if(create){
        if(fsync(j->lock)||fsync(j->dir)){code=AJ_IO;goto fail;}
    }else{
        uint8_t b[WIRE];if(!marker(j->dir,b)||!decode(b,&j->s)||!remove_stale_temp(j->dir))goto fail;
    }
    if(j->s.boot==UINT64_MAX){code=AJ_EXHAUSTED;goto fail;}
    atlas_journal_snapshot s=j->s;s.boot++;
    code=persist(j,&s,AJ_BOOT,create!=0);if(code!=AJ_OK)goto fail;
    *out=j;return AJ_OK;
fail:
    atlas_journal_close(j);return code;
}
int atlas_journal_open(const char *path,int create,atlas_journal_hook hook,void *context,atlas_journal **out)
{
    if(!out)return AJ_INVALID;
    *out=NULL;if(!path||(create!=0&&create!=1))return AJ_INVALID;
    int fd=open(path,O_DIRECTORY|O_RDONLY|O_CLOEXEC|O_NOFOLLOW);
    if(fd<0)return AJ_CORRUPT;
    int c=journal_open_fd(fd,create,hook,context,NULL,NULL,out);close(fd);return c;
}
int atlas_journal_open_guarded(int fd,int create,atlas_journal_hook hook,void *context,
    atlas_journal_guard guard,void *guard_context,atlas_journal **out)
{
    if(!out)return AJ_INVALID;
    *out=NULL;if(!guard)return AJ_INVALID;
    return journal_open_fd(fd,create,hook,context,guard,guard_context,out);
}
void atlas_journal_close(atlas_journal *j)
{
    if(!j)return;
    if(j->lock>=0)close(j->lock);
    if(j->dir>=0)close(j->dir);
    OPENSSL_cleanse(j,sizeof *j);free(j);
}
int atlas_journal_claim_service(atlas_journal *j)
{
    if(!j)return AJ_INVALID;
    if(j->poisoned||!journal_live(j))return AJ_FENCE;
    return atomic_exchange(&j->service_claimed,true)?AJ_BUSY:AJ_OK;
}
int atlas_journal_state(const atlas_journal *j,atlas_journal_snapshot *s)
{
    if(!j||!s)return AJ_INVALID;
    memset(s,0,sizeof *s);
    if(j->poisoned||!journal_live(j))return AJ_FENCE;
    *s=j->s;return AJ_OK;
}
int atlas_journal_begin(atlas_journal *j,const atlas_fwr_ingress *g,const atlas_fwr_receipt *prior,
    const char *name,int replace,uint32_t len,const uint8_t digest[32],uint64_t *serial)
{
    if(!serial)return AJ_INVALID;
    *serial=0;
    if(!j||!g||!prior||!name||!digest)return AJ_INVALID;
    if(j->poisoned||!journal_live(j)||j->s.phase!=AJ_CLEAR)return AJ_FENCE;
    if(g->boot!=j->s.boot||!g->lease||!g->owner)return AJ_STALE;
    if(j->s.serial==UINT64_MAX)return AJ_EXHAUSTED;
    size_t n=strnlen(name,17);if(!n||n>16||(replace!=0&&replace!=1)||len>ATLAS_FWR_MAX_FILE)return AJ_INVALID;
    atlas_journal_snapshot s=j->s;
    s.serial++;s.origin_boot=s.boot;s.lease=g->lease;s.owner=g->owner;s.phase=AJ_PENDING;s.replace=(uint8_t)replace;
    s.length=len;memcpy(s.name,name,n);memcpy(s.digest,digest,32);s.prior=*prior;
    int c=persist(j,&s,AJ_BEGIN,false);if(c==AJ_OK)*serial=s.serial;return c;
}
int atlas_journal_note(atlas_journal *j,uint64_t serial,const atlas_fwr_receipt *r)
{
    if(!j||!r)return AJ_INVALID;
    if(j->poisoned||!journal_live(j))return AJ_FENCE;
    if(!serial||serial!=j->s.serial)return AJ_STALE;
    if(j->s.phase!=AJ_PENDING)return AJ_FENCE;
    if(!empty(&j->s.proposed))return same(&j->s.proposed,r)?AJ_OK:AJ_STALE;
    if(!possible(&j->s.prior,r))return AJ_INVALID;
    atlas_journal_snapshot s=j->s;s.proposed=*r;
    return persist(j,&s,AJ_NOTE,false);
}
int atlas_journal_reconcile(atlas_journal *j,uint64_t serial,const atlas_fwr_receipt *r,uint8_t *c)
{
    if(!c)return AJ_INVALID;
    *c=AJ_NONE;
    if(!j||!r||!good_receipt(r))return AJ_INVALID;
    if(j->poisoned||!journal_live(j))return AJ_FENCE;
    if(!serial||serial!=j->s.serial)return AJ_STALE;
    if(j->s.phase==AJ_CLEAR)return AJ_FENCE;
    if(j->s.phase==AJ_RESOLVED){
        if(!same(&j->s.observed,r)){*c=AJ_OTHER;return AJ_MANUAL;}
        *c=j->s.outcome;return AJ_OK;
    }
    uint8_t kind;
    if(same(&j->s.prior,r))kind=AJ_PRIOR;
    else if(!empty(&j->s.proposed)&&same(&j->s.proposed,r))kind=AJ_PROPOSED;
    else{*c=AJ_OTHER;return AJ_MANUAL;}
    atlas_journal_snapshot s=j->s;s.observed=*r;s.outcome=kind;s.phase=AJ_RESOLVED;
    int code=persist(j,&s,AJ_RECONCILE,false);if(code==AJ_OK)*c=kind;return code;
}
int atlas_journal_release(atlas_journal *j,uint64_t serial,const atlas_fwr_receipt *r,int drained)
{
    if(!j||!r||!good_receipt(r))return AJ_INVALID;
    if(j->poisoned||!journal_live(j))return AJ_FENCE;
    if(!serial||serial!=j->s.serial)return AJ_STALE;
    if(j->s.phase!=AJ_RESOLVED||drained!=1)return AJ_FENCE;
    if(!same(&j->s.observed,r))return AJ_MANUAL;
    atlas_journal_snapshot s={0};s.boot=j->s.boot;s.serial=j->s.serial;
    return persist(j,&s,AJ_RELEASE,false);
}
