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
    atlas_fwr_ingress ingress;
    atlas_fwr_receipt witness;
    uint64_t boot,last_ms,last_progress;
    uint32_t idle_ms,last_id;
    bool active,drained,faulted,recovered;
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
    s->faulted=true;s->recovered=false;s->drained=false;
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
    s->ingress=*g;s->witness=*w;s->active=true;s->drained=false;s->last_id=0;
    s->last_ms=s->last_progress=now;s->recovered=false;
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
    if(!s->active)return SUP_DENIED;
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
    int c=atlas_durable_recover(s->durable,kind,r);
    if(c!=AJ_OK)return SUP_NEEDS_RECOVERY;
    s->recovered=true;return SUP_OK;
}
int atlas_sup_finish(atlas_sup *s)
{
    if(!s)return SUP_INVALID;
    if(s->active&&!s->faulted&&!s->drained){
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
    atlas_journal_snapshot j;
    if(atlas_journal_state(s->journal,&j)!=AJ_OK)return SUP_NEEDS_RECOVERY;
    if(j.phase==AJ_PENDING||((!s->active||s->faulted)&&j.phase!=AJ_CLEAR&&!s->recovered))return SUP_NEEDS_RECOVERY;
    if(s->active||j.phase!=AJ_CLEAR){
        int c=atlas_durable_finish(s->durable,s->active?&s->ingress:NULL,1);
        if(c!=AJ_OK)return SUP_NEEDS_RECOVERY;
    }
    s->active=false;s->faulted=false;s->recovered=false;s->last_id=0;
    OPENSSL_cleanse(&s->ingress,sizeof s->ingress);
    OPENSSL_cleanse(&s->witness,sizeof s->witness);
    return atlas_durable_restart_required(s->durable)?SUP_RESTART:SUP_OK;
}

int atlas_sup_set_doc_route(atlas_sup *s,const atlas_sup_doc_route *r)
{
    if(!s||!r||!r->bind||!r->exchange||!r->idle||!r->release_reply||!r->revoke||
       s->active||s->faulted||s->doc_configured)return SUP_INVALID;
    s->doc=*r;s->doc_configured=true;return SUP_OK;
}
int atlas_sup_doc_delivery_idle(atlas_sup *s)
{
    atlas_sup_status r;
    if(!s||!s->active||s->faulted||s->drained||!s->doc_configured||
       s->doc.release_reply(s->doc.context)!=1)return 0;
    if(!live(s)||!atlas_durable_capture_idle(s->durable,&s->ingress)||!step(s,SUP_SNAPSHOT,0,0,&r)||!live(s)){
        (void)fence(s);return 0;
    }
    if(phase(s,&r,SUP_IDLE,s->last_id,0,0,0))return 1;
    if(r.cpu_words<=62&&phase(s,&r,SUP_READY,s->last_id,r.cpu_words,62,0))return 0;
    (void)fence(s);return 0;
}
