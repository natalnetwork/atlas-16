#include "atlas_office_open_wire.h"
#include <openssl/crypto.h>
#include <stdlib.h>
#include <string.h>

enum { OPEN_CHUNK=60,OPEN_REQUEST=564,OPEN_REPLY=124 };
struct atlas_office_open_wire {
    atlas_fwr_ingress ingress;
    atlas_fwr_receipt receipt;
    atlas_office_open_provider provider;
    uint8_t rom[32],profile,flags,mode,old_bank;
    uint32_t epoch,version,sent,crc;
    uint16_t session,freeze,total;
    enum atlas_office_open_phase phase;
    atlas_app_restore_result candidate;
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
static int same_receipt(const atlas_fwr_receipt *a,const atlas_fwr_receipt *b){
    return a->generation==b->generation&&a->sectors==b->sectors&&!memcmp(a->image_name,b->image_name,sizeof a->image_name)&&!CRYPTO_memcmp(a->digest,b->digest,32);
}
static uint16_t total_for(uint8_t p){switch(p){case AOI_SHEET01:return 260;case AOI_DB01:return 286;case AOI_DB02:return 298;default:return 0;}}
static int observe(atlas_office_open_wire *s,atlas_office_open_observed *o){
    memset(o,0,sizeof *o);
    if(s->provider.observe(s->provider.context,o))return 0;
    return o->ingress.boot==s->ingress.boot&&o->ingress.lease==s->ingress.lease&&o->ingress.owner==s->ingress.owner&&
           same_receipt(&o->receipt,&s->receipt)&&!CRYPTO_memcmp(o->rom,s->rom,32)&&o->transport_epoch==s->epoch&&
           o->profile==s->profile&&o->mode>=1&&o->mode<=2&&o->old_bank<=1&&o->current_bank<=1&&o->total==s->total;
}
static int matching(const atlas_office_open_wire *s,const atlas_office_open_observed *o){
    return o->version==s->version&&o->session==s->session&&o->freeze_epoch==s->freeze&&o->mode==s->mode&&o->old_bank==s->old_bank;
}
static int chunk(const atlas_office_open_wire *s,const atlas_office_open_observed *o,uint32_t off,size_t n){
    return matching(s,o)&&o->scope==AOO_CHUNK&&o->current_bank==s->old_bank&&o->exclusive==1&&o->receiving==1&&
           !o->scrubbed&&!o->crc_verified&&!o->candidate_crc&&o->offset==off&&o->count==n;
}
static int commit(const atlas_office_open_wire *s,const atlas_office_open_observed *o){
    return matching(s,o)&&o->scope==AOO_COMMIT&&o->current_bank==s->old_bank&&o->exclusive==1&&o->receiving==1&&
           !o->scrubbed&&o->crc_verified==1&&o->candidate_crc==s->crc&&o->offset==s->total&&!o->count;
}
static int pending(const atlas_office_open_wire *s,const atlas_office_open_observed *o){
    return matching(s,o)&&o->scope==AOO_DRAINING&&o->exclusive==1&&o->crc_verified==1&&o->candidate_crc==s->crc&&
           o->offset==s->total&&!o->count&&o->receiving<=1&&o->scrubbed<=1&&(!o->scrubbed||!o->receiving);
}
static int delivered(const atlas_office_open_wire *s,const atlas_office_open_observed *o){
    return matching(s,o)&&o->scope==AOO_DELIVERED&&o->current_bank==(uint8_t)(1u-s->old_bank)&&!o->exclusive&&!o->receiving&&
           o->scrubbed==1&&o->crc_verified==1&&o->candidate_crc==s->crc&&o->offset==s->total&&!o->count;
}
void atlas_office_open_wire_revoke(atlas_office_open_wire *s){if(s){OPENSSL_cleanse(&s->candidate,sizeof s->candidate);s->phase=AOO_REVOKED;}}
void atlas_office_open_wire_close(atlas_office_open_wire *s){if(s){atlas_office_open_wire_revoke(s);OPENSSL_cleanse(s,sizeof *s);free(s);}}
int atlas_office_open_wire_phase_get(const atlas_office_open_wire *s){return s?s->phase:AOO_REVOKED;}
uint16_t atlas_office_open_wire_prepare(const atlas_fwr_ingress *g,const atlas_fwr_receipt *r,uint32_t epoch,
    uint8_t profile,const uint8_t rom[32],const void *image,size_t image_size,const void *payload,size_t payload_size,
    const atlas_office_open_provider *provider,atlas_office_open_wire **out){
    if(!out||*out||!provider||!provider->observe||!epoch||!rom||!image||!payload)return FWR_INPUT;
    uint16_t total=total_for(profile);if(!total)return FWR_INVALID_REQUEST;
    if(zero(rom,32))return FWR_BAD_DIGEST;
    atlas_doc_capture *proof=NULL;uint16_t c=atlas_doc_capture_open(g,r,&proof);if(c!=FWR_OK)return c;atlas_doc_capture_close(proof);
    atlas_app_restore_result candidate=atlas_app_state_decode(image,image_size,payload,payload_size);
    uint8_t kind=profile==AOI_SHEET01?AASC_SHEET:AASC_DATABASE;
    if(candidate.status!=AASC_OK||candidate.kind!=kind||candidate.length!=total||!zero(candidate.data,140)){
        OPENSSL_cleanse(&candidate,sizeof candidate);return FWR_INVALID_REQUEST;
    }
    atlas_office_open_wire *s=calloc(1,sizeof *s);if(!s){OPENSSL_cleanse(&candidate,sizeof candidate);return FWR_ALLOC;}
    s->ingress=*g;s->receipt=*r;s->epoch=epoch;s->profile=profile;s->total=total;s->provider=*provider;
    memcpy(s->rom,rom,32);s->candidate=candidate;s->crc=crc32(candidate.data,total);OPENSSL_cleanse(&candidate,sizeof candidate);
    *out=s;return FWR_OK;
}
static void reply(const atlas_office_open_wire *s,uint8_t op,uint32_t off,unsigned n,uint8_t out[OPEN_REPLY]){
    memset(out,0,OPEN_REPLY);memcpy(out,"ADR1",4);out[4]=3;out[5]=op;
    w64(out+8,s->ingress.boot);w32(out+16,s->epoch);w16(out+20,s->ingress.owner);out[22]=(uint8_t)s->phase;out[23]=s->flags;
    w32(out+24,s->version);w32(out+28,s->sent);w32(out+32,s->total);w64(out+36,s->receipt.generation);w32(out+44,s->receipt.sectors);
    w16(out+48,s->session);w16(out+50,s->freeze);out[52]=s->profile;out[53]=(uint8_t)n;w32(out+56,s->crc);
    if(n)memcpy(out+60,s->candidate.data+off,n);
    w32(out+120,crc32(out,120));
}
int atlas_office_open_wire_exchange(atlas_office_open_wire *s,const void *input,size_t n,void *output,size_t cap){
    if(!s||s->busy||s->phase==AOO_REVOKED||s->phase==AOO_CONSUMED)return -1;
    if(!input||!output||n!=OPEN_REQUEST||cap<OPEN_REPLY){atlas_office_open_wire_revoke(s);return -1;}
    s->busy=1;uint8_t in[OPEN_REQUEST],out[OPEN_REPLY];memcpy(in,input,sizeof in);
    atlas_office_open_observed o;uint8_t op=in[5];uint16_t f=u16(in+6),total=u16(in+22),session=u16(in+32),freeze=u16(in+34);
    uint32_t v=u32(in+24),off=u32(in+28),candidate_crc=u32(in+40);unsigned k=0;
    if(memcmp(in,"ADC1",4)||in[4]!=3||u32(in+560)!=crc32(in,560)||u64(in+8)!=s->ingress.boot||u32(in+16)!=s->epoch||
       u16(in+20)!=s->ingress.owner||total!=s->total||in[36]!=s->profile||!zero(in+37,3)||!zero(in+44,516)||
       !v||!session||session>32767||!freeze||freeze>32767||!observe(s,&o))goto fail;
    if(op==1){
        if(candidate_crc)goto fail;
        if(s->phase==AOO_EMPTY){
            if(off||f!=o.mode+4u*o.old_bank)goto fail;
            s->version=v;s->session=session;s->freeze=freeze;s->flags=(uint8_t)f;s->mode=o.mode;s->old_bank=o.old_bank;
        }else if(s->phase!=AOO_SEND||v!=s->version||session!=s->session||freeze!=s->freeze||f!=s->flags)goto fail;
        if(off!=s->sent||off>=s->total)goto fail;
        k=s->total-off;if(k>OPEN_CHUNK)k=OPEN_CHUNK;
        if(!chunk(s,&o,off,k)||!observe(s,&o)||!chunk(s,&o,off,k))goto fail;
        s->sent+=k;s->phase=s->sent==s->total?AOO_COMPLETE:AOO_SEND;
    }else if(op==2){
        if(s->phase!=AOO_COMPLETE||v!=s->version||session!=s->session||freeze!=s->freeze||f!=s->flags||off!=s->total||
           candidate_crc!=s->crc||!commit(s,&o)||!observe(s,&o)||!commit(s,&o))goto fail;
        s->phase=AOO_COMMIT_REPLY;
    }else goto fail;
    reply(s,op,off,k,out);memcpy(output,out,sizeof out);OPENSSL_cleanse(in,sizeof in);OPENSSL_cleanse(out,sizeof out);s->busy=0;return 0;
fail:
    OPENSSL_cleanse(in,sizeof in);OPENSSL_cleanse(out,sizeof out);atlas_office_open_wire_revoke(s);s->busy=0;return -1;
}
uint16_t atlas_office_open_wire_take(atlas_office_open_wire *s,atlas_office_open_result *out){
    if(!s||!out)return FWR_INPUT;
    if(s->phase==AOO_REVOKED)return FWR_STALE_GRANT;
    if(s->busy)return FWR_BUSY;
    if(s->phase!=AOO_COMMIT_REPLY)return FWR_INCOMPLETE;
    s->busy=1;atlas_office_open_observed o;
    if(!observe(s,&o))goto fail;
    if(commit(s,&o)||pending(s,&o)){s->busy=0;return FWR_INCOMPLETE;}
    if(!delivered(s,&o)||!observe(s,&o)||!delivered(s,&o))goto fail;
    atlas_office_open_result r={0};r.version=s->version;r.candidate_crc=s->crc;r.session=s->session;r.freeze_epoch=s->freeze;
    r.length=s->total;r.kind=s->candidate.kind;r.old_bank=s->old_bank;r.current_bank=(uint8_t)(1u-s->old_bank);
    *out=r;OPENSSL_cleanse(&s->candidate,sizeof s->candidate);s->phase=AOO_CONSUMED;/* consumed; never reissue candidate */
    s->sent=s->total;s->busy=0;return FWR_OK;
fail:
    atlas_office_open_wire_revoke(s);s->busy=0;return FWR_STALE_GRANT;
}
