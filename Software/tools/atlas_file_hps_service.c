#define _GNU_SOURCE
#include "atlas_file_hps_service.h"
#include "atlas_file_mount_witness.h"
#include "atlas_file_store.h"
#include <errno.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

enum service_phase { SERVICE_NEW,SERVICE_IDLE,SERVICE_ACTIVE,SERVICE_DIRTY,SERVICE_PENDING,SERVICE_RECOVERED,SERVICE_RESTART };
typedef struct {
    struct atlas_file_hps_service *service;
    atlas_file_hps_io raw;
    unsigned action;bool grant_window;
} window;
struct atlas_file_hps_release_lease {
    atlas_file_hps_service *service;
    bool lost;
};
struct atlas_file_hps_owner_plan {
    atlas_file_hps_service *service;
    atlas_fwr_ingress ingress;
    atlas_fwr_receipt witness;
    uint64_t journal_serial;
};
struct atlas_file_hps_service {
    atlas_mount_witness *journal_witness,*volume_witness;
    atlas_journal *journal;
    atlas_store *store;
    atlas_durable_backend backend;
    atlas_file_hps_link *link;
    atlas_file_hps_grant *grant;
    atlas_sup *supervisor;
    atlas_native_doc_route *doc;
    atlas_doc_wire_provider doc_provider;
    atlas_doc_witness_client *adw_client;
    atlas_doc_witness_io adw_io;
    atlas_doc_witness_lifetime_io adw_life;
    atlas_sup_transport adw_transport,link_transport;
    unsigned poll_limit;
    uint64_t adw_generation,board_generation;
    bool board_required,board_create;
    void *board_withdraw_context;int (*board_withdraw)(void *);
    bool adw_owned,adw_reset_lost,adw_seen_nonfresh;
    uint32_t doc_epoch;
    bool doc_running;
    window afsb,afge;
    enum service_phase phase;
    bool session_valid,release_fenced,managed;
    uint64_t issued_lease;
    atlas_file_hps_owner_plan *owner_plan;
    atlas_file_hps_release_lease *release_lease;
    atlas_fwr_ingress ingress;atlas_fwr_receipt witness;
};
static bool board_live(atlas_file_hps_service *s)
{
    uint64_t generation=0;
    return !s->board_required||(s->board_generation&&
        atlas_journal_board_reset_state(s->journal,&generation)==AJ_OK&&generation==s->board_generation);
}
static bool roots_live(atlas_file_hps_service *s)
{
    return atlas_mount_witness_check(s->journal_witness)==AMW_OK&&
           atlas_mount_witness_check(s->volume_witness)==AMW_OK&&board_live(s);
}
static bool authority_live(atlas_file_hps_service *s)
{
    return s->session_valid&&roots_live(s)&&
        s->afsb.raw.live(s->afsb.raw.context,&s->ingress,&s->witness)==1&&
        s->afge.raw.live(s->afge.raw.context,&s->ingress,&s->witness)==1&&
        (!s->doc_running||atlas_file_hps_grant_active(s->grant));
}
/* Do not gate STOP, status reads or drain SNAP/ACK on continued media
 * availability. Check live roots and independent identity immediately
 * before transport enable, each non-SNAPSHOT GO, grant ACK, and each
 * 16 payload words. A physical acceptance edge can still race loss;
 * post-command checks and independent hardware revocation remain
 * required. An uncertain command is never replayed. */
enum { STAGE_ACTION=8,GO=16,ACK=17,STOP=18,DATA=32 };
static int rd(void *ctx,unsigned a,uint32_t *v)
{
    window *w=ctx;
    if(!w->grant_window&&a>=DATA&&(a-DATA)%16==0&&!authority_live(w->service))return -1;
    return w->raw.read32(w->raw.context,a,v);
}
static int wr(void *ctx,unsigned a,uint32_t v)
{
    window *w=ctx;
    bool guarded=(a==STOP&&v==0)||(a==GO&&(w->grant_window||w->action!=SUP_SNAPSHOT))||
        (w->grant_window&&a==ACK)||(!w->grant_window&&a>=DATA&&(a-DATA)%16==0);
    if(guarded&&!authority_live(w->service))return -1;
    int rc=w->raw.write32(w->raw.context,a,v);
    if(!rc&&!w->grant_window&&a==STAGE_ACTION)w->action=v&7;
    return rc;
}
static bool same_receipt(const atlas_fwr_receipt *a,const atlas_fwr_receipt *b)
{
    return a->generation==b->generation&&a->sectors==b->sectors&&
        !memcmp(a->image_name,b->image_name,sizeof a->image_name)&&
        !memcmp(a->digest,b->digest,sizeof a->digest);
}
static int live(void *ctx,const atlas_fwr_ingress *g,const atlas_fwr_receipt *r)
{
    window *w=ctx;atlas_file_hps_service *s=w->service;
    return g&&r&&s->session_valid&&g->boot==s->ingress.boot&&g->lease==s->ingress.lease&&
        g->owner==s->ingress.owner&&same_receipt(r,&s->witness)&&authority_live(s);
}
static int store_guard(void *ctx,int fd)
{
    atlas_file_hps_service *s=ctx;
    if(atlas_mount_witness_check(s->journal_witness)!=AMW_OK||!board_live(s))return ESTALE;
    return atlas_mount_witness_guard(s->volume_witness,fd);
}
static bool valid_io(const atlas_file_hps_io *io)
{return io->read32&&io->write32&&io->live;}
static bool ancestor(const char *a,const char *b)
{
    size_t n=strlen(a);return !strncmp(a,b,n)&&(b[n]==0||b[n]=='/');
}
static bool separate(const char *a,const char *b,int j,int v)
{
    struct stat x,y;
    return !ancestor(a,b)&&!ancestor(b,a)&&!fstat(j,&x)&&!fstat(v,&y)&&
        (x.st_dev!=y.st_dev||x.st_ino!=y.st_ino);
}
static void release(atlas_file_hps_service *s)
{
    if(!s)return;
    /* Process teardown cannot make an outstanding release lease usable.
     * The owner of that opaque lease can still dispose of it safely. */
    if(s->release_lease){s->release_lease->service=NULL;s->release_lease->lost=true;}
    if(s->owner_plan)s->owner_plan->service=NULL;
    /* Grant references the supervisor; destroy before the supervisor.
     * Each module's destroy is best effort, not a drain proof. */
    atlas_file_hps_grant_destroy(s->grant);
    atlas_sup_destroy(s->supervisor);
    atlas_native_doc_route_destroy(s->doc);
    atlas_doc_witness_client_destroy(s->adw_client);
    atlas_file_hps_link_destroy(s->link);
    atlas_store_close(s->store);
    atlas_journal_close(s->journal);
    atlas_mount_witness_close(s->volume_witness);
    atlas_mount_witness_close(s->journal_witness);
    memset(s,0,sizeof *s);free(s);
}
int atlas_file_hps_service_open(const atlas_file_hps_service_config *c,atlas_file_hps_service **out)
{
    if(!out)return SUP_INVALID;
    *out=NULL;
    if(!c||!c->journal_path||!c->volume_path||(c->create_journal!=0&&c->create_journal!=1)||
       c->retries<1||c->retries>8||!c->poll_limit||c->poll_limit>1000000||
       c->idle_ms<1000||c->idle_ms>300000||!valid_io(&c->afsb)||!valid_io(&c->afge))return SUP_INVALID;
    atlas_file_hps_service *s=calloc(1,sizeof *s);if(!s)return SUP_FAULT;
    int j=-1,v=-1,rc=SUP_FAULT;
    if(atlas_mount_witness_open(c->journal_path,&s->journal_witness)!=AMW_OK||
       atlas_mount_witness_open(c->volume_path,&s->volume_witness)!=AMW_OK)goto fail;
    j=atlas_mount_witness_dup_fd(s->journal_witness);v=atlas_mount_witness_dup_fd(s->volume_witness);
    if(j<0||v<0)goto fail;
    if(!separate(c->journal_path,c->volume_path,j,v)){rc=SUP_INVALID;goto fail;}
    if(atlas_store_open_guarded(v,c->retries,NULL,0,NULL,0,NULL,NULL,store_guard,s,&s->store)!=FWR_OK||
       atlas_store_backend(s->store,&s->backend))goto fail;
    /* The journal is allocated/opened only after both roots qualified. */
    if(atlas_journal_open_guarded(j,c->create_journal,NULL,NULL,atlas_mount_witness_guard,s->journal_witness,&s->journal)!=AJ_OK)goto fail;
    s->afsb=(window){.service=s,.raw=c->afsb};s->afge=(window){.service=s,.raw=c->afge,.grant_window=true};
    atlas_file_hps_io bi={&s->afsb,rd,wr,live},gi={&s->afge,rd,wr,live};
    atlas_sup_transport t;atlas_sup_bulk b;
    s->link=atlas_file_hps_link_create(&bi,c->poll_limit);
    s->grant=atlas_file_hps_grant_create(&gi,c->poll_limit);
    if(!s->grant||!s->link||atlas_file_hps_link_bulk_transport(s->link,&t,&b))goto fail;
    s->link_transport=t;s->poll_limit=c->poll_limit;
    s->supervisor=atlas_sup_create_bulk(s->journal,&s->backend,&t,&b,c->idle_ms);
    if(!s->supervisor||!roots_live(s))goto fail;
    close(j);close(v);s->phase=SERVICE_NEW;*out=s;return SUP_OK;
fail:
    if(j>=0)close(j);
    if(v>=0)close(v);
    release(s);return rc;
}
int atlas_file_hps_service_state(atlas_file_hps_service *s,atlas_journal_snapshot *out)
{
    if(!out)return AJ_INVALID;
    memset(out,0,sizeof *out);
    return s?atlas_journal_state(s->journal,out):AJ_INVALID;
}
static int bind_service(atlas_file_hps_service *s,const atlas_fwr_ingress *g,const atlas_fwr_receipt *expected,uint64_t expected_serial,uint64_t now,
    uint32_t *epoch,uint16_t *why)
{
    if(epoch)*epoch=0;
    if(why)*why=FWR_BAD_OWNER;
    if(!s||!g||!epoch||!why)return SUP_INVALID;
    if(s->phase!=SERVICE_IDLE||s->release_lease||s->release_fenced||s->owner_plan||atlas_native_doc_job_pending(s->doc)){*why=FWR_BUSY;return SUP_DENIED;}
    if(!roots_live(s)){*why=FWR_ACCESS;return SUP_DENIED;}
    atlas_journal_snapshot j;
    if(atlas_journal_state(s->journal,&j)!=AJ_OK){*why=FWR_UNCERTAIN;return SUP_DENIED;}
    if(g->boot!=j.boot||!g->lease||!g->owner){*why=FWR_STALE_GRANT;return SUP_DENIED;}
    if(expected&&(j.phase!=AJ_CLEAR||j.serial!=expected_serial)){*why=FWR_UNCERTAIN;return SUP_DENIED;}
    atlas_fwr_result r={0};r.lba=UINT32_MAX;
    if(s->backend.inspect(s->backend.context,&r)||r.code!=FWR_OK||r.outcome!=FWR_NONE){
        *why=r.code?r.code:FWR_ACCESS;return SUP_DENIED;
    }
    if(expected&&!same_receipt(expected,&r.receipt)){*why=FWR_STALE_GENERATION;return SUP_DENIED;}
    s->ingress=*g;s->witness=r.receipt;s->session_valid=true;
    int rc=atlas_file_hps_grant_bind(s->grant,s->supervisor,g,&r.receipt,now,epoch,why);
    if(rc==SUP_OK){s->phase=SERVICE_ACTIVE;s->doc_epoch=*epoch;}
    else {s->session_valid=false;if(rc!=SUP_DENIED)s->phase=SERVICE_DIRTY;}
    return rc;
}
int atlas_file_hps_service_bind(atlas_file_hps_service *s,const atlas_fwr_ingress *g,uint64_t now,uint32_t *epoch,uint16_t *why)
{
    if(s&&s->managed){
        if(epoch)*epoch=0;
        if(why)*why=FWR_BAD_OWNER;
        return SUP_DENIED;
    }
    return bind_service(s,g,NULL,0,now,epoch,why);
}
int atlas_file_hps_service_pump(atlas_file_hps_service *s,uint64_t now)
{
    if(!s)return SUP_INVALID;
    if(s->phase!=SERVICE_ACTIVE||atlas_native_doc_job_terminal(s->doc))return SUP_DENIED;
    int rc=atlas_file_hps_grant_pump(s->grant,s->supervisor,now);
    if(rc!=SUP_OK&&rc!=SUP_WAIT){s->phase=SERVICE_DIRTY;s->session_valid=false;}
    return rc;
}
int atlas_file_hps_service_finish(atlas_file_hps_service *s)
{
    if(!s)return SUP_INVALID;
    if(s->board_required&&!s->board_generation)return SUP_DENIED;
    if(s->release_lease||s->owner_plan)return SUP_DENIED;
    /* On the authenticated production composition AFGE withdrawal
     * dominates AFSB before a later idle query could be observed.
     * Freeze the trusted supervisor and capture exact delivery first;
     * failure remains fenced and requires recovery. */
    if(s->adw_owned&&s->phase==SERVICE_ACTIVE)(void)atlas_sup_prepare_finish(s->supervisor);
    int rc=(s->adw_owned||atlas_native_doc_job_pending(s->doc))?atlas_file_hps_grant_finish_job(s->grant,s->supervisor):atlas_file_hps_grant_finish(s->grant,s->supervisor);
    s->session_valid=false;s->doc_epoch=0;
    if(rc==SUP_OK)s->phase=SERVICE_IDLE;
    else if(rc==SUP_NEEDS_RECOVERY)s->phase=SERVICE_PENDING;
    else if(rc==SUP_RESTART)s->phase=SERVICE_RESTART;
    else s->phase=SERVICE_DIRTY;
    return rc;
}
static int adw_lifetime(void *context,atlas_doc_witness_lifetime *out)
{
    atlas_file_hps_service *s=context;
    if(!s||!out||s->adw_reset_lost)return -1;
    atlas_doc_witness_lifetime o={0};
    if(s->adw_life.observe(s->adw_life.context,&o)||!o.reset_generation||
       o.host_drained>1||o.cpu_drained>1||o.withdrawn>1||o.fresh_reset>1)return -1;
    if((s->board_required&&o.reset_generation!=s->board_generation)||
       (s->adw_generation&&o.reset_generation!=s->adw_generation)||
       (s->adw_seen_nonfresh&&o.fresh_reset)){s->adw_reset_lost=true;return -1;}
    if(!o.fresh_reset)s->adw_seen_nonfresh=true;
    *out=o;return 0;
}
static bool adw_life_quiet(const atlas_doc_witness_lifetime *v,bool require_withdrawn)
{return v->host_drained&&v->cpu_drained&&(!require_withdrawn||v->withdrawn);}
static int adw_joint_drain_mode(void *context,bool require_withdrawn)
{
    atlas_file_hps_service *s=context;
    if(!s->adw_owned)return 1;
    atlas_doc_witness_lifetime a,b;
    uint32_t aa=0,ag=0,aw=0;
    for(unsigned i=0;i<2;i++){
        uint32_t ca=0,cg=0,sa=0,sg=0,feature=0;
        if(!roots_live(s)||
           s->afsb.raw.read32(s->afsb.raw.context,30,&feature)||feature!=UINT32_C(0x31534e57)||
           s->afsb.raw.read32(s->afsb.raw.context,0,&ca)||ca!=UINT32_C(0x41465342)||
           s->afge.raw.read32(s->afge.raw.context,0,&cg)||cg!=UINT32_C(0x41464745)||
           s->afsb.raw.read32(s->afsb.raw.context,1,&sa)||
           s->afge.raw.read32(s->afge.raw.context,1,&sg)||
           (sa&~UINT32_C(2))!=UINT32_C(0x71)||(sg&~UINT32_C(2))!=UINT32_C(0x71))return 0;
        if(!i){aa=sa;ag=sg;if(adw_lifetime(s,&a)||!adw_life_quiet(&a,require_withdrawn))return 0;}
        else if(aa!=sa||ag!=sg||adw_lifetime(s,&b)||!adw_life_quiet(&b,require_withdrawn))return 0;
        uint32_t cw=0,sw=0;
        /* Read-only confirmation of the actual mapped ADW1 window:
         * inactive context, no READY/BUSY/VALID/OK. A latched fault
         * does not by itself mean pending work after both drain proofs. */
        if(s->adw_io.read32(s->adw_io.context,0,&cw)||cw!=UINT32_C(0x31574441)||
           s->adw_io.read32(s->adw_io.context,1,&sw)||(sw&~UINT32_C(16)))return 0;
        if(!i){aw=sw;if(a.fresh_reset&&sw)return 0;}
        else if(aw!=sw)return 0;
    }
    if(!roots_live(s)||a.reset_generation!=b.reset_generation||a.fresh_reset!=b.fresh_reset||a.withdrawn!=b.withdrawn)return 0;
    if(!s->adw_generation){if(!a.fresh_reset)return 0;s->adw_generation=a.reset_generation;}
    return 1;
}
static int adw_joint_drain(void *context)
{return adw_joint_drain_mode(context,true);}
static int adw_finish_gate(void *context)
{
    atlas_file_hps_service *s=context;
    if(!s->board_withdraw)return adw_joint_drain(s);
    /* Supervisor invokes this gate only AFTER AFGE STOP and persistent
     * independent AFSB drain. Prove all three local ports idle again,
     * then the external AFSM owner must be withdrawn and read back.
     * Never invoke withdrawal in a read/admission gate. */
    if(!adw_joint_drain_mode(s,false)||s->board_withdraw(s->board_withdraw_context)!=0)return 0;
    return adw_joint_drain(s);
}
static int native_drain_gate_mode(atlas_file_hps_service *s,bool require_withdrawn)
{
    atlas_journal_snapshot before,after;
    if(!s||s->phase!=SERVICE_IDLE||s->session_valid||s->release_fenced||!roots_live(s)||
       atlas_journal_state(s->journal,&before)!=AJ_OK||before.phase!=AJ_CLEAR)return 0;
    uint32_t first_a=0,first_g=0;
    for(unsigned i=0;i<2;i++){
        uint32_t cap_a=0,cap_g=0,a=0,g=0;
        if(!roots_live(s)||
           s->afsb.raw.read32(s->afsb.raw.context,0,&cap_a)||cap_a!=UINT32_C(0x41465342)||
           s->afge.raw.read32(s->afge.raw.context,0,&cap_g)||cap_g!=UINT32_C(0x41464745)||
           s->afsb.raw.read32(s->afsb.raw.context,1,&a)||
           s->afge.raw.read32(s->afge.raw.context,1,&g))return 0;
        /* Both: STOP effective, propagated, quiet; no visible reply,
         * pending or outstanding. Grant: also no active/inhibited epoch.
         * Management access loss itself may set BUS_ERROR; it is not
         * evidence of an outstanding transaction after verified drain. */
        if((a&UINT32_C(0x1f4))!=UINT32_C(0x70)||(g&UINT32_C(0x7f4))!=UINT32_C(0x70))return 0;
        if(!i){first_a=a;first_g=g;}
        else if(a!=first_a||g!=first_g)return 0;
    }
    return s->phase==SERVICE_IDLE&&!s->session_valid&&roots_live(s)&&adw_joint_drain_mode(s,require_withdrawn)&&
        atlas_journal_state(s->journal,&after)==AJ_OK&&after.phase==AJ_CLEAR&&
        before.boot==after.boot&&before.serial==after.serial;
}
static int native_drain_gate(atlas_file_hps_service *s)
{return native_drain_gate_mode(s,true);}
int atlas_file_hps_service_release_gate(void *ctx)
{
    atlas_file_hps_service *s=ctx;
    return s&&!s->owner_plan&&!atlas_native_doc_job_pending(s->doc)&&native_drain_gate(s);
}
int atlas_file_hps_service_recover(atlas_file_hps_service *s,uint8_t *kind,atlas_fwr_receipt *r)
{
    if(kind)*kind=AJ_NONE;
    if(r)memset(r,0,sizeof *r);
    if(!s||!kind||!r)return SUP_INVALID;
    if(s->phase!=SERVICE_PENDING)return SUP_DENIED;
    if(atlas_file_hps_service_finish(s)!=SUP_NEEDS_RECOVERY)return SUP_DENIED;
    if(!roots_live(s))return SUP_NEEDS_RECOVERY;
    int rc=atlas_sup_recover(s->supervisor,kind,r);
    if(rc==SUP_OK)s->phase=SERVICE_RECOVERED;
    return rc;
}
int atlas_file_hps_service_close(atlas_file_hps_service **p,int retain)
{
    if(!p||!*p||(retain!=0&&retain!=1))return SUP_INVALID;
    atlas_file_hps_service *s=*p;
    if(atlas_native_doc_job_pending(s->doc))return SUP_DENIED;
    int rc=atlas_file_hps_service_finish(s);
    if(rc!=SUP_OK&&rc!=SUP_RESTART&&!(retain&&rc==SUP_NEEDS_RECOVERY))return rc;
    release(s);*p=NULL;return rc;
}
void atlas_file_hps_service_abandon(atlas_file_hps_service *s){release(s);}

int atlas_file_hps_release_begin(atlas_file_hps_service *s,atlas_file_hps_release_lease **out)
{
    if(!out)return SUP_INVALID;
    *out=NULL;
    if(!s||s->release_lease||s->release_fenced||!atlas_file_hps_service_release_gate(s))return SUP_DENIED;
    atlas_file_hps_release_lease *lease=calloc(1,sizeof *lease);if(!lease)return SUP_FAULT;
    lease->service=s;s->release_lease=lease;
    /* A second independent gate read occurs under the exclusive lease. */
    if(!atlas_file_hps_release_check(lease)){
        s->release_lease=NULL;s->release_fenced=true;free(lease);return SUP_NEEDS_RECOVERY;
    }
    *out=lease;return SUP_OK;
}
int atlas_file_hps_release_check(void *ctx)
{
    atlas_file_hps_release_lease *lease=ctx;
    if(!lease||lease->lost||!lease->service)return 0;
    atlas_file_hps_service *s=lease->service;
    if(s->release_lease!=lease||!atlas_file_hps_service_release_gate(s)){
        lease->lost=true;return 0;
    }
    return 1;
}
int atlas_file_hps_release_end(atlas_file_hps_release_lease **p,int verified)
{
    if(!p||!*p||(verified!=0&&verified!=1))return SUP_INVALID;
    atlas_file_hps_release_lease *lease=*p;atlas_file_hps_service *s=lease->service;
    bool exact=s&&s->release_lease==lease;
    /* A caller-declared verified result is necessary but never enough:
     * use another actual native two-port/journal check. No replay if
     * anything became uncertain (including a previous check). */
    bool live=verified&&exact&&atlas_file_hps_release_check(lease);
    if(exact){s->release_lease=NULL;if(!live)s->release_fenced=true;}
    free(lease);*p=NULL;
    return live?SUP_OK:SUP_NEEDS_RECOVERY;
}

int atlas_file_hps_service_open_managed(const atlas_file_hps_service_config *c,atlas_file_hps_service **s)
{
    int rc=atlas_file_hps_service_open(c,s);
    if(rc==SUP_OK)(*s)->managed=true;
    return rc;
}
/* Specified trusted provider still needs current independently admitted
 * board/mount authority and actual AFGE status. No caller-supplied
 * grant values or native scope from guest data. */
static int doc_observe(void *context,atlas_doc_wire_observed *out)
{
    atlas_file_hps_service *s=context;
    if(!s||!s->doc_provider.observe||s->phase!=SERVICE_ACTIVE||!authority_live(s)||!atlas_file_hps_grant_active(s->grant))return -1;
    atlas_doc_wire_observed sample={0};
    if(s->doc_provider.observe(s->doc_provider.context,&sample)||!authority_live(s)||
       !atlas_file_hps_grant_active(s->grant))return -1;
    *out=sample;return 0;
}
static int doc_finish(void *context)
{
    atlas_file_hps_service *s=context;
    int code=atlas_file_hps_service_finish(s);
    if(code!=SUP_OK)return code;
    /* The outer grant finish stops AFGE as well as AFSB. Re-read both
     * actual quiet ports and exact clear journal before releasing the
     * job result. Do not equate AFSB-only finish with a joint drain. */
    if(!native_drain_gate(s)){s->phase=SERVICE_DIRTY;return SUP_FAULT;}
    return SUP_OK;
}
int atlas_file_hps_service_open_managed_doc(const atlas_file_hps_service_config *c,const uint8_t writer[32],
    const atlas_doc_wire_provider *provider,atlas_file_hps_service **out)
{
    if(!out)return SUP_INVALID;
    *out=NULL;
    static const uint8_t zero[32]={0};
    if(!writer||!memcmp(writer,zero,sizeof zero)||!provider||!provider->observe)return SUP_INVALID;
    atlas_file_hps_service *s=NULL;
    int code=atlas_file_hps_service_open_managed(c,&s);if(code!=SUP_OK)return code;
    s->doc_provider=*provider;
    atlas_doc_wire_provider pinned={s,doc_observe};
    s->doc=atlas_native_doc_route_create(writer,&pinned);
    if(!s->doc||atlas_native_doc_route_enable_jobs_with_finish(s->doc,s,doc_finish)!=SUP_OK||
       atlas_native_doc_route_attach(s->doc,s->supervisor)!=SUP_OK){release(s);return SUP_FAULT;}
    *out=s;return SUP_OK;
}
static int adw_step(void *context,unsigned op,const atlas_fwr_ingress *g,uint32_t id,uint16_t word,atlas_sup_status *out)
{
    atlas_file_hps_service *s=context;
    if(op!=SUP_SNAPSHOT||!s->session_valid||!authority_live(s)||!atlas_file_hps_grant_active(s->grant))return -1;
    return s->link_transport.step(s->link_transport.context,op,g,id,word,out);
}
static int adw_live(void *context,const atlas_fwr_ingress *g,const atlas_fwr_receipt *r)
{
    atlas_file_hps_service *s=context;
    if(!g||!r||!roots_live(s))return -1;
    int a=s->afsb.raw.live(s->afsb.raw.context,g,r),b=s->afge.raw.live(s->afge.raw.context,g,r);
    if(a==0&&b==0)return 0;
    return a==1&&b==1&&live(&s->afsb,g,r)==1&&atlas_file_hps_grant_active(s->grant)?1:-1;
}
int atlas_file_hps_service_open_managed_doc_adw1(const atlas_file_hps_service_config *c,
    const atlas_doc_witness_io *io,const atlas_doc_witness_lifetime_io *lifetime,atlas_file_hps_service **out)
{
    if(!out)return SUP_INVALID;
    *out=NULL;
    if(!io||!io->read32||!io->write32||!io->code_live||!lifetime||!lifetime->observe)return SUP_INVALID;
    atlas_file_hps_service *s=NULL;
    int code=atlas_file_hps_service_open_managed(c,&s);if(code!=SUP_OK)return code;
    s->adw_owned=true;s->adw_io=*io;s->adw_life=*lifetime;
    s->adw_transport=(atlas_sup_transport){s,adw_step,adw_live};
    uint8_t writer[32];atlas_doc_witness_client_writer_digest(writer);
    atlas_doc_wire_provider pinned={s,doc_observe};
    s->doc=atlas_native_doc_route_create(writer,&pinned);
    if(!s->doc||atlas_sup_set_finish_gate(s->supervisor,s,adw_finish_gate)!=SUP_OK||
       atlas_native_doc_route_enable_jobs_with_finish(s->doc,s,doc_finish)!=SUP_OK||
       atlas_native_doc_route_attach(s->doc,s->supervisor)!=SUP_OK){release(s);return SUP_FAULT;}
    *out=s;return SUP_OK;
}
int atlas_file_hps_service_open_managed_doc_adw1_epoch(const atlas_file_hps_service_config *c,
    const atlas_doc_witness_io *io,const atlas_doc_witness_lifetime_io *lifetime,atlas_file_hps_service **out)
{
    int rc=atlas_file_hps_service_open_managed_doc_adw1(c,io,lifetime,out);
    if(rc==SUP_OK){(*out)->board_required=true;(*out)->board_create=c->create_journal!=0;}
    return rc;
}
int atlas_file_hps_service_set_board_withdraw(atlas_file_hps_service *s,void *context,int (*withdraw)(void *))
{
    if(!s||!s->board_required||!withdraw)return SUP_INVALID;
    if(s->phase!=SERVICE_NEW||s->board_generation||s->board_withdraw)return SUP_DENIED;
    s->board_withdraw_context=context;s->board_withdraw=withdraw;return SUP_OK;
}
int atlas_file_hps_service_bind_board_reset(atlas_file_hps_service *s,
    const uint8_t expected_bitstream[32],const uint8_t expected_qsys_map[32],
    atlas_board_reset_observe observe,void *context,uint64_t *generation)
{
    if(!generation)return AJ_INVALID;
    *generation=0;
    if(!s||!s->board_required||!s->adw_owned||!s->managed)return AJ_INVALID;
    if(s->phase!=SERVICE_NEW||s->session_valid||s->board_generation||s->adw_generation)return AJ_BUSY;
    if(atlas_mount_witness_check(s->volume_witness)!=AMW_OK)return AJ_FENCE;
    uint64_t g=0;
    int rc=atlas_journal_bind_board_reset(s->journal,s->board_create,expected_bitstream,expected_qsys_map,observe,context,&g);
    if(rc!=AJ_OK)return rc;
    s->board_generation=g;
    if(!roots_live(s))return AJ_FENCE;
    *generation=g;return AJ_OK;
}
int atlas_file_hps_service_board_reset_state(atlas_file_hps_service *s,uint64_t *generation)
{
    if(!generation)return AJ_INVALID;
    *generation=0;
    if(!s||!s->board_required)return AJ_INVALID;
    if(!s->board_generation)return AJ_STALE;
    int rc=atlas_journal_board_reset_state(s->journal,generation);
    if(rc==AJ_OK&&*generation!=s->board_generation){*generation=0;return AJ_FENCE;}
    return rc;
}
static bool adw_prepare(atlas_file_hps_service *s,const atlas_fwr_ingress *g,const atlas_fwr_receipt *r)
{
    if(!s->adw_owned)return true;
    if(!adw_joint_drain(s))return false;
    if(s->adw_client){
        if(atlas_doc_witness_client_rebind(s->adw_client,g,r))return false;
    }else{
        atlas_doc_witness_lifetime_io life={s,adw_lifetime};
        s->adw_client=atlas_doc_witness_client_create_managed(&s->adw_io,&s->adw_transport,&life,g,r,s->poll_limit);
        if(!s->adw_client)return false;
    }
    return atlas_doc_witness_client_provider(s->adw_client,&s->doc_provider)==0;
}
uint16_t atlas_file_hps_doc_select(atlas_file_hps_service *s,uint64_t id,uint32_t version,const char *name,int replace)
{
    if(!s||!s->doc)return FWR_INPUT;
    if(s->phase!=SERVICE_ACTIVE||!s->doc_epoch||!authority_live(s)||!atlas_file_hps_grant_active(s->grant))return FWR_STALE_GRANT;
    return atlas_native_doc_job_select(s->doc,id,&s->ingress,&s->witness,s->doc_epoch,version,name,replace);
}
uint16_t atlas_file_hps_doc_run(atlas_file_hps_service *s,uint64_t id,uint64_t now)
{
    if(!s||!s->doc)return FWR_INPUT;
    atlas_doc_job_result result={0};
    uint16_t code=atlas_native_doc_job_result(s->doc,id,&result);
    if(code==FWR_OK)return FWR_TERMINAL;
    if(code!=FWR_INCOMPLETE)return code;
    if(s->phase!=SERVICE_ACTIVE||!authority_live(s)||!atlas_file_hps_grant_active(s->grant)){
        (void)atlas_file_hps_service_finish(s);return FWR_STALE_GRANT;
    }
    /* Actual AFGE active is an additional live requirement during every
     * internal supervisor save boundary, not just at initial admission. */
    s->doc_running=true;code=atlas_native_doc_job_run(s->doc,id,now);s->doc_running=false;
    return code;
}
uint16_t atlas_file_hps_doc_result(atlas_file_hps_service *s,uint64_t id,atlas_doc_job_result *out)
{return s&&s->doc?atlas_native_doc_job_result(s->doc,id,out):FWR_INPUT;}
int atlas_file_hps_doc_ack(atlas_file_hps_service *s,uint64_t id)
{return s&&s->doc?atlas_native_doc_job_ack(s->doc,id):SUP_INVALID;}
static int same_clear_journal(const atlas_journal_snapshot *a,const atlas_journal_snapshot *b)
{
    return a->phase==AJ_CLEAR&&b->phase==AJ_CLEAR&&a->boot==b->boot&&a->serial==b->serial;
}
static int inspect_current(atlas_file_hps_service *s,atlas_fwr_receipt *out)
{
    atlas_fwr_result r={0};r.lba=UINT32_MAX;
    if(s->backend.inspect(s->backend.context,&r)||r.code!=FWR_OK||r.outcome!=FWR_NONE)return 0;
    *out=r.receipt;return 1;
}
int atlas_file_hps_owner_prepare(atlas_file_hps_service *s,uint16_t owner,atlas_file_hps_owner_plan **out)
{
    if(!out)return SUP_INVALID;
    *out=NULL;
    if(!s||!owner)return SUP_INVALID;
    if(!s->managed||s->owner_plan||s->release_lease||s->release_fenced||!atlas_file_hps_service_release_gate(s))return SUP_DENIED;
    if(s->issued_lease==UINT64_MAX)return SUP_RESTART;
    atlas_journal_snapshot before,after;atlas_fwr_receipt witness;
    if(atlas_journal_state(s->journal,&before)!=AJ_OK||before.phase!=AJ_CLEAR||!before.boot||
       !inspect_current(s,&witness)||!native_drain_gate(s)||
       atlas_journal_state(s->journal,&after)!=AJ_OK||!same_clear_journal(&before,&after))return SUP_DENIED;
    atlas_file_hps_owner_plan *p=calloc(1,sizeof *p);if(!p)return SUP_FAULT;
    /* The only owner-lease source in managed mode. Boot comes from the
     * actual durable journal open; lease is monotonic within that boot,
     * including every cancelled or denied activation. */
    p->service=s;p->ingress=(atlas_fwr_ingress){before.boot,++s->issued_lease,owner};
    p->witness=witness;p->journal_serial=before.serial;
    if(!adw_prepare(s,&p->ingress,&p->witness)){free(p);return SUP_DENIED;}
    s->owner_plan=p;*out=p;return SUP_OK;
}
int atlas_file_hps_owner_view(const atlas_file_hps_owner_plan *p,atlas_fwr_ingress *g,atlas_fwr_receipt *r)
{
    if(g)memset(g,0,sizeof *g);
    if(r)memset(r,0,sizeof *r);
    if(!p||!g||!r||!p->service||p->service->owner_plan!=p)return SUP_DENIED;
    /* Immutable proposal, not board authority or a grant. */
    *g=p->ingress;*r=p->witness;return SUP_OK;
}
int atlas_file_hps_owner_activate(atlas_file_hps_owner_plan **pp,uint64_t now,uint32_t *epoch,uint16_t *why)
{
    if(epoch)*epoch=0;
    if(why)*why=FWR_BAD_OWNER;
    if(!pp||!*pp||!epoch||!why)return SUP_INVALID;
    atlas_file_hps_owner_plan *p=*pp;atlas_file_hps_service *s=p->service;
    bool exact=s&&s->owner_plan==p;
    int rc=SUP_DENIED;atlas_journal_snapshot j;atlas_fwr_receipt current;
    /* Even a denied activation consumes this proposal. No new transport
     * command or payload may run before independent exact board-live
     * witnesses on BOTH ports. The real bind also compares the receipt
     * again, and the actual supervisor still owns the grant protocol. */
    bool qualify=false;
    if(!exact||!s->managed)*why=FWR_BAD_OWNER;
    else if(s->release_lease||s->release_fenced)*why=FWR_BUSY;
    /* The opt-in external board owner has already been published here.
     * Local ports must still be drained, and both live callbacks below
     * must independently prove the exact proposal. All other gates keep
     * the stronger external withdrawal requirement. */
    else if(!native_drain_gate_mode(s,!s->board_withdraw)||atlas_journal_state(s->journal,&j)!=AJ_OK||
            j.boot!=p->ingress.boot||j.phase!=AJ_CLEAR||j.serial!=p->journal_serial)*why=FWR_UNCERTAIN;
    else if(!inspect_current(s,&current))*why=FWR_ACCESS;
    else if(!same_receipt(&p->witness,&current))*why=FWR_STALE_GENERATION;
    else if(s->afsb.raw.live(s->afsb.raw.context,&p->ingress,&p->witness)!=1||
            s->afge.raw.live(s->afge.raw.context,&p->ingress,&p->witness)!=1)*why=FWR_STALE_GRANT;
    else qualify=true;
    if(exact)s->owner_plan=NULL;
    if(qualify)rc=bind_service(s,&p->ingress,&p->witness,p->journal_serial,now,epoch,why);
    free(p);*pp=NULL;return rc;
}
int atlas_file_hps_owner_cancel(atlas_file_hps_owner_plan **pp)
{
    if(!pp||!*pp)return SUP_INVALID;
    atlas_file_hps_owner_plan *p=*pp;atlas_file_hps_service *s=p->service;
    bool exact=s&&s->owner_plan==p;
    bool live=exact&&native_drain_gate(s);
    if(exact){s->owner_plan=NULL;if(!live)s->release_fenced=true;}
    free(p);*pp=NULL;return live?SUP_OK:SUP_NEEDS_RECOVERY;
}
