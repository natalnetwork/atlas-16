#include "atlas_native_doc_route.h"
#include <stdlib.h>
#include <string.h>
#include <openssl/crypto.h>
struct atlas_native_doc_route {
    atlas_doc_wire *wire;
    atlas_doc_wire_provider provider;
    atlas_sup *sup;
    uint8_t writer[32];
    atlas_fwr_ingress ingress;
    atlas_fwr_receipt receipt;
    uint32_t epoch;
    uint64_t high_water;
    atlas_doc_job_result job;
    uint8_t jobs,terminal,executing;
    void *finish_context;
    int (*finish)(void *);
};
static void revoke(void *ctx)
{
    atlas_native_doc_route *r=ctx;
    if(r->wire)atlas_doc_wire_revoke(r->wire);
    if(r->jobs&&r->job.id&&!r->terminal&&!r->executing){
        r->job.result.code=FWR_STALE_GRANT;r->job.result.lba=UINT32_MAX;r->terminal=1;
    }
}
static int bind(void *ctx,const atlas_fwr_ingress *g,const atlas_fwr_receipt *w,uint32_t epoch)
{
    atlas_native_doc_route *r=ctx;
    if(r->job.id)return -1;
    if(r->wire){atlas_doc_wire_close(r->wire);r->wire=NULL;}
    if(atlas_doc_wire_open(g,w,epoch,r->writer,&r->provider,&r->wire)!=FWR_OK)return -1;
    r->ingress=*g;r->receipt=*w;r->epoch=epoch;return 0;
}
static int exchange(void *ctx,const uint8_t input[ATLAS_FWR_REQUEST_BYTES],uint8_t output[ATLAS_FWR_REPLY_BYTES])
{
    atlas_native_doc_route *r=ctx;
    if(r->jobs){
        uint32_t version=(uint32_t)input[24]|((uint32_t)input[25]<<8)|((uint32_t)input[26]<<16)|((uint32_t)input[27]<<24);
        if(!r->job.id||r->terminal||r->executing||version!=r->job.version)return -1;
    }
    return atlas_doc_wire_exchange(r->wire,input,ATLAS_FWR_REQUEST_BYTES,output,ATLAS_FWR_REPLY_BYTES);
}
static int idle(void *ctx){atlas_native_doc_route *r=ctx;return (!r->jobs||r->executing)&&atlas_doc_wire_phase_get(r->wire)==DOC_WIRE_EMPTY;}
static int release_reply(void *ctx){atlas_native_doc_route *r=ctx;return (!r->jobs||r->executing)&&atlas_doc_wire_phase_get(r->wire)==DOC_WIRE_RELEASE_REPLY;}
/* Called only by the attached supervisor after actual AFSB idle;
 * the independent native return/witness is still checked here. */
static uint16_t consume(void *ctx,uint8_t bytes[1024],uint32_t *length,uint8_t digest[32])
{
    atlas_native_doc_route *r=ctx;atlas_doc_capture *cap=NULL;
    if(r->jobs&&!r->executing)return FWR_ACCESS;
    atlas_doc_seal seal={0},verified={0};uint32_t version=0;
    uint16_t code=atlas_doc_wire_take(r->wire,&cap,&seal,&version);
    if(code!=FWR_OK)return code;
    code=atlas_doc_capture_seal(cap,&r->ingress,&r->receipt,seal.snapshot,&verified);
    if(code==FWR_OK&&(seal.snapshot!=verified.snapshot||seal.length!=verified.length||
       seal.length>1024||!version||(r->jobs&&version!=r->job.version)||CRYPTO_memcmp(seal.digest,verified.digest,32)))code=FWR_BAD_DIGEST;
    for(uint32_t pos=0;code==FWR_OK&&pos<seal.length;){
        size_t n=seal.length-pos;if(n>ATLAS_FWR_MAX_CHUNK)n=ATLAS_FWR_MAX_CHUNK;
        code=atlas_doc_capture_read(cap,&r->ingress,&r->receipt,seal.snapshot,pos,bytes+pos,n);
        pos+=(uint32_t)n;
    }
    atlas_doc_capture_close(cap); // consume even on name or filesystem failure
    if(code==FWR_OK){*length=seal.length;memcpy(digest,seal.digest,32);}
    OPENSSL_cleanse(&seal,sizeof seal);OPENSSL_cleanse(&verified,sizeof verified);return code;
}
atlas_native_doc_route *atlas_native_doc_route_create(const uint8_t expected_writer[32],const atlas_doc_wire_provider *p)
{
    if(!expected_writer||!p||!p->observe)return NULL;
    static const uint8_t zero[32]={0};if(!CRYPTO_memcmp(expected_writer,zero,32))return NULL;
    atlas_native_doc_route *r=calloc(1,sizeof *r);if(!r)return NULL;
    memcpy(r->writer,expected_writer,32);r->provider=*p;return r;
}
int atlas_native_doc_route_attach(atlas_native_doc_route *r,atlas_sup *s)
{
    if(!r||!s||r->sup)return SUP_INVALID;
    atlas_sup_doc_route d={r,bind,exchange,idle,release_reply,revoke,consume};
    int code=atlas_sup_set_doc_route(s,&d);if(code==SUP_OK)r->sup=s;return code;
}
uint16_t atlas_native_doc_route_take(atlas_native_doc_route *r,atlas_doc_capture **out,atlas_doc_seal *meta,uint32_t *version)
{
    if(!r||!r->wire||!r->sup||!out||*out||!meta||!version)return FWR_INPUT;
    if(r->jobs)return FWR_ACCESS;
    if(atlas_doc_wire_phase_get(r->wire)==DOC_WIRE_REVOKED)return FWR_STALE_GRANT;
    if(!atlas_sup_doc_delivery_idle(r->sup))return atlas_doc_wire_phase_get(r->wire)==DOC_WIRE_REVOKED?FWR_STALE_GRANT:FWR_INCOMPLETE;
    return atlas_doc_wire_take(r->wire,out,meta,version);
}
uint16_t atlas_native_doc_route_save(atlas_native_doc_route *r,const char *name,int replace,uint64_t now,atlas_fwr_result *result)
{
    if(!result)return FWR_INPUT;
    memset(result,0,sizeof *result);result->lba=UINT32_MAX;
    if(!r||!r->wire||!r->sup||!name||(replace!=0&&replace!=1)){result->code=FWR_INPUT;return result->code;}
    if(r->jobs){result->code=FWR_ACCESS;return result->code;}
    if(atlas_doc_wire_phase_get(r->wire)==DOC_WIRE_REVOKED){result->code=FWR_STALE_GRANT;return result->code;}
    return atlas_sup_doc_save(r->sup,r,name,replace,now,result);
}
int atlas_native_doc_route_enable_jobs(atlas_native_doc_route *r)
{
    if(!r||r->sup||r->jobs)return SUP_INVALID;
    r->jobs=1;return SUP_OK;
}
int atlas_native_doc_route_enable_jobs_with_finish(atlas_native_doc_route *r,void *context,int (*finish)(void *))
{
    if(!context||!finish)return SUP_INVALID;
    int code=atlas_native_doc_route_enable_jobs(r);
    if(code==SUP_OK){r->finish_context=context;r->finish=finish;}
    return code;
}
int atlas_native_doc_job_pending(const atlas_native_doc_route *r){return r&&r->jobs&&r->job.id!=0;}
int atlas_native_doc_job_terminal(const atlas_native_doc_route *r){return atlas_native_doc_job_pending(r)&&r->terminal;}
static int receipt_same(const atlas_fwr_receipt *a,const atlas_fwr_receipt *b)
{
    return a->generation==b->generation&&a->sectors==b->sectors&&
        !memcmp(a->image_name,b->image_name,sizeof a->image_name)&&!CRYPTO_memcmp(a->digest,b->digest,32);
}
static int target_valid(const char *n)
{
    unsigned i=0;
    for(;i<17&&n[i];i++){
        char c=n[i];
        if((c>='A'&&c<='Z')||(c>='0'&&c<='9'))continue;
        if(!i||(c!='.'&&c!='_'&&c!='-'))return 0;
    }
    return i>0&&i<=16;
}
uint16_t atlas_native_doc_job_select(atlas_native_doc_route *r,uint64_t id,const atlas_fwr_ingress *g,
    const atlas_fwr_receipt *prior,uint32_t epoch,uint32_t version,const char *name,int replace)
{
    if(!r||!r->jobs||!r->sup||!g||!prior||!id||!version||!name||(replace!=0&&replace!=1))return FWR_INPUT;
    if(r->job.id)return FWR_BUSY;
    if(id<=r->high_water)return FWR_STALE_TRANSACTION;
    if(!r->wire||atlas_doc_wire_phase_get(r->wire)!=DOC_WIRE_EMPTY||epoch!=r->epoch||
       g->boot!=r->ingress.boot||g->lease!=r->ingress.lease||g->owner!=r->ingress.owner||
       !receipt_same(prior,&r->receipt))return FWR_STALE_GRANT;
    if(!target_valid(name))return FWR_BAD_NAME;
    memset(&r->job,0,sizeof r->job);r->job.id=id;r->job.ingress=*g;r->job.prior=*prior;
    r->job.epoch=epoch;r->job.version=version;r->job.replace=(uint8_t)replace;
    memcpy(r->job.name,name,strlen(name));r->high_water=id;return FWR_OK;
}
uint16_t atlas_native_doc_job_run(atlas_native_doc_route *r,uint64_t id,uint64_t now)
{
    if(!r||!r->jobs||!id||!r->sup)return FWR_INPUT;
    if(id!=r->job.id)return FWR_STALE_TRANSACTION;
    if(r->terminal)return FWR_TERMINAL;
    if(r->executing)return FWR_BUSY;
    r->executing=1;
    atlas_fwr_result out={0};
    uint16_t code=atlas_sup_doc_save(r->sup,r,r->job.name,r->job.replace,now,&out);
    r->executing=0;
    if(code!=FWR_INCOMPLETE){r->terminal=1;r->job.result=out;}
    OPENSSL_cleanse(&out,sizeof out);return code;
}
uint16_t atlas_native_doc_job_result(atlas_native_doc_route *r,uint64_t id,atlas_doc_job_result *out)
{
    if(!r||!r->jobs||!out||!id)return FWR_INPUT;
    if(id!=r->job.id)return FWR_STALE_TRANSACTION;
    if(!r->terminal)return FWR_INCOMPLETE;
    *out=r->job;return FWR_OK;
}
int atlas_native_doc_job_ack(atlas_native_doc_route *r,uint64_t id)
{
    if(!r||!r->jobs||!r->sup||!id||r->job.id!=id||!r->terminal||r->executing)return SUP_INVALID;
    int code=r->finish?r->finish(r->finish_context):atlas_sup_finish(r->sup);
    if(code==SUP_OK){OPENSSL_cleanse(&r->job,sizeof r->job);r->terminal=0;}
    return code;
}
void atlas_native_doc_route_destroy(atlas_native_doc_route *r)
{
    if(r){atlas_doc_wire_close(r->wire);OPENSSL_cleanse(r,sizeof *r);free(r);}
}
