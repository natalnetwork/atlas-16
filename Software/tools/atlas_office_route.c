#include "atlas_office_route.h"
#include <openssl/crypto.h>
#include <openssl/evp.h>
#include <stdlib.h>
#include <string.h>
struct atlas_office_route {
    atlas_sup *sup;
    atlas_office_wire *wire;
    atlas_office_wire_provider provider;
    uint8_t profile,rom[32];
    atlas_fwr_ingress ingress;
    atlas_fwr_receipt receipt;
    uint32_t epoch;
    uint64_t high_water;
    atlas_office_job_record job;
    int terminal,executing;
    void *finish_context;
    int (*finish)(void *);
};
static uint16_t u16(const uint8_t *p){return (uint16_t)(p[0]|((uint16_t)p[1]<<8));}
static uint32_t u32(const uint8_t *p){return (uint32_t)u16(p)|((uint32_t)u16(p+2)<<16);}
static int receipt_same(const atlas_fwr_receipt *a,const atlas_fwr_receipt *b){
    return a->generation==b->generation&&a->sectors==b->sectors&&!memcmp(a->image_name,b->image_name,sizeof a->image_name)&&!CRYPTO_memcmp(a->digest,b->digest,32);
}
static void revoke(void *ctx){
    atlas_office_route *r=ctx;
    if(r->wire)atlas_office_wire_revoke(r->wire);
    if(r->job.id&&!r->terminal&&!r->executing){
        r->job.result.code=FWR_STALE_GRANT;r->job.result.lba=UINT32_MAX;r->terminal=1;
    }
}
static int bind(void *ctx,const atlas_fwr_ingress *g,const atlas_fwr_receipt *w,uint32_t epoch){
    atlas_office_route *r=ctx;
    if(r->job.id)return -1;
    if(r->wire){atlas_office_wire_close(r->wire);r->wire=NULL;}
    if(atlas_office_wire_open(g,w,epoch,r->profile,r->rom,&r->provider,&r->wire)!=FWR_OK)return -1;
    r->ingress=*g;r->receipt=*w;r->epoch=epoch;return 0;
}
static int exchange(void *ctx,const uint8_t in[ATLAS_FWR_REQUEST_BYTES],uint8_t out[ATLAS_FWR_REPLY_BYTES]){
    atlas_office_route *r=ctx;
    if(!r->job.id||r->terminal||r->executing||in[4]!=2||in[36]!=r->profile||
       u32(in+24)!=r->job.version||u16(in+32)!=r->job.session||u16(in+34)!=r->job.freeze_epoch)return -1;
    return atlas_office_wire_exchange(r->wire,in,ATLAS_FWR_REQUEST_BYTES,out,ATLAS_FWR_REPLY_BYTES);
}
static int idle(void *ctx){atlas_office_route *r=ctx;return r->executing&&atlas_office_wire_phase_get(r->wire)==AOW_EMPTY;}
static int release_reply(void *ctx){atlas_office_route *r=ctx;return r->executing&&atlas_office_wire_phase_get(r->wire)==AOW_RELEASE_REPLY;}
static uint16_t consume(void *ctx,uint8_t out[1024],uint32_t *length,uint8_t digest[32]){
    atlas_office_route *r=ctx;
    if(!r->executing)return FWR_ACCESS;
    atlas_office_wire_result z={0};uint16_t c=atlas_office_wire_take(r->wire,&z);
    if(c!=FWR_OK)return c;
    uint8_t kind=r->profile==AOI_SHEET01?AASC_SHEET:AASC_DATABASE;
    uint8_t size=kind==AASC_SHEET?62:26;
    if(z.version!=r->job.version||z.session!=r->job.session||z.freeze_epoch!=r->job.freeze_epoch||z.kind!=kind||z.length!=size)c=FWR_INVALID_REQUEST;
    uint8_t actual[32];unsigned n=0;
    if(c==FWR_OK&&(!EVP_Digest(z.data,z.length,actual,&n,EVP_sha256(),NULL)||n!=sizeof actual||CRYPTO_memcmp(actual,z.digest,32)))c=FWR_BAD_DIGEST;
    if(c==FWR_OK){memcpy(out,z.data,z.length);*length=z.length;memcpy(digest,z.digest,32);}
    OPENSSL_cleanse(actual,sizeof actual);OPENSSL_cleanse(&z,sizeof z);return c;
}
atlas_office_route *atlas_office_route_create(uint8_t profile,const uint8_t rom[32],const atlas_office_wire_provider *provider){
    static const uint8_t zero[32]={0};
    if(profile<AOI_SHEET01||profile>AOI_DB02||!rom||!CRYPTO_memcmp(rom,zero,32)||!provider||!provider->observe)return NULL;
    atlas_office_route *r=calloc(1,sizeof *r);if(!r)return NULL;
    r->profile=profile;memcpy(r->rom,rom,32);r->provider=*provider;return r;
}
int atlas_office_route_set_finish(atlas_office_route *r,void *ctx,int (*finish)(void *)){
    if(!r||r->sup||r->finish||!ctx||!finish)return SUP_INVALID;
    r->finish_context=ctx;r->finish=finish;return SUP_OK;
}
int atlas_office_route_attach(atlas_office_route *r,atlas_sup *s){
    if(!r||!s||r->sup)return SUP_INVALID;
    atlas_sup_doc_route d={r,bind,exchange,idle,release_reply,revoke,consume};
    int c=atlas_sup_set_doc_route(s,&d);if(c==SUP_OK)r->sup=s;return c;
}
static int target_valid(uint8_t profile,const char *n){
    size_t i=0;
    for(;i<17&&n[i];i++){
        char c=n[i];if((c>='A'&&c<='Z')||(c>='0'&&c<='9'))continue;
        if(!i||(c!='.'&&c!='_'&&c!='-'))return 0;
    }
    return i>=5&&i<=16&&!memcmp(n+i-4,profile==AOI_SHEET01?".ASH":".ADB",4);
}
uint16_t atlas_office_job_select(atlas_office_route *r,uint64_t id,const atlas_fwr_ingress *g,const atlas_fwr_receipt *prior,
    uint32_t epoch,uint32_t version,uint16_t session,uint16_t freeze,const char *name,int replace){
    if(!r||!r->sup||!g||!prior||!id||!version||!session||session>32767||!freeze||freeze>32767||!name||(replace!=0&&replace!=1))return FWR_INPUT;
    if(r->job.id)return FWR_BUSY;
    if(id<=r->high_water)return FWR_STALE_TRANSACTION;
    if(!r->wire||atlas_office_wire_phase_get(r->wire)!=AOW_EMPTY||epoch!=r->epoch||
       g->boot!=r->ingress.boot||g->lease!=r->ingress.lease||g->owner!=r->ingress.owner||!receipt_same(prior,&r->receipt))return FWR_STALE_GRANT;
    if(!target_valid(r->profile,name))return FWR_BAD_NAME;
    memset(&r->job,0,sizeof r->job);r->job.id=id;r->job.ingress=*g;r->job.prior=*prior;
    r->job.epoch=epoch;r->job.version=version;r->job.session=session;r->job.freeze_epoch=freeze;r->job.profile=r->profile;
    memcpy(r->job.name,name,strlen(name));r->job.replace=(uint8_t)replace;r->high_water=id;return FWR_OK;
}
uint16_t atlas_office_job_run(atlas_office_route *r,uint64_t id,uint64_t now){
    if(!r||!r->sup||!id)return FWR_INPUT;
    if(id!=r->job.id)return FWR_STALE_TRANSACTION;
    if(r->terminal)return FWR_TERMINAL;
    if(r->executing)return FWR_BUSY;
    r->executing=1;atlas_fwr_result out={0};
    uint16_t c=atlas_sup_doc_save(r->sup,r,r->job.name,r->job.replace,now,&out);
    r->executing=0;if(c!=FWR_INCOMPLETE){r->terminal=1;r->job.result=out;}
    OPENSSL_cleanse(&out,sizeof out);return c;
}
uint16_t atlas_office_job_result(atlas_office_route *r,uint64_t id,atlas_office_job_record *out){
    if(!r||!out||!id)return FWR_INPUT;
    if(id!=r->job.id)return FWR_STALE_TRANSACTION;
    if(!r->terminal)return FWR_INCOMPLETE;
    *out=r->job;return FWR_OK;
}
int atlas_office_job_ack(atlas_office_route *r,uint64_t id){
    if(!r||!r->sup||!id||r->job.id!=id||!r->terminal||r->executing)return SUP_INVALID;
    int c=r->finish?r->finish(r->finish_context):atlas_sup_finish(r->sup);
    if(c==SUP_OK){OPENSSL_cleanse(&r->job,sizeof r->job);r->terminal=0;}
    return c;
}
void atlas_office_route_destroy(atlas_office_route *r){
    if(r){atlas_office_wire_close(r->wire);OPENSSL_cleanse(r,sizeof *r);free(r);}
}
