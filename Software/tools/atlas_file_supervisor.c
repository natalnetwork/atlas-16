/* DOS2m: trusted synchronous file-service supervisor. This is the
 * production-side control logic, not the physical register adapter. */
#include "atlas_file_supervisor.h"
#include <openssl/crypto.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

struct atlas_sup {
    atlas_journal *journal;
    atlas_durable *durable;
    atlas_sup_transport transport;
    atlas_sup_bulk bulk;
    atlas_sup_doc_route doc;
    bool doc_configured;
    void *finish_context;int (*finish_gate)(void *);
    atlas_fwr_ingress ingress;
    atlas_fwr_receipt witness;
    uint64_t boot,last_ms,last_progress;
    uint32_t idle_ms,last_id,epoch;
    bool active,drained,faulted,recovered,finish_prepared;
};
static bool same(const atlas_fwr_ingress *a,const atlas_fwr_ingress *b)
{
    return a->boot==b->boot&&a->lease==b->lease&&a->owner==b->owner;
}
static bool live(const atlas_sup *s)
{
    return s->transport.live(s->transport.context,&s->ingress,&s->witness)==1;
}
static bool valid(const atlas_sup_status *r)
{
    return r->phase<=SUP_FENCED&&r->armed<=1&&r->request<=1&&
        r->read_valid<=1&&r->rejected<=1&&r->quiescent<=1&&
        r->cpu_words<=282&&r->host_words<=282&&
        (r->read_valid||r->word==0)&&(!r->quiescent||!r->armed);
}
static bool step(atlas_sup *s,unsigned op,uint32_t id,uint16_t word,atlas_sup_status *r)
{
    memset(r,0,sizeof *r);
    const atlas_fwr_ingress *g=(s->active||op==SUP_ARM)?&s->ingress:NULL;
    return s->transport.step(s->transport.context,op,g,id,word,r)==0&&valid(r);
}
static bool quiet(const atlas_sup_status *r)
{
    return r->quiescent==1&&!r->armed&&!r->request&&!r->read_valid&&!r->rejected&&
        !r->cpu_words&&!r->host_words&&(r->phase==SUP_IDLE||r->phase==SUP_FENCED);
}
static bool drain(atlas_sup *s)
{
    atlas_sup_status r;
    s->drained=false;
    /* The accepted revoke and subsequent independent readback must
     * both prove quiescence. An ACK, a reset or just a command result
     * is not a drain proof. Do not retry an uncertain storage action. */
    if(!step(s,SUP_REVOKE,0,0,&r)||!quiet(&r)||
       !step(s,SUP_SNAPSHOT,0,0,&r)||!quiet(&r))return false;
    s->drained=true;return true;
}
static int fence(atlas_sup *s)
{
    s->faulted=true;s->recovered=false;s->drained=false;s->finish_prepared=false;
    if(s->doc_configured)s->doc.revoke(s->doc.context);
    /* Withdrawal is independent of backend journal release. The durable
     * revoke is safe even if a guest RELEASE already retired its RPC. */
    if(s->active)(void)atlas_durable_revoke(s->durable,&s->ingress);
    /* Best effort REVOKE now; finish requires a new complete drain
     * proof rather than trusting this individual command. */
    atlas_sup_status r;(void)step(s,SUP_REVOKE,0,0,&r);
    return SUP_FAULT;
}
static bool phase(const atlas_sup *s,const atlas_sup_status *r,unsigned p,
                  uint32_t id,unsigned cpu,unsigned host,unsigned read)
{
    return same(&r->tag,&s->ingress)&&r->armed&&!r->rejected&&
        r->phase==p&&r->id==id&&r->cpu_words==cpu&&r->host_words==host&&
        r->read_valid==read&&r->request==(p==SUP_QUEUED);
}
atlas_sup *atlas_sup_create(atlas_journal *j,const atlas_durable_backend *b,
                            const atlas_sup_transport *t,uint32_t idle)
{
    atlas_journal_snapshot state;
    if(!j||!b||!t||!t->step||!t->live||!idle||atlas_journal_state(j,&state)!=AJ_OK)return NULL;
    atlas_sup *s=calloc(1,sizeof *s);if(!s)return NULL;
    s->durable=atlas_durable_create(j,b,idle);
    if(!s->durable){free(s);return NULL;}
    s->journal=j;s->transport=*t;s->boot=state.boot;s->idle_ms=idle;
    return s;
}
atlas_sup *atlas_sup_create_bulk(atlas_journal *j,const atlas_durable_backend *b,
                                 const atlas_sup_transport *t,const atlas_sup_bulk *bulk,uint32_t idle)
{
    if(!bulk||!bulk->capture||!bulk->publish)return NULL;
    atlas_sup *s=atlas_sup_create(j,b,t,idle);
    if(s)s->bulk=*bulk;
    return s;
}
void atlas_sup_destroy(atlas_sup *s)
{
    if(!s)return;
    /* Best-effort withdrawal without durable release; only finish
     * can prove drain/reconcile. A crash retains the external journal. */
    if(s->doc_configured)s->doc.revoke(s->doc.context);
    if(s->active){(void)atlas_durable_revoke(s->durable,&s->ingress);atlas_sup_status r;(void)step(s,SUP_REVOKE,0,0,&r);}
    atlas_durable_destroy(s->durable);
    OPENSSL_cleanse(s,sizeof *s);free(s);
}
int atlas_sup_bind(atlas_sup *s,const atlas_fwr_ingress *g,const atlas_fwr_receipt *w,
                   uint64_t now,uint32_t *epoch,uint16_t *why)
{
    if(epoch)*epoch=0;
    if(why)*why=FWR_BAD_OWNER;
    if(!s||!g||!w||!epoch||!why)return SUP_INVALID;
    if(s->active||!s->drained||s->faulted){*why=FWR_BUSY;return SUP_DENIED;}
    if(atlas_durable_restart_required(s->durable)){*why=FWR_UNCERTAIN;return SUP_RESTART;}
    atlas_journal_snapshot j;
    if(atlas_journal_state(s->journal,&j)!=AJ_OK||j.phase!=AJ_CLEAR){*why=FWR_UNCERTAIN;return SUP_NEEDS_RECOVERY;}
    if(g->boot!=s->boot||!g->lease||!g->owner||now<s->last_ms){*why=FWR_STALE_GRANT;return SUP_DENIED;}
    if(s->transport.live(s->transport.context,g,w)!=1)return SUP_DENIED;
    atlas_sup_status r;
    if(!step(s,SUP_SNAPSHOT,0,0,&r)||!quiet(&r)){*why=FWR_UNCERTAIN;return fence(s);}
    uint32_t granted=0;*why=atlas_durable_bind(s->durable,g,w,now,&granted);
    if(*why!=FWR_OK)return SUP_DENIED;
    s->ingress=*g;s->witness=*w;s->active=true;s->drained=false;s->finish_prepared=false;s->last_id=0;
    s->last_ms=s->last_progress=now;s->recovered=false;s->epoch=granted;
    if(s->doc_configured&&s->doc.bind(s->doc.context,g,w,granted)!=0){*why=FWR_ACCESS;return fence(s);}
    /* No command reads guest-supplied ingress. The independently bound
     * live witness is rechecked before allowing the transport to arm. */
    if(!live(s)||!step(s,SUP_ARM,0,0,&r)||!phase(s,&r,SUP_IDLE,0,0,0,0)||!live(s)){
        *why=FWR_UNCERTAIN;return fence(s);
    }
    *epoch=granted;return SUP_OK;
}
int atlas_sup_pump(atlas_sup *s,uint64_t now)
{
    if(!s)return SUP_INVALID;
    if(!s->active||s->finish_prepared)return SUP_DENIED;
    if(s->faulted)return SUP_FAULT;
    if(s->drained)return SUP_NEEDS_RECOVERY;
    if(now<s->last_ms||now-s->last_progress>s->idle_ms||!live(s))return fence(s);
    s->last_ms=now;
    atlas_sup_status r;
    if(!step(s,SUP_SNAPSHOT,0,0,&r)||!r.armed||!same(&r.tag,&s->ingress)||r.rejected||r.read_valid)
        return fence(s);
    if(r.phase==SUP_IDLE){
        if(r.request||r.cpu_words||r.host_words||r.id!=s->last_id)return fence(s);
        return SUP_WAIT;
    }
    if(r.phase==SUP_FILL){
        if(r.request||r.host_words||r.id!=s->last_id)return fence(s);
        return SUP_WAIT;
    }
    if(r.phase==SUP_READY){
        if(r.request||!s->last_id||r.id!=s->last_id||r.host_words!=62||r.cpu_words>62)return fence(s);
        return SUP_WAIT;
    }
    uint32_t id=r.id;
    if(!id||id<=s->last_id||!phase(s,&r,SUP_QUEUED,id,282,0,0)||!live(s))return fence(s);
    /* The request ID is consumed even if CLAIM fails ambiguously.
     * Never re-exchange a possibly executed request. */
    s->last_id=id;
    uint8_t input[ATLAS_FWR_REQUEST_BYTES]={0},output[ATLAS_FWR_REPLY_BYTES]={0};
    bool ok;
    if(s->bulk.capture){
        memset(&r,0,sizeof r);
        ok=s->bulk.capture(s->bulk.context,&s->ingress,id,input,&r)==0&&valid(&r)&&
           phase(s,&r,SUP_CLAIMED,id,282,282,0);
    }else{
    ok=step(s,SUP_CLAIM,id,0,&r)&&phase(s,&r,SUP_CLAIMED,id,282,0,0);
    for(unsigned i=0;ok&&i<282;i++){
        ok=step(s,SUP_READ,id,0,&r)&&phase(s,&r,SUP_CLAIMED,id,282,i+1,1);
        if(ok){input[2*i]=(uint8_t)r.word;input[2*i+1]=(uint8_t)(r.word>>8);}
    }
    }
    /* Full, coherent private capture before any backend call. Loss of
     * ownership during a synchronous commit may still leave a durable
     * result; check again before allowing any response publication. */
    if(ok){
        if(s->doc_configured&&!memcmp(input,"ADC1",4))
            ok=live(s)&&atlas_durable_capture_idle(s->durable,&s->ingress)&&
                s->doc.exchange(s->doc.context,input,output)==0&&live(s);
        else
            ok=(!s->doc_configured||s->doc.idle(s->doc.context)==1)&&live(s)&&
                atlas_durable_exchange(s->durable,&s->ingress,now,input,sizeof input,output,sizeof output)==0&&live(s);
    }
    if(s->bulk.publish){
        memset(&r,0,sizeof r);
        if(ok)ok=live(s)&&s->bulk.publish(s->bulk.context,&s->ingress,id,output,&r)==0&&
                 valid(&r)&&phase(s,&r,SUP_READY,id,0,62,0)&&live(s);
    }else{
    if(ok)ok=step(s,SUP_RESPONSE_BEGIN,id,0,&r)&&phase(s,&r,SUP_RESPONSE,id,282,0,0);
    for(unsigned i=0;ok&&i<62;i++){
        uint16_t w=(uint16_t)((uint16_t)output[2*i]|((uint16_t)output[2*i+1]<<8));
        ok=step(s,SUP_WRITE,id,w,&r)&&phase(s,&r,SUP_RESPONSE,id,282,i+1,0);
    }
    if(ok)ok=live(s)&&step(s,SUP_PUBLISH,id,0,&r)&&phase(s,&r,SUP_READY,id,0,62,0)&&live(s);
    }
    OPENSSL_cleanse(input,sizeof input);OPENSSL_cleanse(output,sizeof output);
    if(!ok)return fence(s);
    s->last_progress=now;
    return SUP_OK;
}
int atlas_sup_recover(atlas_sup *s,uint8_t *kind,atlas_fwr_receipt *r)
{
    if(kind)*kind=AJ_NONE;
    if(r)memset(r,0,sizeof *r);
    if(!s||!kind||!r)return SUP_INVALID;
    if(!s->drained)return SUP_DENIED;
    /* No path can publish or admit while recovery is outstanding. */
    atlas_sup_status q;
    if(!step(s,SUP_SNAPSHOT,0,0,&q)||!quiet(&q))return fence(s);
    if(s->finish_gate&&s->finish_gate(s->finish_context)!=1)return fence(s);
    int c=atlas_durable_recover(s->durable,kind,r);
    if(c!=AJ_OK)return SUP_NEEDS_RECOVERY;
    s->recovered=true;return SUP_OK;
}
int atlas_sup_withdraw(atlas_sup *s){return s?fence(s):SUP_INVALID;}
int atlas_sup_prepare_finish(atlas_sup *s)
{
    if(!s)return SUP_INVALID;
    if(!s->active||s->faulted||s->drained||s->finish_prepared)return SUP_DENIED;
    atlas_sup_status q;
    if(!live(s)||!step(s,SUP_SNAPSHOT,0,0,&q)||!phase(s,&q,SUP_IDLE,s->last_id,0,0,0)||!live(s))
        return fence(s);
    /* No further trusted pump or save can run until finish/recovery.
     * A later guest request cannot be serviced or reach persistence. */
    s->finish_prepared=true;return SUP_OK;
}
int atlas_sup_finish(atlas_sup *s)
{
    if(!s)return SUP_INVALID;
    if(s->active&&!s->faulted&&!s->drained&&!s->finish_prepared){
        /* An ordinary session ends only after the actual guest has
         * consumed and ACKed the last response. A trusted shutdown
         * can withdraw early, but then a retained intent/result
         * requires explicit recovery rather than normal release. */
        atlas_sup_status q;
        if(!step(s,SUP_SNAPSHOT,0,0,&q)||!phase(s,&q,SUP_IDLE,s->last_id,0,0,0)){
            s->faulted=true;s->recovered=false;
        }
    }
    if(s->doc_configured)s->doc.revoke(s->doc.context);
    if(s->active){if(atlas_durable_revoke(s->durable,&s->ingress)!=AJ_OK)return fence(s);}
    if(!drain(s))return fence(s);
    if(s->finish_gate&&s->finish_gate(s->finish_context)!=1)return fence(s);
    atlas_journal_snapshot j;
    if(atlas_journal_state(s->journal,&j)!=AJ_OK)return SUP_NEEDS_RECOVERY;
    if(j.phase==AJ_PENDING||((!s->active||s->faulted)&&j.phase!=AJ_CLEAR&&!s->recovered))return SUP_NEEDS_RECOVERY;
    if(s->active||j.phase!=AJ_CLEAR){
        int c=atlas_durable_finish(s->durable,s->active?&s->ingress:NULL,1);
        if(c!=AJ_OK)return SUP_NEEDS_RECOVERY;
    }
    s->active=false;s->faulted=false;s->recovered=false;s->finish_prepared=false;s->last_id=0;s->epoch=0;
    OPENSSL_cleanse(&s->ingress,sizeof s->ingress);
    OPENSSL_cleanse(&s->witness,sizeof s->witness);
    return atlas_durable_restart_required(s->durable)?SUP_RESTART:SUP_OK;
}

int atlas_sup_set_finish_gate(atlas_sup *s,void *context,int (*gate)(void *))
{
    if(!s||!gate)return SUP_INVALID;
    if(s->active||s->drained||s->faulted||s->finish_gate)return SUP_DENIED;
    s->finish_context=context;s->finish_gate=gate;return SUP_OK;
}
int atlas_sup_set_doc_route(atlas_sup *s,const atlas_sup_doc_route *r)
{
    if(!s||!r||!r->bind||!r->exchange||!r->idle||!r->release_reply||!r->revoke||!r->consume||
       s->active||s->faulted||s->doc_configured)return SUP_INVALID;
    s->doc=*r;s->doc_configured=true;return SUP_OK;
}
int atlas_sup_doc_delivery_idle(atlas_sup *s)
{
    atlas_sup_status r;
    if(!s||!s->active||s->faulted||s->drained||s->finish_prepared||!s->doc_configured||
       s->doc.release_reply(s->doc.context)!=1)return 0;
    if(!live(s)||!atlas_durable_capture_idle(s->durable,&s->ingress)||!step(s,SUP_SNAPSHOT,0,0,&r)||!live(s)){
        (void)fence(s);return 0;
    }
    if(phase(s,&r,SUP_IDLE,s->last_id,0,0,0))return 1;
    if(r.cpu_words<=62&&phase(s,&r,SUP_READY,s->last_id,r.cpu_words,62,0))return 0;
    (void)fence(s);return 0;
}


/* Private host save after native delivery. Canonical AFW frames go only
 * into the existing durable service, never to the hardware mailbox.
 * The queue remains independent: an unexpected guest request or lost
 * observation before/after any exchange fences rather than racing it. */
static uint16_t doc_u16(const uint8_t *p){return (uint16_t)(p[0]|((uint16_t)p[1]<<8));}
static uint32_t doc_u32(const uint8_t *p){return (uint32_t)doc_u16(p)|((uint32_t)doc_u16(p+2)<<16);}
static uint64_t doc_u64(const uint8_t *p){return (uint64_t)doc_u32(p)|((uint64_t)doc_u32(p+4)<<32);}
static void doc_w16(uint8_t *p,uint16_t v){p[0]=(uint8_t)v;p[1]=(uint8_t)(v>>8);}
static void doc_w32(uint8_t *p,uint32_t v){doc_w16(p,(uint16_t)v);doc_w16(p+2,(uint16_t)(v>>16));}
static void doc_w64(uint8_t *p,uint64_t v){doc_w32(p,(uint32_t)v);doc_w32(p+4,(uint32_t)(v>>32));}
static uint32_t doc_crc(const uint8_t *p,size_t n)
{
    uint32_t c=UINT32_MAX;
    for(size_t i=0;i<n;i++){c^=p[i];for(unsigned j=0;j<8;j++)c=(c>>1)^((0u-(c&1u))&UINT32_C(0xedb88320));}
    return ~c;
}
static bool doc_receipt_same(const atlas_fwr_receipt *a,const atlas_fwr_receipt *b)
{
    return a->generation==b->generation&&a->sectors==b->sectors&&
        !memcmp(a->image_name,b->image_name,sizeof a->image_name)&&!CRYPTO_memcmp(a->digest,b->digest,32);
}
static bool doc_zero(const uint8_t *p,size_t n)
{
    for(size_t i=0;i<n;i++)if(p[i])return false;
    return true;
}
static bool doc_idle(atlas_sup *s)
{
    atlas_sup_status q;
    return s->active&&!s->faulted&&!s->drained&&!s->finish_prepared&&s->epoch&&s->last_id&&
        s->doc.idle(s->doc.context)==1&&live(s)&&step(s,SUP_SNAPSHOT,0,0,&q)&&
        phase(s,&q,SUP_IDLE,s->last_id,0,0,0)&&live(s);
}
enum { DOC_BEGIN=1,DOC_CHUNK=2,DOC_COMMIT=4,DOC_RELEASE=6 };
static bool doc_exchange(atlas_sup *s,uint64_t now,uint8_t op,uint16_t flags,
    uint32_t tx,uint32_t offset,const char name[17],const uint8_t *data,uint16_t n,
    uint8_t out[ATLAS_FWR_REPLY_BYTES],bool *attempted)
{
    uint8_t in[ATLAS_FWR_REQUEST_BYTES]={0};
    *attempted=false;
    if(!doc_idle(s))return false;
    memcpy(in,"AFW1",4);in[4]=1;in[5]=op;doc_w16(in+6,flags);
    doc_w64(in+8,s->ingress.boot);doc_w32(in+16,s->epoch);doc_w16(in+20,s->ingress.owner);
    doc_w16(in+22,n);doc_w32(in+24,tx);doc_w32(in+28,offset);
    if(name)memcpy(in+32,name,16);
    if(n)memcpy(in+48,data,n);
    doc_w32(in+560,doc_crc(in,560));*attempted=true;
    bool ok=atlas_durable_exchange(s->durable,&s->ingress,now,in,sizeof in,out,ATLAS_FWR_REPLY_BYTES)==0&&
        doc_idle(s)&&!memcmp(out,"AFR1",4)&&out[4]==1&&out[5]==op&&
        doc_u64(out+8)==s->ingress.boot&&doc_u32(out+16)==s->epoch&&doc_u16(out+20)==s->ingress.owner&&
        doc_u16(out+6)<=FWR_WRITE_TIMEOUT&&doc_u32(out+120)==doc_crc(out,120);
    OPENSSL_cleanse(in,sizeof in);return ok;
}
static bool doc_staging(const uint8_t *r,uint32_t tx,uint32_t got,uint32_t len,const char name[17])
{
    return doc_u16(r+6)==FWR_OK&&r[22]==FWR_NONE&&r[23]==1&&doc_u32(r+24)==tx&&
        doc_u32(r+28)==got&&doc_u32(r+32)==len&&doc_zero(r+36,44)&&
        doc_u32(r+80)==UINT32_MAX&&doc_zero(r+84,4)&&!memcmp(r+88,name,16)&&doc_zero(r+104,16);
}
static bool doc_empty_reply(const uint8_t *r,uint32_t tx)
{
    return r[22]==FWR_NONE&&r[23]==0&&doc_u32(r+24)==tx&&doc_zero(r+28,52)&&
        doc_u32(r+80)==UINT32_MAX&&doc_zero(r+84,36);
}
static uint16_t doc_commit(atlas_sup *s,const char *name,int replace,
    const uint8_t *bytes,uint32_t len,const uint8_t digest[32],uint64_t now,atlas_fwr_result *out)
{
    if(!out)return FWR_INPUT;
    memset(out,0,sizeof *out);out->lba=UINT32_MAX;out->code=FWR_INPUT;
    if(!s||!s->doc_configured||!name||!bytes||!digest||
       len>1024||(replace!=0&&replace!=1))return out->code;
    char target[17]={0};unsigned l=0;
    while(l<17&&name[l])l++;
    if(!l||l>16){out->code=FWR_BAD_NAME;return out->code;}
    memcpy(target,name,l);
    if(now<s->last_ms||now-s->last_progress>s->idle_ms||!doc_idle(s)||
       !atlas_durable_capture_idle(s->durable,&s->ingress)){
        (void)fence(s);out->code=FWR_STALE_GRANT;return out->code;
    }
    s->last_ms=now;
    uint8_t r[ATLAS_FWR_REPLY_BYTES]={0};
    bool attempted=false,commit_attempted=false;
    atlas_fwr_result terminal={0};terminal.lba=UINT32_MAX;
    if(!doc_exchange(s,now,DOC_BEGIN,(uint16_t)replace,0,len,target,digest,32,r,&attempted))goto fault;
    uint16_t code=doc_u16(r+6);uint32_t tx=doc_u32(r+24);
    if(code!=FWR_OK){
        if(!doc_empty_reply(r,0)||(code!=FWR_EXISTS&&code!=FWR_BAD_NAME&&code!=FWR_ALLOC&&code!=FWR_ID_EXHAUSTED))goto fault;
        out->code=code;s->last_progress=now;goto done;
    }
    if(!tx||!doc_staging(r,tx,0,len,target))goto fault;
    for(uint32_t pos=0;pos<len;){
        uint16_t n=(uint16_t)(len-pos);if(n>512)n=512;
        if(!doc_exchange(s,now,DOC_CHUNK,0,tx,pos,NULL,bytes+pos,n,r,&attempted)||
           !doc_staging(r,tx,pos+n,len,target))goto fault;
        pos+=n;
    }
    if(!doc_exchange(s,now,DOC_COMMIT,0,tx,0,NULL,NULL,0,r,&commit_attempted))goto fault;
    if(r[23]!=2||doc_u32(r+24)!=tx||doc_u32(r+28)!=len||doc_u32(r+32)!=len||memcmp(r+88,target,16))goto fault;
    terminal.code=doc_u16(r+6);terminal.outcome=r[22];terminal.lba=doc_u32(r+80);
    terminal.phase=r[84];terminal.attempts=r[85];terminal.os_errno=doc_u16(r+86);memcpy(terminal.affected,r+104,16);
    if(terminal.outcome==FWR_UNKNOWN&&terminal.code!=FWR_OK){
        if(!doc_zero(r+36,44))goto fault;
        *out=terminal;(void)fence(s);goto done;
    }
    atlas_journal_snapshot j;
    if(atlas_journal_state(s->journal,&j)!=AJ_OK||j.phase!=AJ_RESOLVED||
       j.origin_boot!=s->ingress.boot||j.lease!=s->ingress.lease||j.owner!=s->ingress.owner||
       j.length!=len||j.replace!=replace||memcmp(j.name,target,17)||CRYPTO_memcmp(j.digest,digest,32)||
       !doc_receipt_same(&j.prior,&s->witness))goto fault;
    if(terminal.outcome==FWR_COMMITTED&&terminal.code==FWR_OK){
        if((j.outcome!=AJ_PRIOR&&j.outcome!=AJ_PROPOSED)||doc_u64(r+36)!=j.observed.generation||
           doc_u32(r+44)!=j.observed.sectors||CRYPTO_memcmp(r+48,j.observed.digest,32)||
           terminal.lba!=UINT32_MAX||!doc_zero(r+84,4)||!doc_zero(r+104,16))goto fault;
        terminal.receipt=j.observed;
    }else if(terminal.outcome==FWR_UNCHANGED&&terminal.code!=FWR_OK){
        if(j.outcome!=AJ_PRIOR||!doc_receipt_same(&j.observed,&s->witness)||!doc_zero(r+36,44))goto fault;
    }else goto fault;
    /* RELEASE retires only the volatile terminal. The journal must
     * remain resolved until independent supervisor drain and finish. */
    if(!doc_exchange(s,now,DOC_RELEASE,0,tx,0,NULL,NULL,0,r,&attempted)||
       doc_u16(r+6)!=FWR_OK||!doc_empty_reply(r,tx))goto fault;
    *out=terminal;s->last_progress=now;goto done;
fault:
    (void)fence(s);
    out->code=FWR_UNCERTAIN;out->outcome=commit_attempted?FWR_UNKNOWN:FWR_NONE;
done:
    OPENSSL_cleanse(r,sizeof r);OPENSSL_cleanse(&terminal,sizeof terminal);
    return out->code;
}


uint16_t atlas_sup_doc_save(atlas_sup *s,void *context,const char *name,int replace,uint64_t now,atlas_fwr_result *out)
{
    if(!out)return FWR_INPUT;
    memset(out,0,sizeof *out);out->lba=UINT32_MAX;out->code=FWR_INPUT;
    if(!s||!s->doc_configured||s->doc.context!=context||!name||(replace!=0&&replace!=1))return out->code;
    if(!atlas_sup_doc_delivery_idle(s)){
        out->code=s->faulted?FWR_STALE_GRANT:FWR_INCOMPLETE;return out->code;
    }
    uint8_t bytes[1024]={0},digest[32]={0};uint32_t length=0;
    uint16_t code=s->doc.consume(context,bytes,&length,digest);
    if(code==FWR_OK)code=doc_commit(s,name,replace,bytes,length,digest,now,out);
    else{
        out->code=code;
        if(code!=FWR_INCOMPLETE)(void)fence(s);
    }
    OPENSSL_cleanse(bytes,sizeof bytes);OPENSSL_cleanse(digest,sizeof digest);return code;
}
