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
};
static void revoke(void *ctx){atlas_native_doc_route *r=ctx;if(r->wire)atlas_doc_wire_revoke(r->wire);}
static int bind(void *ctx,const atlas_fwr_ingress *g,const atlas_fwr_receipt *w,uint32_t epoch)
{
    atlas_native_doc_route *r=ctx;
    if(r->wire){atlas_doc_wire_close(r->wire);r->wire=NULL;}
    if(atlas_doc_wire_open(g,w,epoch,r->writer,&r->provider,&r->wire)!=FWR_OK)return -1;
    r->ingress=*g;r->receipt=*w;return 0;
}
static int exchange(void *ctx,const uint8_t input[ATLAS_FWR_REQUEST_BYTES],uint8_t output[ATLAS_FWR_REPLY_BYTES])
{
    atlas_native_doc_route *r=ctx;
    return atlas_doc_wire_exchange(r->wire,input,ATLAS_FWR_REQUEST_BYTES,output,ATLAS_FWR_REPLY_BYTES);
}
static int idle(void *ctx){atlas_native_doc_route *r=ctx;return atlas_doc_wire_phase_get(r->wire)==DOC_WIRE_EMPTY;}
static int release_reply(void *ctx){atlas_native_doc_route *r=ctx;return atlas_doc_wire_phase_get(r->wire)==DOC_WIRE_RELEASE_REPLY;}
/* Called only by the attached supervisor after actual AFSB idle;
 * the independent native return/witness is still checked here. */
static uint16_t consume(void *ctx,uint8_t bytes[1024],uint32_t *length,uint8_t digest[32])
{
    atlas_native_doc_route *r=ctx;atlas_doc_capture *cap=NULL;
    atlas_doc_seal seal={0},verified={0};uint32_t version=0;
    uint16_t code=atlas_doc_wire_take(r->wire,&cap,&seal,&version);
    if(code!=FWR_OK)return code;
    code=atlas_doc_capture_seal(cap,&r->ingress,&r->receipt,seal.snapshot,&verified);
    if(code==FWR_OK&&(seal.snapshot!=verified.snapshot||seal.length!=verified.length||
       seal.length>1024||!version||CRYPTO_memcmp(seal.digest,verified.digest,32)))code=FWR_BAD_DIGEST;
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
    if(atlas_doc_wire_phase_get(r->wire)==DOC_WIRE_REVOKED)return FWR_STALE_GRANT;
    if(!atlas_sup_doc_delivery_idle(r->sup))return atlas_doc_wire_phase_get(r->wire)==DOC_WIRE_REVOKED?FWR_STALE_GRANT:FWR_INCOMPLETE;
    return atlas_doc_wire_take(r->wire,out,meta,version);
}
uint16_t atlas_native_doc_route_save(atlas_native_doc_route *r,const char *name,int replace,uint64_t now,atlas_fwr_result *result)
{
    if(!result)return FWR_INPUT;
    memset(result,0,sizeof *result);result->lba=UINT32_MAX;
    if(!r||!r->wire||!r->sup||!name||(replace!=0&&replace!=1)){result->code=FWR_INPUT;return result->code;}
    if(atlas_doc_wire_phase_get(r->wire)==DOC_WIRE_REVOKED){result->code=FWR_STALE_GRANT;return result->code;}
    return atlas_sup_doc_save(r->sup,r,name,replace,now,result);
}
void atlas_native_doc_route_destroy(atlas_native_doc_route *r)
{
    if(r){atlas_doc_wire_close(r->wire);OPENSSL_cleanse(r,sizeof *r);free(r);}
}
