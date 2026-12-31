#include "atlas_native_doc_wire.h"
#include <stdlib.h>
#include <string.h>
#include <openssl/crypto.h>

struct atlas_doc_wire {
    atlas_fwr_ingress ingress;
    atlas_fwr_receipt receipt;
    atlas_doc_wire_provider provider;
    uint8_t writer[32];
    uint32_t epoch,high_water,version;
    uint16_t flags,length;
    enum atlas_doc_wire_phase phase;
    atlas_doc_capture *capture;
    uint64_t ticket;
    atlas_doc_seal seal;
    int busy;
};
static uint16_t u16(const uint8_t *p){return (uint16_t)(p[0]|((uint16_t)p[1]<<8));}
static uint32_t u32(const uint8_t *p){return (uint32_t)u16(p)|((uint32_t)u16(p+2)<<16);}
static uint64_t u64(const uint8_t *p){return (uint64_t)u32(p)|((uint64_t)u32(p+4)<<32);}
static void w16(uint8_t *p,uint16_t v){p[0]=(uint8_t)v;p[1]=(uint8_t)(v>>8);}
static void w32(uint8_t *p,uint32_t v){w16(p,(uint16_t)v);w16(p+2,(uint16_t)(v>>16));}
static void w64(uint8_t *p,uint64_t v){w32(p,(uint32_t)v);w32(p+4,(uint32_t)(v>>32));}
static uint32_t crc32(const uint8_t *p,size_t n)
{
    uint32_t c=UINT32_MAX;
    for(size_t i=0;i<n;i++){
        c^=p[i];
        for(unsigned j=0;j<8;j++)c=(c>>1)^((0u-(c&1u))&UINT32_C(0xedb88320));
    }
    return ~c;
}
static int zero(const void *p,size_t n){const uint8_t *b=p;for(size_t i=0;i<n;i++)if(b[i])return 0;return 1;}
static int same_receipt(const atlas_fwr_receipt *a,const atlas_fwr_receipt *b)
{
    return a->generation==b->generation&&a->sectors==b->sectors&&
        !memcmp(a->image_name,b->image_name,sizeof a->image_name)&&!CRYPTO_memcmp(a->digest,b->digest,32);
}
static int observe(atlas_doc_wire *s,atlas_doc_wire_observed *o)
{
    memset(o,0,sizeof *o);
    if(s->provider.observe(s->provider.context,o))return 0;
    const atlas_native_doc_record *r=&o->record;
    return r->ingress.boot==s->ingress.boot&&r->ingress.lease==s->ingress.lease&&
        r->ingress.owner==s->ingress.owner&&same_receipt(&r->receipt,&s->receipt)&&
        !CRYPTO_memcmp(r->writer_digest,s->writer,32)&&r->active_mode>=1&&r->active_mode<=2&&r->active_bank<=1;
}
static uint16_t flags(const atlas_native_doc_record *r){return (uint16_t)(r->active_mode+4u*r->active_bank);}
static int ready(const atlas_doc_wire *s,const atlas_doc_wire_observed *o,uint32_t v,uint16_t f,uint16_t n)
{
    const atlas_native_doc_record *r=&o->record;
    return o->scope==DOC_WIRE_CAPTURE&&r->version==v&&v&&flags(r)==f&&
        r->marker==1&&r->frozen==1&&r->exclusive==1&&r->scrubbed==0&&
        r->owner==s->ingress.owner&&r->mode==r->active_mode&&r->bank==r->active_bank&&r->length==n&&n<=1024;
}
static int released(const atlas_doc_wire *s,const atlas_doc_wire_observed *o,uint8_t scope)
{
    const atlas_native_doc_record *r=&o->record;
    return o->scope==scope&&r->version==s->version&&flags(r)==s->flags&&
        r->marker==0&&r->frozen==0&&r->scrubbed==1&&
        (scope==DOC_WIRE_DRAINING?r->exclusive<=1:r->exclusive==(scope==DOC_WIRE_RELEASE))&&
        !r->owner&&!r->mode&&!r->bank&&!r->length;
}
static void retire(atlas_doc_wire *s)
{
    if(s->capture)atlas_doc_capture_close(s->capture);
    s->capture=NULL;s->ticket=0;s->version=0;s->flags=0;s->length=0;
    OPENSSL_cleanse(&s->seal,sizeof s->seal);
}
void atlas_doc_wire_revoke(atlas_doc_wire *s){if(s){retire(s);s->phase=DOC_WIRE_REVOKED;}}
void atlas_doc_wire_close(atlas_doc_wire *s){if(s){atlas_doc_wire_revoke(s);OPENSSL_cleanse(s,sizeof *s);free(s);}}
int atlas_doc_wire_phase_get(const atlas_doc_wire *s){return s?s->phase:DOC_WIRE_REVOKED;}
uint16_t atlas_doc_wire_open(const atlas_fwr_ingress *g,const atlas_fwr_receipt *r,uint32_t epoch,const uint8_t pin[32],const atlas_doc_wire_provider *provider,atlas_doc_wire **out)
{
    if(!out||*out||!provider||!provider->observe||!epoch||!pin)return FWR_INPUT;
    if(zero(pin,32))return FWR_BAD_DIGEST;
    atlas_doc_capture *test=NULL;uint16_t code=atlas_doc_capture_open(g,r,&test);
    if(code!=FWR_OK)return code;
    atlas_doc_capture_close(test);
    atlas_doc_wire *s=calloc(1,sizeof *s);if(!s)return FWR_ALLOC;
    s->ingress=*g;s->receipt=*r;s->epoch=epoch;s->provider=*provider;memcpy(s->writer,pin,32);
    *out=s;return FWR_OK;
}
static void response(const atlas_doc_wire *s,uint8_t op,uint8_t *out)
{
    memset(out,0,124);memcpy(out,"ADR1",4);out[4]=1;out[5]=op;
    w64(out+8,s->ingress.boot);w32(out+16,s->epoch);w16(out+20,s->ingress.owner);
    out[22]=(uint8_t)s->phase;out[23]=(uint8_t)s->flags;
    w32(out+24,s->version);w32(out+28,s->phase==DOC_WIRE_HALF?512u:1024u);w32(out+32,s->length);
    w64(out+36,s->receipt.generation);w32(out+44,s->receipt.sectors);
    if(s->phase>=DOC_WIRE_SEALED)memcpy(out+48,s->seal.digest,32);
    w32(out+120,crc32(out,120));
}
int atlas_doc_wire_exchange(atlas_doc_wire *s,const void *input,size_t n,void *output,size_t cap)
{
    if(!s||s->phase==DOC_WIRE_REVOKED||s->busy)return -1;
    if(!input||!output||n!=564||cap<124){atlas_doc_wire_revoke(s);return -1;}
    s->busy=1;atlas_doc_wire_observed o;
    uint8_t in[564],out[124];memcpy(in,input,sizeof in);
    uint8_t op=in[5];uint16_t f=u16(in+6),length=u16(in+22);
    uint32_t v=u32(in+24),off=u32(in+28);
    if(memcmp(in,"ADC1",4)||in[4]!=1||u32(in+560)!=crc32(in,560)||
       u64(in+8)!=s->ingress.boot||u32(in+16)!=s->epoch||u16(in+20)!=s->ingress.owner||
       !zero(in+32,16)||!v||length>1024||!observe(s,&o))goto fail;
    if(op==1){
        if(!ready(s,&o,v,f,length))goto fail;
        if(s->phase==DOC_WIRE_EMPTY){
            if(off||v<=s->high_water)goto fail;
            s->high_water=v;s->version=v;s->flags=f;s->length=length;
            if(atlas_doc_capture_open(&s->ingress,&s->receipt,&s->capture)!=FWR_OK||
               atlas_doc_capture_begin(s->capture,&s->ingress,&s->receipt,length,&s->ticket)!=FWR_OK)goto fail;
        }else if(s->phase!=DOC_WIRE_HALF||off!=512||v!=s->version||f!=s->flags||length!=s->length)goto fail;
        for(uint32_t i=0;i<512;i++){
            uint8_t c=in[48+i];
            if(off+i<length?(c!=10&&(c<32||c>126)):c!=0)goto fail;
        }
        if(off<length){size_t bytes=length-off;if(bytes>512)bytes=512;
            if(atlas_doc_capture_append(s->capture,&s->ingress,&s->receipt,s->ticket,off,in+48,bytes)!=FWR_OK)goto fail;
        }
        if(off){
            if(atlas_doc_capture_seal(s->capture,&s->ingress,&s->receipt,s->ticket,&s->seal)!=FWR_OK)goto fail;
            s->phase=DOC_WIRE_SEALED;
        }else s->phase=DOC_WIRE_HALF;
        if(!observe(s,&o)||!ready(s,&o,v,f,length))goto fail;
    }else if(op==2){
        if(s->phase!=DOC_WIRE_SEALED||v!=s->version||f!=s->flags||length!=s->length||off!=1024||
           !zero(in+48,512)||!released(s,&o,DOC_WIRE_RELEASE))goto fail;
        if(!observe(s,&o)||!released(s,&o,DOC_WIRE_RELEASE))goto fail;
        s->phase=DOC_WIRE_RELEASE_REPLY;
    }else goto fail;
    response(s,op,out);memcpy(output,out,sizeof out);OPENSSL_cleanse(in,sizeof in);OPENSSL_cleanse(out,sizeof out);s->busy=0;return 0;
fail:
    OPENSSL_cleanse(in,sizeof in);OPENSSL_cleanse(out,sizeof out);atlas_doc_wire_revoke(s);s->busy=0;return -1;
}
uint16_t atlas_doc_wire_take(atlas_doc_wire *s,atlas_doc_capture **out,atlas_doc_seal *meta,uint32_t *version)
{
    if(!s||!out||*out||!meta||!version)return FWR_INPUT;
    if(s->phase==DOC_WIRE_REVOKED)return FWR_STALE_GRANT;
    if(s->busy)return FWR_BUSY;
    if(s->phase!=DOC_WIRE_RELEASE_REPLY)return FWR_INCOMPLETE;
    s->busy=1;atlas_doc_wire_observed o;
    if(!observe(s,&o))goto fail;
    /* The synchronous ACK can make the mailbox idle before the native
     * return gate finishes clearing registers and restoring the selector.
     * Only the trusted monitor may assert DRAINING on exact consumed ID.
     * This state must not expose a handle. */
    if(released(s,&o,DOC_WIRE_RELEASE)||released(s,&o,DOC_WIRE_DRAINING)){s->busy=0;return FWR_INCOMPLETE;}
    if(!released(s,&o,DOC_WIRE_DELIVERED)||!observe(s,&o)||!released(s,&o,DOC_WIRE_DELIVERED))goto fail;
    *out=s->capture;s->capture=NULL;*meta=s->seal;*version=s->version;retire(s);s->phase=DOC_WIRE_EMPTY;s->busy=0;return FWR_OK;
fail:
    atlas_doc_wire_revoke(s);s->busy=0;return FWR_STALE_GRANT;
}
