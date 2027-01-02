#include "atlas_office_wire.h"
#include <openssl/crypto.h>
#include <stdlib.h>
#include <string.h>

struct atlas_office_wire {
    atlas_fwr_ingress ingress;
    atlas_fwr_receipt receipt;
    atlas_office_wire_provider provider;
    uint8_t rom[32],profile,flags;
    uint32_t epoch,version,high_version,received;
    uint16_t session,freeze_epoch,high_session,high_freeze,total;
    enum atlas_office_wire_phase phase;
    atlas_office_ingest *ingest;
    atlas_app_capture_result sealed;
    int busy;
};
static uint16_t u16(const uint8_t *p){return (uint16_t)(p[0]|((uint16_t)p[1]<<8));}
static uint32_t u32(const uint8_t *p){return (uint32_t)u16(p)|((uint32_t)u16(p+2)<<16);}
static uint64_t u64(const uint8_t *p){return (uint64_t)u32(p)|((uint64_t)u32(p+4)<<32);}
static void w16(uint8_t *p,uint16_t v){p[0]=(uint8_t)v;p[1]=(uint8_t)(v>>8);}
static void w32(uint8_t *p,uint32_t v){w16(p,(uint16_t)v);w16(p+2,(uint16_t)(v>>16));}
static void w64(uint8_t *p,uint64_t v){w32(p,(uint32_t)v);w32(p+4,(uint32_t)(v>>32));}
static uint32_t crc32(const uint8_t *p,size_t n){
    uint32_t c=UINT32_MAX;
    for(size_t i=0;i<n;i++){c^=p[i];for(unsigned j=0;j<8;j++)c=(c>>1)^((0u-(c&1u))&UINT32_C(0xedb88320));}
    return ~c;
}
static int zero(const void *p,size_t n){const uint8_t *b=p;for(size_t i=0;i<n;i++)if(b[i])return 0;return 1;}
static int receipt_equal(const atlas_fwr_receipt *a,const atlas_fwr_receipt *b){
    return a->generation==b->generation&&a->sectors==b->sectors&&!memcmp(a->image_name,b->image_name,sizeof a->image_name)&&!CRYPTO_memcmp(a->digest,b->digest,32);
}
static uint16_t total_for(uint8_t p){switch(p){case AOI_SHEET01:return 4348;case AOI_DB01:return 4374;case AOI_DB02:return 4394;default:return 0;}}
static int observe(atlas_office_wire *s,atlas_office_wire_observed *o){
    memset(o,0,sizeof *o);
    if(s->provider.observe(s->provider.context,o))return 0;
    return o->ingress.boot==s->ingress.boot&&o->ingress.lease==s->ingress.lease&&
           o->ingress.owner==s->ingress.owner&&receipt_equal(&o->receipt,&s->receipt)&&
           !CRYPTO_memcmp(o->rom,s->rom,32)&&o->transport_epoch==s->epoch&&o->profile==s->profile&&
           o->mode>=1&&o->mode<=2&&o->bank<=1&&o->total==s->total;
}
static uint16_t flags(const atlas_office_wire_observed *o){return (uint16_t)(o->mode+4u*o->bank);}
static int matching(const atlas_office_wire *s,const atlas_office_wire_observed *o){
    return o->version==s->version&&o->session==s->session&&o->freeze_epoch==s->freeze_epoch&&flags(o)==s->flags;
}
static int ready(const atlas_office_wire *s,const atlas_office_wire_observed *o,uint32_t off,size_t count){
    return matching(s,o)&&o->scope==AOW_CAPTURE&&o->marker==1&&o->frozen==1&&o->exclusive==1&&
           o->scrubbed==0&&o->offset==off&&o->count==count;
}
static int released(const atlas_office_wire *s,const atlas_office_wire_observed *o,uint8_t scope){
    return matching(s,o)&&o->scope==scope&&o->marker==0&&o->frozen==0&&o->scrubbed==1&&
           o->offset==s->total&&!o->count&&
           (scope==AOW_DRAINING?o->exclusive<=1:o->exclusive==(scope==AOW_RELEASE));
}
static void retire(atlas_office_wire *s){
    if(s->ingest)atlas_office_ingest_close(s->ingest);
    s->ingest=NULL;s->received=0;s->version=0;s->session=0;s->freeze_epoch=0;s->flags=0;
    OPENSSL_cleanse(&s->sealed,sizeof s->sealed);
}
void atlas_office_wire_revoke(atlas_office_wire *s){if(s){retire(s);s->phase=AOW_REVOKED;}}
void atlas_office_wire_close(atlas_office_wire *s){if(s){atlas_office_wire_revoke(s);OPENSSL_cleanse(s,sizeof *s);free(s);}}
int atlas_office_wire_phase_get(const atlas_office_wire *s){return s?s->phase:AOW_REVOKED;}
uint16_t atlas_office_wire_open(const atlas_fwr_ingress *g,const atlas_fwr_receipt *r,
    uint32_t epoch,uint8_t profile,const uint8_t rom[32],const atlas_office_wire_provider *provider,atlas_office_wire **out){
    if(!out||*out||!provider||!provider->observe||!epoch||!rom)return FWR_INPUT;
    if(!total_for(profile))return FWR_INVALID_REQUEST;
    if(zero(rom,32))return FWR_BAD_DIGEST;
    atlas_doc_capture *test=NULL;uint16_t c=atlas_doc_capture_open(g,r,&test);
    if(c!=FWR_OK)return c;
    atlas_doc_capture_close(test);
    atlas_office_wire *s=calloc(1,sizeof *s);if(!s)return FWR_ALLOC;
    s->ingress=*g;s->receipt=*r;s->epoch=epoch;s->profile=profile;s->total=total_for(profile);
    s->provider=*provider;memcpy(s->rom,rom,32);*out=s;return FWR_OK;
}
static void reply(const atlas_office_wire *s,uint8_t op,uint8_t *out){
    memset(out,0,124);memcpy(out,"ADR1",4);out[4]=2;out[5]=op;
    w64(out+8,s->ingress.boot);w32(out+16,s->epoch);w16(out+20,s->ingress.owner);
    out[22]=(uint8_t)s->phase;out[23]=s->flags;
    w32(out+24,s->version);w32(out+28,s->received);w32(out+32,s->total);
    w64(out+36,s->receipt.generation);w32(out+44,s->receipt.sectors);
    if(s->phase>=AOW_SEALED){
        memcpy(out+48,s->sealed.seal.digest,32);out[85]=s->sealed.kind;out[86]=(uint8_t)s->sealed.seal.length;
    }
    w16(out+80,s->session);w16(out+82,s->freeze_epoch);out[84]=s->profile;w32(out+120,crc32(out,120));
}
int atlas_office_wire_exchange(atlas_office_wire *s,const void *input,size_t n,void *output,size_t capacity){
    if(!s||s->busy||s->phase==AOW_REVOKED)return -1;
    if(!input||!output||n!=564||capacity<124){atlas_office_wire_revoke(s);return -1;}
    s->busy=1;uint8_t in[564],out[124];memcpy(in,input,sizeof in);
    atlas_office_wire_observed o;
    uint8_t op=in[5];uint16_t f=u16(in+6),total=u16(in+22),id=u16(in+32),freeze=u16(in+34);
    uint32_t v=u32(in+24),off=u32(in+28);
    if(memcmp(in,"ADC1",4)||in[4]!=2||u32(in+560)!=crc32(in,560)||
       u64(in+8)!=s->ingress.boot||u32(in+16)!=s->epoch||u16(in+20)!=s->ingress.owner||
       total!=s->total||in[36]!=s->profile||!zero(in+37,11)||!v||!id||id>32767||!freeze||freeze>32767||
       !observe(s,&o))goto fail;
    if(op==1){
        if(s->phase==AOW_EMPTY){
            if(off||v<=s->high_version||id<=s->high_session||freeze<=s->high_freeze||f!=flags(&o))goto fail;
            s->version=v;s->session=id;s->freeze_epoch=freeze;s->flags=(uint8_t)f;
            s->high_version=v;s->high_session=id;s->high_freeze=freeze;
            if(atlas_office_ingest_open(&s->ingress,&s->receipt,s->profile,&s->ingest)!=FWR_OK)goto fail;
        }else if(s->phase!=AOW_RECEIVE||v!=s->version||id!=s->session||freeze!=s->freeze_epoch||f!=s->flags)goto fail;
        if(off!=s->received||off>=s->total)goto fail;
        size_t k=s->total-off;if(k>512)k=512;
        if(!ready(s,&o,off,k)||!zero(in+48+k,512-k))goto fail;
        if(atlas_office_ingest_append(s->ingest,&s->ingress,&s->receipt,off,in+48,k)!=FWR_OK)goto fail;
        s->received+=(uint32_t)k;s->phase=AOW_RECEIVE;
        if(s->received==s->total){
            s->sealed=atlas_office_ingest_seal(s->ingest,&s->ingress,&s->receipt);
            if(s->sealed.code!=FWR_OK||!s->sealed.seal.length||s->sealed.seal.length>62)goto fail;
            s->phase=AOW_SEALED;
        }
        if(!observe(s,&o)||!ready(s,&o,off,k))goto fail;
    }else if(op==2){
        if(s->phase!=AOW_SEALED||v!=s->version||id!=s->session||freeze!=s->freeze_epoch||
           f!=s->flags||off!=s->total||!zero(in+48,512)||!released(s,&o,AOW_RELEASE))goto fail;
        if(!observe(s,&o)||!released(s,&o,AOW_RELEASE))goto fail;
        s->phase=AOW_RELEASE_REPLY;
    }else goto fail;
    reply(s,op,out);memcpy(output,out,sizeof out);
    OPENSSL_cleanse(in,sizeof in);OPENSSL_cleanse(out,sizeof out);s->busy=0;return 0;
fail:
    OPENSSL_cleanse(in,sizeof in);OPENSSL_cleanse(out,sizeof out);atlas_office_wire_revoke(s);s->busy=0;return -1;
}
uint16_t atlas_office_wire_take(atlas_office_wire *s,atlas_office_wire_result *out){
    if(!s||!out)return FWR_INPUT;
    if(s->phase==AOW_REVOKED)return FWR_STALE_GRANT;
    if(s->busy)return FWR_BUSY;
    if(s->phase!=AOW_RELEASE_REPLY)return FWR_INCOMPLETE;
    s->busy=1;atlas_office_wire_observed o;atlas_office_wire_result result={0};
    if(!observe(s,&o))goto fail;
    if(released(s,&o,AOW_RELEASE)||released(s,&o,AOW_DRAINING)){s->busy=0;return FWR_INCOMPLETE;}
    if(!released(s,&o,AOW_DELIVERED)||!observe(s,&o)||!released(s,&o,AOW_DELIVERED))goto fail;
    result.version=s->version;result.session=s->session;result.freeze_epoch=s->freeze_epoch;
    result.kind=s->sealed.kind;result.length=(uint8_t)s->sealed.seal.length;
    memcpy(result.digest,s->sealed.seal.digest,32);
    if(atlas_office_ingest_read(s->ingest,&s->ingress,&s->receipt,s->sealed.seal.snapshot,0,result.data,result.length)!=FWR_OK||
       atlas_office_ingest_release(s->ingest,&s->ingress,&s->receipt,s->sealed.seal.snapshot)!=FWR_OK)goto fail;
    *out=result;OPENSSL_cleanse(&result,sizeof result);retire(s);s->phase=AOW_EMPTY;s->busy=0;return FWR_OK;
fail:
    OPENSSL_cleanse(&result,sizeof result);atlas_office_wire_revoke(s);s->busy=0;return FWR_STALE_GRANT;
}
