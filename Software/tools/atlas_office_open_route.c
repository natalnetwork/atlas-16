#include "atlas_office_open_route.h"
#include <openssl/crypto.h>
#include <stdlib.h>
#include <string.h>
struct atlas_office_open_route {
    atlas_sup *sup;
    atlas_store *store;
    atlas_office_open_wire *wire;
    atlas_office_open_provider provider;
    uint8_t profile,rom[32],payload[62];
    size_t payload_size,image_size;
    uint8_t *image;
    atlas_fwr_ingress ingress;
    atlas_fwr_receipt receipt;
    uint32_t epoch;
    uint64_t high_water;
    atlas_office_open_job_record job;
    int bound,terminal,executing,commit_possible;
    void *finish_context;
    int (*finish)(void *);
};
static uint16_t u16(const uint8_t *p){return (uint16_t)(p[0]|((uint16_t)p[1]<<8));}
static uint32_t u32(const uint8_t *p){return (uint32_t)u16(p)|((uint32_t)u16(p+2)<<16);}
static int receipt_same(const atlas_fwr_receipt *a,const atlas_fwr_receipt *b){
    return a->generation==b->generation&&a->sectors==b->sectors&&!memcmp(a->image_name,b->image_name,sizeof a->image_name)&&!CRYPTO_memcmp(a->digest,b->digest,32);
}
static void terminal(atlas_office_open_route *r,uint16_t code){
    r->terminal=1;
    /* Once a commit reply was offered, native publication may already
     * have occurred. No file write was possible: FWR_NONE stays explicit. */
    if(code!=FWR_OK&&r->commit_possible)code=FWR_UNCERTAIN;
    memset(&r->job.result,0,sizeof r->job.result);r->job.result.code=code;r->job.result.lba=UINT32_MAX;
    if(code==FWR_OK)r->job.result.receipt=r->receipt;
    else memset(&r->job.delivery,0,sizeof r->job.delivery);
    OPENSSL_cleanse(r->payload,sizeof r->payload);r->payload_size=0;
}
static void revoke(void *ctx){
    atlas_office_open_route *r=ctx;
    r->bound=0;
    if(r->wire)atlas_office_open_wire_revoke(r->wire);
    if(r->job.id&&!r->terminal)terminal(r,FWR_STALE_GRANT);
}
static int bind(void *ctx,const atlas_fwr_ingress *g,const atlas_fwr_receipt *prior,uint32_t epoch){
    atlas_office_open_route *r=ctx;
    if(r->job.id||!epoch)return -1;
    atlas_office_open_wire_close(r->wire);
    r->wire=NULL;r->commit_possible=0;r->ingress=*g;r->receipt=*prior;r->epoch=epoch;r->bound=1;return 0;
}
static uint16_t read_exact(atlas_office_open_route *r,const char *name,uint8_t bytes[62],size_t *n){
    atlas_fwr_result rr={0};uint16_t c=atlas_store_read_file(r->store,&r->receipt,name,bytes,62,n,&rr);
    if(c==FWR_OK&&(rr.outcome!=FWR_NONE||!receipt_same(&rr.receipt,&r->receipt)))c=FWR_STALE_GENERATION;
    if(c==FWR_OK&&*n!=(r->profile==AOI_SHEET01?62u:26u))c=FWR_BAD_LENGTH;
    OPENSSL_cleanse(&rr,sizeof rr);return c;
}
static int source_live(atlas_office_open_route *r){
    uint8_t bytes[62]={0};size_t n=0;
    uint16_t c=read_exact(r,r->job.name,bytes,&n);
    int ok=c==FWR_OK&&n==r->payload_size&&!CRYPTO_memcmp(bytes,r->payload,n);
    OPENSSL_cleanse(bytes,sizeof bytes);return ok;
}
static int exchange(void *ctx,const uint8_t in[ATLAS_FWR_REQUEST_BYTES],uint8_t out[ATLAS_FWR_REPLY_BYTES]){
    atlas_office_open_route *r=ctx;
    if(!r->bound||!r->job.id||r->terminal||r->executing||!r->wire||in[4]!=3||in[36]!=r->profile||
       u32(in+24)!=r->job.version||u16(in+32)!=r->job.session||u16(in+34)!=r->job.freeze_epoch)return -1;
    if(!source_live(r))return -1;
    int rc=atlas_office_open_wire_exchange(r->wire,in,ATLAS_FWR_REQUEST_BYTES,out,ATLAS_FWR_REPLY_BYTES);
    if(!rc&&!source_live(r)){OPENSSL_cleanse(out,ATLAS_FWR_REPLY_BYTES);return -1;}
    if(!rc&&atlas_office_open_wire_phase_get(r->wire)==AOO_COMMIT_REPLY)r->commit_possible=1;
    return rc;
}
static int idle(void *ctx){(void)ctx;return 0;} /* AFW1 never authorized */
static int release_reply(void *ctx){
    atlas_office_open_route *r=ctx;return r->executing&&atlas_office_open_wire_phase_get(r->wire)==AOO_COMMIT_REPLY;
}
static uint16_t consume(void *ctx,uint8_t out[1024],uint32_t *length,uint8_t digest[32]){
    (void)ctx;(void)out;(void)length;(void)digest;return FWR_ACCESS; /* no save */
}
atlas_office_open_route *atlas_office_open_route_create(uint8_t p,const uint8_t rom[32],const void *image,size_t n,
    atlas_store *store,const atlas_office_open_provider *provider){
    static const uint8_t zero[32]={0};
    if(p<AOI_SHEET01||p>AOI_DB02||!rom||!CRYPTO_memcmp(rom,zero,32)||!store||!provider||!provider->observe||
       !image||!n||n>65536)return NULL;
    atlas_office_open_route *r=calloc(1,sizeof *r);if(!r)return NULL;
    r->image=malloc(n);if(!r->image){free(r);return NULL;}
    r->profile=p;memcpy(r->rom,rom,32);r->provider=*provider;r->store=store;r->image_size=n;memcpy(r->image,image,n);return r;
}
int atlas_office_open_route_set_finish(atlas_office_open_route *r,void *ctx,int (*f)(void *)){
    if(!r||r->sup||r->finish||!ctx||!f)return SUP_INVALID;
    r->finish_context=ctx;r->finish=f;return SUP_OK;
}
int atlas_office_open_route_attach(atlas_office_open_route *r,atlas_sup *s){
    if(!r||!s||r->sup)return SUP_INVALID;
    atlas_sup_doc_route d={r,bind,exchange,idle,release_reply,revoke,consume};
    int c=atlas_sup_set_doc_route(s,&d);if(c==SUP_OK)r->sup=s;return c;
}
static int target_valid(uint8_t p,const char *n){
    size_t i=0;for(;i<17&&n[i];i++){
        char c=n[i];if((c>='A'&&c<='Z')||(c>='0'&&c<='9'))continue;
        if(!i||(c!='.'&&c!='_'&&c!='-'))return 0;
    }
    return i>=5&&i<=16&&!memcmp(n+i-4,p==AOI_SHEET01?".ASH":".ADB",4);
}
int atlas_office_open_route_matches(const atlas_office_open_route *r,uint8_t profile,const uint8_t rom[32],
    const atlas_fwr_ingress *g,const atlas_fwr_receipt *prior,uint32_t epoch)
{
    return r&&rom&&g&&prior&&r->sup&&r->bound&&!r->job.id&&!r->wire&&!r->executing&&
        profile==r->profile&&!CRYPTO_memcmp(rom,r->rom,32)&&epoch&&epoch==r->epoch&&
        g->boot==r->ingress.boot&&g->lease==r->ingress.lease&&g->owner==r->ingress.owner&&receipt_same(prior,&r->receipt);
}
uint16_t atlas_office_open_job_select(atlas_office_open_route *r,uint64_t id,const atlas_fwr_ingress *g,const atlas_fwr_receipt *prior,
    uint32_t epoch,uint32_t version,uint16_t session,uint16_t freeze,const char *name){
    if(!r||!r->sup||!g||!prior||!id||!version||!session||session>32767||!freeze||freeze>32767||!name)return FWR_INPUT;
    if(r->job.id)return FWR_BUSY;
    if(id<=r->high_water)return FWR_STALE_TRANSACTION;
    if(!r->bound||r->wire||epoch!=r->epoch||g->boot!=r->ingress.boot||g->lease!=r->ingress.lease||
       g->owner!=r->ingress.owner||!receipt_same(prior,&r->receipt))return FWR_STALE_GRANT;
    if(!target_valid(r->profile,name))return FWR_BAD_NAME;
    uint8_t data[62]={0};size_t n=0;
    uint16_t c=read_exact(r,name,data,&n);
    if(c==FWR_OK)c=atlas_office_open_wire_prepare(g,prior,epoch,r->profile,r->rom,r->image,r->image_size,data,n,&r->provider,&r->wire);
    if(c==FWR_OK){
        memset(&r->job,0,sizeof r->job);r->job.id=id;r->job.ingress=*g;r->job.prior=*prior;r->job.epoch=epoch;r->job.version=version;
        r->job.session=session;r->job.freeze_epoch=freeze;r->job.profile=r->profile;memcpy(r->job.name,name,strlen(name));r->high_water=id;
        memcpy(r->payload,data,n);r->payload_size=n;
    }
    OPENSSL_cleanse(data,sizeof data);return c;
}
uint16_t atlas_office_open_job_run(atlas_office_open_route *r,uint64_t id){
    if(!r||!r->sup||!id)return FWR_INPUT;
    if(id!=r->job.id)return FWR_STALE_TRANSACTION;
    if(r->terminal)return FWR_TERMINAL;
    if(r->executing)return FWR_BUSY;
    r->executing=1;
    uint16_t c=FWR_INCOMPLETE;
    if(atlas_sup_doc_delivery_idle(r->sup)){
        atlas_office_open_result z={0};
        c=atlas_office_open_wire_take(r->wire,&z);
        if(c==FWR_OK&&(z.version!=r->job.version||z.session!=r->job.session||z.freeze_epoch!=r->job.freeze_epoch))
            c=FWR_STALE_GRANT;
        if(c==FWR_OK){r->job.delivery=z;terminal(r,FWR_OK);}
        else if(c!=FWR_INCOMPLETE){terminal(r,c);c=r->job.result.code;(void)atlas_sup_withdraw(r->sup);}
    }else if(r->terminal)c=r->job.result.code;
    r->executing=0;return c;
}
uint16_t atlas_office_open_job_result(atlas_office_open_route *r,uint64_t id,atlas_office_open_job_record *out){
    if(!r||!out||!id)return FWR_INPUT;
    if(id!=r->job.id)return FWR_STALE_TRANSACTION;
    if(!r->terminal)return FWR_INCOMPLETE;
    *out=r->job;return FWR_OK;
}
int atlas_office_open_job_ack(atlas_office_open_route *r,uint64_t id){
    if(!r||!r->sup||!id||r->job.id!=id||!r->terminal||r->executing)return SUP_INVALID;
    int c=r->finish?r->finish(r->finish_context):atlas_sup_finish(r->sup);
    if(c==SUP_OK){atlas_office_open_wire_close(r->wire);r->wire=NULL;OPENSSL_cleanse(&r->job,sizeof r->job);r->terminal=0;}
    return c;
}
void atlas_office_open_route_destroy(atlas_office_open_route *r){
    if(r){atlas_office_open_wire_close(r->wire);OPENSSL_cleanse(r->image,r->image_size);free(r->image);OPENSSL_cleanse(r,sizeof *r);free(r);}
}
