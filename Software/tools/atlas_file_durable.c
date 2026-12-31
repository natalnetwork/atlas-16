/* DOS2i: exact existing C RPC wrapped by durable boot and intent gate.
 * Host-only trusted adapter, no direct media/guest path or MMIO. */
#include "atlas_file_durable.h"
#include <openssl/crypto.h>
#include <openssl/evp.h>
#include <pthread.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

struct atlas_durable {
    atlas_journal *journal;
    atlas_durable_backend backend;
    atlas_fwr *rpc;
    pthread_mutex_t lock;
    atlas_fwr_ingress ingress;
    uint64_t lease_high;
    bool active,revoked,restart;
};
static bool zero(const void *p,size_t n)
{
    const uint8_t *b=p;for(size_t i=0;i<n;i++)if(b[i])return false;return true;
}
static bool same(const atlas_fwr_receipt *a,const atlas_fwr_receipt *b)
{
    return a->generation==b->generation&&a->sectors==b->sectors&&
        !memcmp(a->image_name,b->image_name,58)&&!memcmp(a->digest,b->digest,32);
}
static bool empty(const atlas_fwr_receipt *a)
{
    return !a->generation&&!a->sectors&&zero(a->image_name,58)&&zero(a->digest,32);
}
static bool same_ingress(const atlas_durable *s,const atlas_fwr_ingress *g)
{
    return s->active&&g&&g->boot==s->ingress.boot&&g->lease==s->ingress.lease&&g->owner==s->ingress.owner;
}
static int observe(atlas_durable *s,atlas_fwr_receipt *receipt)
{
    atlas_fwr_result r={0};r.lba=UINT32_MAX;
    if(s->backend.inspect(s->backend.context,&r)||r.code!=FWR_OK||r.outcome!=FWR_NONE||
       r.phase||r.attempts||r.reserved||r.os_errno||r.lba!=UINT32_MAX||!zero(r.affected,17)||empty(&r.receipt))
        return AJ_IO;
    *receipt=r.receipt;return AJ_OK;
}
static uint16_t admit(void *ctx,const atlas_fwr_receipt *r,atlas_fwr_catalog *c)
{
    atlas_durable *s=ctx;atlas_journal_snapshot j;
    if(atlas_journal_state(s->journal,&j)!=AJ_OK||j.phase!=AJ_CLEAR)return FWR_UNCERTAIN;
    return s->backend.admit(s->backend.context,r,c);
}
typedef struct { atlas_journal *journal;uint64_t serial; } proposal_context;
static int propose(void *ctx,const atlas_fwr_receipt *receipt)
{
    proposal_context *p=ctx;return atlas_journal_note(p->journal,p->serial,receipt);
}
static int save(void *ctx,const atlas_fwr_receipt *prior,const char *name,int replace,
    const uint8_t *data,uint32_t len,atlas_fwr_result *out)
{
    atlas_durable *s=ctx;uint8_t digest[32];unsigned n=0;uint64_t serial=0;
    if(!s->active||s->revoked||s->restart||EVP_Digest(data,len,digest,&n,EVP_sha256(),NULL)!=1||n!=32)return -1;
    if(atlas_journal_begin(s->journal,&s->ingress,prior,name,replace,len,digest,&serial)!=AJ_OK)return -1;
    proposal_context p={s->journal,serial};
    atlas_fwr_result r={0};r.lba=UINT32_MAX;
    if(s->backend.save(s->backend.context,prior,name,replace,data,len,propose,&p,&r))return -1;
    atlas_journal_snapshot j;
    if(atlas_journal_state(s->journal,&j)!=AJ_OK||j.phase!=AJ_PENDING||j.serial!=serial)return -1;
    if(r.outcome==FWR_UNKNOWN){
        /* An independently noted exact proposal is the only changed
         * receipt that may appear in an uncertain response. */
        if(!empty(&r.receipt)&&(empty(&j.proposed)||!same(&j.proposed,&r.receipt)))return -1;
        *out=r;return 0;
    }
    atlas_fwr_receipt expected;
    if(r.outcome==FWR_COMMITTED&&r.code==FWR_OK){
        if(same(prior,&r.receipt)){
            if(!empty(&j.proposed)&&!same(prior,&j.proposed))return -1;
        }else if(empty(&j.proposed)||!same(&j.proposed,&r.receipt))return -1;
        expected=r.receipt;
    }else if(r.outcome==FWR_UNCHANGED&&r.code!=FWR_OK)expected=*prior;
    else return -1;
    /* Independently observe current bytes before allowing the C core to
     * see a success/unchanged result. The core will also inspect success.
     * If persistence of the resolution fails, never report success. */
    atlas_fwr_receipt actual;uint8_t classification=0;
    if(observe(s,&actual)!=AJ_OK){
        // A vanished or read-only mount prevents independent verification.
        // Keep the useful original access diagnosis, but NEVER report
        // UNCHANGED or release the durable pending journal in this case.
        if(r.outcome==FWR_UNCHANGED&&(r.code==FWR_ACCESS||r.code==FWR_WRITE_PROTECTED)){
            r.outcome=FWR_UNKNOWN;memset(&r.receipt,0,sizeof r.receipt);*out=r;return 0;
        }
        return -1;
    }
    if(!same(&expected,&actual)||
       atlas_journal_reconcile(s->journal,serial,&actual,&classification)!=AJ_OK)return -1;
    *out=r;return 0;
}
static int inspect(void *ctx,atlas_fwr_result *out)
{
    atlas_durable *s=ctx;return s->backend.inspect(s->backend.context,out);
}
atlas_durable *atlas_durable_create(atlas_journal *j,const atlas_durable_backend *b,uint32_t idle)
{
    atlas_journal_snapshot state;
    if(!j||!b||!b->admit||!b->save||!b->inspect||atlas_journal_state(j,&state)!=AJ_OK)return NULL;
    atlas_durable *s=calloc(1,sizeof *s);if(!s)return NULL;
    if(pthread_mutex_init(&s->lock,NULL)){free(s);return NULL;}
    if(atlas_journal_claim_service(j)!=AJ_OK){pthread_mutex_destroy(&s->lock);free(s);return NULL;}
    s->journal=j;s->backend=*b;
    atlas_fwr_backend wrapped={.context=s,.admit=admit,.save=save,.inspect=inspect};
    s->rpc=atlas_fwr_create(&wrapped,state.boot,idle);
    if(!s->rpc){pthread_mutex_destroy(&s->lock);free(s);return NULL;}
    return s;
}
void atlas_durable_destroy(atlas_durable *s)
{
    if(!s)return;
    /* The journal is external and survives even an unacknowledged
     * terminal. Caller must quiesce active controller threads. */
    atlas_fwr_destroy(s->rpc);pthread_mutex_destroy(&s->lock);OPENSSL_cleanse(s,sizeof *s);free(s);
}
uint16_t atlas_durable_bind(atlas_durable *s,const atlas_fwr_ingress *g,const atlas_fwr_receipt *r,uint64_t now,uint32_t *epoch)
{
    if(!epoch)return FWR_BAD_OWNER;
    *epoch=0;
    if(!s||!g||!r)return FWR_BAD_OWNER;
    pthread_mutex_lock(&s->lock);uint16_t c;atlas_journal_snapshot j;
    if(s->active)c=FWR_BUSY;
    else if(s->restart||atlas_journal_state(s->journal,&j)!=AJ_OK||j.phase!=AJ_CLEAR)c=FWR_UNCERTAIN;
    else if(g->boot!=j.boot||!g->owner||!g->lease||g->lease<=s->lease_high)c=FWR_STALE_GRANT;
    else{
        /* One use per independently qualified monotonic lease, including
         * a failed bind. A new boot is allocated by the journal. */
        s->lease_high=g->lease;
        c=atlas_fwr_bind(s->rpc,g,r,now,epoch);
        if(c==FWR_OK){s->ingress=*g;s->active=true;s->revoked=false;}
    }
    pthread_mutex_unlock(&s->lock);return c;
}
int atlas_durable_exchange(atlas_durable *s,const atlas_fwr_ingress *g,uint64_t now,const void *in,size_t n,void *out,size_t cap)
{
    if(!s)return -1;
    pthread_mutex_lock(&s->lock);
    atlas_fwr_ingress absent={0};const atlas_fwr_ingress *v=(!s->active||s->revoked||s->restart)?&absent:g;
    int c=atlas_fwr_exchange(s->rpc,v,now,in,n,out,cap);pthread_mutex_unlock(&s->lock);return c;
}
static int revoke_locked(atlas_durable *s)
{
    if(s->revoked)return AJ_OK;
    s->revoked=true;
    uint16_t c=atlas_fwr_revoke(s->rpc,&s->ingress);
    /* A legitimate guest RELEASE may already have cleared the core.
     * This adapter still holds the exact transport ingress until drain. */
    if(c!=FWR_OK&&c!=FWR_STALE_GRANT){s->restart=true;return AJ_FENCE;}
    return AJ_OK;
}
int atlas_durable_revoke(atlas_durable *s,const atlas_fwr_ingress *g)
{
    if(!s)return AJ_INVALID;
    pthread_mutex_lock(&s->lock);
    int c=same_ingress(s,g)?revoke_locked(s):AJ_STALE;
    pthread_mutex_unlock(&s->lock);return c;
}
static int recover_locked(atlas_durable *s,uint8_t *kind,atlas_fwr_receipt *r)
{
    atlas_journal_snapshot j;
    int c=atlas_journal_state(s->journal,&j);if(c!=AJ_OK)return c;
    if(j.phase==AJ_CLEAR)return AJ_FENCE;
    c=observe(s,r);if(c!=AJ_OK)return c;
    return atlas_journal_reconcile(s->journal,j.serial,r,kind);
}
int atlas_durable_recover(atlas_durable *s,uint8_t *kind,atlas_fwr_receipt *r)
{
    if(!kind||!r)return AJ_INVALID;
    *kind=AJ_NONE;memset(r,0,sizeof *r);
    if(!s)return AJ_INVALID;
    pthread_mutex_lock(&s->lock);
    int c=recover_locked(s,kind,r);
    pthread_mutex_unlock(&s->lock);return c;
}
int atlas_durable_finish(atlas_durable *s,const atlas_fwr_ingress *g,int drained)
{
    if(!s)return AJ_INVALID;
    pthread_mutex_lock(&s->lock);int c=AJ_OK;atlas_journal_snapshot j;
    if((s->active&&!same_ingress(s,g))||(!s->active&&g)){c=AJ_STALE;goto done;}
    if(drained!=1){c=AJ_FENCE;goto done;}
    if(s->active){c=revoke_locked(s);if(c!=AJ_OK)goto done;}
    c=atlas_journal_state(s->journal,&j);if(c!=AJ_OK){s->restart=true;goto done;}
    /* PENDING is not implicitly recovered by finalization. Caller must
     * explicitly request a read-only reconciliation before draining. */
    if(j.phase==AJ_PENDING){c=AJ_FENCE;goto done;}
    if(!s->active&&j.phase==AJ_CLEAR){c=AJ_STALE;goto done;}
    if(s->active){
        /* If the volatile core cannot retire its uncertain evidence
         * (e.g. failed callback never provided a proposed receipt),
         * require a fresh durable boot rather than resetting its epoch
         * counter within this boot. The external journal may still
         * prove prior visible and safely finish the drained session. */
        uint8_t reply[ATLAS_FWR_REPLY_BYTES];
        if(atlas_fwr_reconcile(s->rpc,reply,sizeof reply))s->restart=true;
        else{
            unsigned status=(unsigned)reply[6]|((unsigned)reply[7]<<8);
            if(status!=FWR_NO_UNCERTAIN&&status!=FWR_RECONCILED)s->restart=true;
        }
    }
    if(j.phase==AJ_RESOLVED){
        atlas_fwr_receipt r;
        c=observe(s,&r);if(c!=AJ_OK)goto done;
        c=atlas_journal_release(s->journal,j.serial,&r,drained);
        if(c!=AJ_OK)goto done;
    }
    s->active=false;s->revoked=false;memset(&s->ingress,0,sizeof s->ingress);
done:
    pthread_mutex_unlock(&s->lock);return c;
}
int atlas_durable_restart_required(atlas_durable *s)
{
    if(!s)return 1;
    pthread_mutex_lock(&s->lock);atlas_journal_snapshot j;
    int r=s->restart||atlas_journal_state(s->journal,&j)!=AJ_OK;pthread_mutex_unlock(&s->lock);return r;
}

int atlas_durable_capture_idle(atlas_durable *s,const atlas_fwr_ingress *g)
{
    if(!s)return 0;
    pthread_mutex_lock(&s->lock);atlas_journal_snapshot j;
    int ok=same_ingress(s,g)&&!s->revoked&&!s->restart&&
        atlas_journal_state(s->journal,&j)==AJ_OK&&j.phase==AJ_CLEAR&&atlas_fwr_capture_idle(s->rpc,g);
    pthread_mutex_unlock(&s->lock);return ok;
}
