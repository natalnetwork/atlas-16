/* DOS2c portable file-write RPC, no MMIO, path access or raw sector writes. */
#include "atlas_file_rpc.h"
#include <inttypes.h>
#include <openssl/crypto.h>
#include <openssl/evp.h>
#include <pthread.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { BEGIN=1,CHUNK,STATUS,COMMIT,ABORT,RELEASE,RECONCILE=128 };
enum { EMPTY=0,STAGING=1,TERMINAL=2 };
typedef struct {
    uint8_t op;
    uint16_t flags,owner,bytes;
    uint64_t boot;
    uint32_t epoch,txid,offset;
    uint8_t name[16],payload[512];
} request;
struct atlas_fwr {
    pthread_mutex_t lock;
    atlas_fwr_backend backend;
    uint64_t boot,last_time,deadline;
    uint32_t timeout,epoch_counter,txn_counter,epoch,txid,length,received;
    bool clock_seen,bound,revoked,resolved;
    uint8_t state;
    atlas_fwr_ingress ingress;
    atlas_fwr_receipt prior,proposed;
    atlas_fwr_catalog catalog;
    char name[17];
    int replace;
    uint8_t digest[32],*data;
    uint32_t last_offset;
    uint16_t last_length;
    atlas_fwr_result terminal;
};
static uint16_t le16(const uint8_t *p){return (uint16_t)((uint16_t)p[0]|((uint16_t)p[1]<<8));}
static uint32_t le32(const uint8_t *p){return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);}
static uint64_t le64(const uint8_t *p){return (uint64_t)le32(p)|((uint64_t)le32(p+4)<<32);}
static void wr16(uint8_t *p,uint16_t v){p[0]=(uint8_t)v;p[1]=(uint8_t)(v>>8);}
static void wr32(uint8_t *p,uint32_t v){for(unsigned i=0;i<4;i++) p[i]=(uint8_t)(v>>(i*8));}
static void wr64(uint8_t *p,uint64_t v){wr32(p,(uint32_t)v);wr32(p+4,(uint32_t)(v>>32));}
static uint32_t crc32(const uint8_t *p,size_t n)
{
    uint32_t c=UINT32_MAX;
    for(size_t i=0;i<n;i++){
        c^=p[i];
        for(unsigned j=0;j<8;j++) c=(c>>1)^((0u-(c&1u))&UINT32_C(0xedb88320));
    }
    return ~c;
}
static bool zero(const void *p,size_t n)
{
    const uint8_t *b=p;
    for(size_t i=0;i<n;i++) if(b[i]) return false;
    return true;
}
static bool name16(const uint8_t *p,bool empty)
{
    if(!p[0]) return empty&&zero(p,16);
    for(unsigned i=0;i<16;i++){
        uint8_t c=p[i];
        if(!c) return zero(p+i,16-i);
        if((c>='A'&&c<='Z')||(c>='0'&&c<='9')) continue;
        if(!i||(c!='.'&&c!='_'&&c!='-')) return false;
    }
    return true;
}
static bool cname(const char p[17],bool empty){return p[16]==0&&name16((const uint8_t*)p,empty);}
static bool good_receipt(const atlas_fwr_receipt *r)
{
    char prefix[22];
    int n=snprintf(prefix,sizeof prefix,"GEN-%016" PRIX64 "-",r->generation);
    if(n!=21||r->sectors<2||r->sectors>32767||memcmp(prefix,r->image_name,21)||
       memcmp(r->image_name+53,".IMG",5)) return false;
    for(unsigned i=21;i<53;i++){
        char c=r->image_name[i];
        if(!((c>='0'&&c<='9')||(c>='a'&&c<='f'))) return false;
    }
    return true;
}
static bool eq_receipt(const atlas_fwr_receipt *a,const atlas_fwr_receipt *b)
{
    return a->generation==b->generation&&a->sectors==b->sectors&&
           !memcmp(a->image_name,b->image_name,58)&&!memcmp(a->digest,b->digest,32);
}
static bool no_receipt(const atlas_fwr_receipt *a)
{
    return a->generation==0&&a->sectors==0&&zero(a->image_name,58)&&zero(a->digest,32);
}
static bool next_receipt(const atlas_fwr_receipt *prior,const atlas_fwr_receipt *after)
{
    return good_receipt(after)&&prior->generation!=UINT64_MAX&&after->generation==prior->generation+1;
}
static bool good_catalog(const atlas_fwr_catalog *c)
{
    if(c->count>ATLAS_FWR_MAX_FILES) return false;
    for(unsigned i=0;i<c->count;i++){
        if(!cname(c->names[i],false)) return false;
        for(unsigned j=0;j<i;j++) if(!memcmp(c->names[i],c->names[j],17)) return false;
    }
    return true;
}
static bool exists(const atlas_fwr *s,const uint8_t *name)
{
    for(unsigned i=0;i<s->catalog.count;i++) if(!memcmp(s->catalog.names[i],name,16)) return true;
    return false;
}
static atlas_fwr_result blank(uint16_t code,uint8_t outcome)
{
    atlas_fwr_result r={0};r.code=code;r.outcome=outcome;r.lba=UINT32_MAX;return r;
}
/* Only expected backend error codes are allowed; unrecognized or
 * internally inconsistent completion never becomes a durable success. */
static bool backend_error(uint16_t code)
{
    switch(code){
    case FWR_BUSY: case FWR_STALE_GENERATION: case FWR_BLOCKED_WRITE:
    case FWR_BLOCKED_READ: case FWR_VERIFY_MISMATCH: case FWR_WRITE_IO:
    case FWR_READ_IO: case FWR_BACKEND_FAILURE: case FWR_ACCESS:
    case FWR_NO_SPACE: case FWR_WRITE_PROTECTED: case FWR_IMAGE_LOCKED:
    case FWR_INVALID_IMAGE: case FWR_INVALID_MARKER: case FWR_INVALID_REQUEST:
    case FWR_GENERATION_EXHAUSTED: case FWR_INPUT: case FWR_INVALID:
    case FWR_IO: case FWR_READ_TIMEOUT: case FWR_WRITE_TIMEOUT:
        return true;
    default:return false;
    }
}
static bool good_diag(const atlas_fwr_result *r)
{
    return !r->reserved&&r->phase<=FWR_PHASE_PREPARE&&r->attempts<=8&&
           (r->lba==UINT32_MAX||r->lba<32767)&&cname(r->affected,true);
}
static bool empty_diag(const atlas_fwr_result *r)
{
    return !r->phase&&!r->attempts&&!r->os_errno&&r->lba==UINT32_MAX&&zero(r->affected,17);
}
static void free_stage(atlas_fwr *s)
{
    if(s->data){OPENSSL_cleanse(s->data,s->length);free(s->data);s->data=NULL;}
    s->last_length=0;
}
static void clear(atlas_fwr *s)
{
    free_stage(s);s->bound=false;s->revoked=false;s->resolved=false;
    s->state=EMPTY;s->epoch=0;s->txid=0;s->length=0;s->received=0;
    memset(&s->ingress,0,sizeof s->ingress);
    memset(&s->catalog,0,sizeof s->catalog);
    memset(&s->prior,0,sizeof s->prior);memset(&s->proposed,0,sizeof s->proposed);
    memset(s->name,0,sizeof s->name);memset(s->digest,0,sizeof s->digest);
    s->terminal=blank(FWR_OK,FWR_NONE);s->deadline=0;s->replace=0;s->last_offset=0;
}
static bool same_ingress(const atlas_fwr *s,const atlas_fwr_ingress *g)
{
    return s->bound&&g&&g->boot==s->ingress.boot&&g->owner==s->ingress.owner&&g->lease==s->ingress.lease;
}
static bool unknown(const atlas_fwr *s)
{
    return s->state==TERMINAL&&s->terminal.outcome==FWR_UNKNOWN&&!s->resolved;
}
static bool clock_valid(atlas_fwr *s,uint64_t now)
{
    if(s->clock_seen&&now<s->last_time) return false;
    s->clock_seen=true;s->last_time=now;return true;
}
static bool expired(atlas_fwr *s,uint64_t now)
{
    if(s->state==STAGING&&now>=s->deadline){clear(s);return true;}
    return false;
}
static bool parse(const uint8_t *p,size_t n,request *q)
{
    if(n!=ATLAS_FWR_REQUEST_BYTES||memcmp(p,"AFW1",4)||p[4]!=1||
       le32(p+560)!=crc32(p,560)) return false;
    q->op=p[5];q->flags=le16(p+6);q->boot=le64(p+8);q->epoch=le32(p+16);
    q->owner=le16(p+20);q->bytes=le16(p+22);q->txid=le32(p+24);q->offset=le32(p+28);
    if(q->op<BEGIN||q->op>RELEASE||q->bytes>512||
       !zero(p+48+q->bytes,512-q->bytes)) return false;
    if(q->op==BEGIN){
        if(q->flags>1||q->txid||q->bytes!=32)return false;
    }else{
        if(q->flags||!zero(p+32,16))return false;
        if(q->op!=CHUNK&&(q->offset||q->bytes))return false;
    }
    memcpy(q->name,p+32,16);memcpy(q->payload,p+48,512);return true;
}
static void reply(uint8_t *p,const request *q,const atlas_fwr *s,uint16_t code,bool stage,const atlas_fwr_result *result)
{
    memset(p,0,ATLAS_FWR_REPLY_BYTES);memcpy(p,"AFR1",4);p[4]=1;
    if(q){p[5]=q->op;wr64(p+8,q->boot);wr32(p+16,q->epoch);wr16(p+20,q->owner);wr32(p+24,q->txid);}
    wr16(p+6,code);wr32(p+80,UINT32_MAX);
    if(stage&&s){
        p[23]=s->state;wr32(p+24,s->txid);wr32(p+28,s->received);wr32(p+32,s->length);
        memcpy(p+88,s->name,16);
    }
    if(result){
        wr16(p+6,result->code);p[22]=result->outcome;
        if(result->outcome==FWR_COMMITTED||result->outcome>=FWR_PROPOSED_VISIBLE){
            wr64(p+36,result->receipt.generation);wr32(p+44,result->receipt.sectors);
            memcpy(p+48,result->receipt.digest,32);
        }
        wr32(p+80,result->lba);p[84]=result->phase;p[85]=result->attempts;
        wr16(p+86,result->os_errno);memcpy(p+104,result->affected,16);
    }
    wr32(p+120,crc32(p,120));
}
atlas_fwr *atlas_fwr_create(const atlas_fwr_backend *backend,uint64_t boot,uint32_t idle_ms)
{
    if(!backend||!backend->admit||!backend->save||!backend->inspect||
       !boot||idle_ms<1000||idle_ms>300000)return NULL;
    atlas_fwr *s=calloc(1,sizeof *s);
    if(!s)return NULL;
    if(pthread_mutex_init(&s->lock,NULL)){free(s);return NULL;}
    s->backend=*backend;s->boot=boot;s->timeout=idle_ms;return s;
}
void atlas_fwr_destroy(atlas_fwr *s)
{
    if(!s)return;
    /* External dispatcher must have quiesced callers and retained any
     * unknown evidence before shutdown. No persistent media action. */
    clear(s);pthread_mutex_destroy(&s->lock);OPENSSL_cleanse(s,sizeof *s);free(s);
}
uint16_t atlas_fwr_bind(atlas_fwr *s,const atlas_fwr_ingress *g,const atlas_fwr_receipt *r,uint64_t now,uint32_t *epoch)
{
    if(!s||!epoch)return FWR_BAD_RECEIPT;
    *epoch=0;
    pthread_mutex_lock(&s->lock);
    uint16_t code=FWR_OK;
    if(!g||g->boot!=s->boot||!g->lease||!g->owner){code=FWR_BAD_OWNER;goto done;}
    if(!clock_valid(s,now)){code=FWR_CLOCK_FAULT;goto done;}
    expired(s,now);
    if(unknown(s)){code=FWR_UNCERTAIN;goto done;}
    if(s->bound){code=FWR_BUSY;goto done;}
    if(!r||!good_receipt(r)){code=FWR_BAD_RECEIPT;goto done;}
    if(s->epoch_counter==UINT32_MAX){code=FWR_ID_EXHAUSTED;goto done;}
    /* Keep candidate inputs local until complete catalog verification. */
    atlas_fwr_catalog catalog={0};atlas_fwr_receipt prior=*r,requested=prior;
    atlas_fwr_ingress ingress=*g;
    code=s->backend.admit(s->backend.context,&requested,&catalog);
    if(code!=FWR_OK){if(!backend_error(code))code=FWR_BACKEND_FAILURE;goto done;}
    if(!good_catalog(&catalog)||!good_receipt(&catalog.observed)){code=FWR_INVALID_IMAGE;goto done;}
    if(!eq_receipt(&prior,&catalog.observed)){code=FWR_STALE_GENERATION;goto done;}
    s->catalog=catalog;s->prior=prior;s->ingress=ingress;
    s->epoch=++s->epoch_counter;s->bound=true;*epoch=s->epoch;
done:
    pthread_mutex_unlock(&s->lock);return code;
}
static uint16_t begin(atlas_fwr *s,const request *q,uint64_t now)
{
    if(s->state!=EMPTY)return FWR_BUSY;
    if(!name16(q->name,false))return FWR_BAD_NAME;
    if(q->offset>ATLAS_FWR_MAX_FILE)return FWR_BAD_LENGTH;
    if(exists(s,q->name)&&!(q->flags&1))return FWR_EXISTS;
    if(s->txn_counter==UINT32_MAX)return FWR_ID_EXHAUSTED;
    if(now>UINT64_MAX-s->timeout)return FWR_CLOCK_FAULT;
    uint8_t *data=q->offset?malloc(q->offset):NULL;
    if(q->offset&&!data)return FWR_ALLOC;
    s->data=data;s->length=q->offset;s->replace=q->flags&1;s->txid=++s->txn_counter;
    memcpy(s->name,q->name,16);s->name[16]=0;
    memcpy(s->digest,q->payload,32);s->deadline=now+s->timeout;s->state=STAGING;return FWR_OK;
}
static uint16_t chunk(atlas_fwr *s,const request *q,uint64_t now)
{
    if(s->state==TERMINAL)return FWR_TERMINAL;
    if(!q->bytes)return FWR_BAD_CHUNK;
    if(s->last_length&&q->offset==s->last_offset&&q->bytes==s->last_length&&
       !memcmp(s->data+s->last_offset,q->payload,q->bytes))return FWR_OK;
    if(q->offset!=s->received)return FWR_BAD_OFFSET;
    if(q->bytes>s->length-s->received)return FWR_BAD_CHUNK;
    if(now>UINT64_MAX-s->timeout)return FWR_CLOCK_FAULT;
    memcpy(s->data+s->received,q->payload,q->bytes);
    s->last_offset=s->received;s->last_length=q->bytes;s->received+=q->bytes;
    s->deadline=now+s->timeout;return FWR_OK;
}
static void finish(atlas_fwr *s,atlas_fwr_result r)
{
    s->terminal=r;s->state=TERMINAL;free_stage(s);
}
/* A separate verified read-only observation, not an instruction to
 * repeat a write. Only a canonical success with NONE outcome can serve
 * as a current-generation witness. */
static atlas_fwr_result observe(atlas_fwr *s)
{
    atlas_fwr_result r=blank(FWR_BACKEND_FAILURE,FWR_UNKNOWN);
    if(s->backend.inspect(s->backend.context,&r))return blank(FWR_BACKEND_FAILURE,FWR_UNKNOWN);
    if(r.code==FWR_OK&&r.outcome==FWR_NONE&&good_receipt(&r.receipt)&&good_diag(&r)&&empty_diag(&r))return r;
    if(backend_error(r.code)&&good_diag(&r)){
        r.outcome=FWR_UNKNOWN;memset(&r.receipt,0,sizeof r.receipt);return r;
    }
    return blank(FWR_BACKEND_OUTCOME_INVALID,FWR_UNKNOWN);
}
static uint16_t commit(atlas_fwr *s)
{
    if(s->state==TERMINAL)return FWR_OK;
    if(s->received!=s->length)return FWR_INCOMPLETE;
    uint8_t digest[32];unsigned n=0;
    if(!EVP_Digest(s->data,s->length,digest,&n,EVP_sha256(),NULL)||n!=32){
        finish(s,blank(FWR_HASH_FAULT,FWR_UNCHANGED));return FWR_OK;
    }
    if(CRYPTO_memcmp(s->digest,digest,32)){
        finish(s,blank(FWR_DIGEST_MISMATCH,FWR_UNCHANGED));return FWR_OK;
    }
    /* Latch before potentially irreversible callback. No automatic replay. */
    s->state=TERMINAL;s->terminal=blank(FWR_COMMIT_STARTED,FWR_UNKNOWN);
    atlas_fwr_result r=blank(FWR_BACKEND_FAILURE,FWR_UNKNOWN);
    atlas_fwr_receipt prior=s->prior;char name[17];memcpy(name,s->name,17);
    int rc=s->backend.save(s->backend.context,&prior,name,s->replace,s->data,s->length,&r);
    if(rc){finish(s,blank(FWR_BACKEND_FAILURE,FWR_UNKNOWN));return FWR_OK;}
    if(r.outcome==FWR_COMMITTED&&r.code==FWR_OK&&good_diag(&r)&&empty_diag(&r)&&
       (eq_receipt(&s->prior,&r.receipt)||next_receipt(&s->prior,&r.receipt))){
        atlas_fwr_result observed=observe(s);
        if(observed.code==FWR_OK&&eq_receipt(&observed.receipt,&r.receipt)){
            finish(s,r);return FWR_OK;
        }
        /* Even a plausible success receipt is not a verified completion
         * without an exact read-only current-generation observation. */
        s->proposed=r.receipt;
        if(observed.code==FWR_OK)observed=blank(FWR_VERIFY_MISMATCH,FWR_UNKNOWN);
        finish(s,observed);return FWR_OK;
    }
    if((r.outcome==FWR_UNCHANGED||r.outcome==FWR_UNKNOWN)&&backend_error(r.code)&&good_diag(&r)){
        if(r.outcome==FWR_UNKNOWN&&!no_receipt(&r.receipt)){
            if(!next_receipt(&s->prior,&r.receipt)){
                finish(s,blank(FWR_BACKEND_OUTCOME_INVALID,FWR_UNKNOWN));return FWR_OK;
            }
            s->proposed=r.receipt;
        }
        /* Never publish an unverified prospective receipt as a commit. */
        memset(&r.receipt,0,sizeof r.receipt);finish(s,r);return FWR_OK;
    }
    finish(s,blank(FWR_BACKEND_OUTCOME_INVALID,FWR_UNKNOWN));return FWR_OK;
}
int atlas_fwr_exchange(atlas_fwr *s,const atlas_fwr_ingress *g,uint64_t now,const void *in,size_t n,void *out,size_t cap)
{
    if(!s||!out||cap<ATLAS_FWR_REPLY_BYTES)return -1;
    request q={0};uint8_t bytes[ATLAS_FWR_REQUEST_BYTES];uint8_t *p=out;
    /* Wrong length never reads input. Private local copy also permits
     * in/out aliasing. Actual ingress must supply an immutable snapshot. */
    if(!in||n!=sizeof bytes){reply(p,NULL,NULL,FWR_BAD_FRAME,false,NULL);return 0;}
    memcpy(bytes,in,sizeof bytes);
    if(!parse(bytes,sizeof bytes,&q)){reply(p,NULL,NULL,FWR_BAD_FRAME,false,NULL);return 0;}
    pthread_mutex_lock(&s->lock);
    uint16_t code=FWR_OK;bool stage=false;const atlas_fwr_result *result=NULL;
    if(s->revoked||!same_ingress(s,g)||q.boot!=s->boot||q.owner!=s->ingress.owner||q.epoch!=s->epoch){
        code=FWR_STALE_GRANT;goto done;
    }
    if(!clock_valid(s,now)){code=FWR_CLOCK_FAULT;goto done;}
    if(expired(s,now)){code=FWR_EXPIRED;goto done;}
    if(q.op==BEGIN){
        code=begin(s,&q,now);stage=code==FWR_OK;goto done;
    }
    if(s->state==EMPTY||!q.txid||q.txid!=s->txid){code=FWR_STALE_TRANSACTION;goto done;}
    switch(q.op){
    case CHUNK:code=chunk(s,&q,now);break;
    case STATUS:break;
    case COMMIT:code=commit(s);break;
    case ABORT:if(s->state==STAGING)finish(s,blank(FWR_ABORTED,FWR_UNCHANGED));break;
    case RELEASE:
        if(s->state!=TERMINAL)code=FWR_IN_PROGRESS;
        else if(unknown(s))code=FWR_UNCERTAIN;
        else clear(s);
        goto done;
    default:code=FWR_BAD_FRAME;goto done;
    }
    if(code==FWR_OK){stage=true;if(s->state==TERMINAL)result=&s->terminal;}
done:
    reply(p,&q,s,code,stage,result);pthread_mutex_unlock(&s->lock);return 0;
}
uint16_t atlas_fwr_revoke(atlas_fwr *s,const atlas_fwr_ingress *g)
{
    if(!s)return FWR_STALE_GRANT;
    pthread_mutex_lock(&s->lock);uint16_t r=FWR_OK;
    if(!same_ingress(s,g))r=FWR_STALE_GRANT;
    else if(unknown(s))s->revoked=true;
    else clear(s);
    pthread_mutex_unlock(&s->lock);return r;
}
uint16_t atlas_fwr_expire(atlas_fwr *s,uint64_t now)
{
    if(!s)return FWR_CLOCK_FAULT;
    pthread_mutex_lock(&s->lock);
    uint16_t r=!clock_valid(s,now)?FWR_CLOCK_FAULT:(expired(s,now)?FWR_EXPIRED:FWR_OK);
    pthread_mutex_unlock(&s->lock);return r;
}
int atlas_fwr_reconcile(atlas_fwr *s,void *out,size_t cap)
{
    if(!s||!out||cap<ATLAS_FWR_REPLY_BYTES)return -1;
    pthread_mutex_lock(&s->lock);request q={.op=RECONCILE};
    uint16_t code=FWR_OK;atlas_fwr_result r=blank(FWR_BACKEND_FAILURE,FWR_UNKNOWN);
    bool stage=false,drop=false,has_result=false;
    if(!unknown(s)){code=FWR_NO_UNCERTAIN;goto done;}
    q.boot=s->boot;q.epoch=s->epoch;q.owner=s->ingress.owner;q.txid=s->txid;
    if(!next_receipt(&s->prior,&s->proposed)&&!eq_receipt(&s->prior,&s->proposed)){
        code=FWR_MANUAL_RECONCILIATION_REQUIRED;goto done;
    }
    stage=true;has_result=true;r=observe(s);
    if(r.code==FWR_OK){
        r.outcome=eq_receipt(&r.receipt,&s->prior)?FWR_PRIOR_VISIBLE:
                  eq_receipt(&r.receipt,&s->proposed)?FWR_PROPOSED_VISIBLE:FWR_OTHER_GENERATION;
        r.code=FWR_RECONCILED;s->resolved=true;drop=s->revoked;
    }
done:
    reply(out,&q,s,code,stage,has_result?&r:NULL);
    if(drop)clear(s);
    pthread_mutex_unlock(&s->lock);return 0;
}

int atlas_fwr_capture_idle(atlas_fwr *s,const atlas_fwr_ingress *g)
{
    if(!s)return 0;
    pthread_mutex_lock(&s->lock);int ok=same_ingress(s,g)&&!s->revoked&&s->state==EMPTY;
    pthread_mutex_unlock(&s->lock);return ok;
}
