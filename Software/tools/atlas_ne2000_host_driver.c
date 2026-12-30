#include "atlas_ne2000_host_driver.h"
#include <stddef.h>
#include <string.h>

/* Bit numbers are little-endian across explicit uint32_t words.
 * No compiler bitfields, host byte-order or shift-by-width dependence. */
/* All callers supply fields of 1..64 bits entirely within a typed
 * ordinary RAM word array. A field spans at most three words. Read
 * or write a following word only if the field actually crosses into
 * it. Mask off bits beyond the declared width. All 64-bit shifts
 * are strictly below 64 (the third word is conditional). No widened
 * unaligned loads, MMIO, compiler bitfields or host byte order. */
static inline void put_bits(uint32_t *words,unsigned offset,unsigned width,uint64_t value){
    unsigned word=offset/32, shift=offset%32, first=32-shift;
    if(width<64)value&=(UINT64_C(1)<<width)-1;
    words[word]|=(uint32_t)(value<<shift);
    if(width>first)words[word+1]|=(uint32_t)(value>>first);
    if(width>first+32)words[word+2]|=(uint32_t)(value>>(first+32));
}
static inline uint64_t get_bits(const uint32_t *words,unsigned offset,unsigned width){
    unsigned word=offset/32, shift=offset%32, first=32-shift;
    uint64_t value=words[word]>>shift;
    if(width>first)value|=(uint64_t)words[word+1]<<first;
    if(width>first+32)value|=(uint64_t)words[word+2]<<(first+32);
    if(width<64)value&=(UINT64_C(1)<<width)-1;
    return value;
}
static bool all_zero(const uint32_t *words,unsigned n){
    for(unsigned i=0;i<n;i++)if(words[i])return false;
    return true;
}
atlas_ne_result atlas_ne_packet_encode(const atlas_ne_packet_request*r,uint32_t w[6]){
    if(!r||!w||r->op>15||r->lane>7)return ATLAS_NE_INVALID;
    memset(w,0,6*sizeof(*w));put_bits(w,0,32,r->data);put_bits(w,32,16,r->index);
    put_bits(w,48,4,r->op);put_bits(w,52,64,r->token);put_bits(w,116,64,r->session);put_bits(w,180,3,r->lane);
    return ATLAS_NE_OK;
}
atlas_ne_result atlas_ne_packet_decode(const uint32_t w[6],atlas_ne_packet_request*r){
    if(!w||!r||w[5]>>23)return ATLAS_NE_INVALID;
    *r=(atlas_ne_packet_request){.data=(uint32_t)get_bits(w,0,32),.index=(uint16_t)get_bits(w,32,16),
        .op=(uint8_t)get_bits(w,48,4),.token=get_bits(w,52,64),.session=get_bits(w,116,64),.lane=(uint8_t)get_bits(w,180,3)};
    return ATLAS_NE_OK;
}
atlas_ne_result atlas_ne_packet_response_decode(const uint32_t w[6],atlas_ne_packet_response*r){
    if(!w||!r||w[5]>>26)return ATLAS_NE_INVALID;
    *r=(atlas_ne_packet_response){.result=(uint8_t)get_bits(w,0,2),.data=(uint32_t)get_bits(w,2,32),
       .accepted=!!get_bits(w,34,1),.index=(uint16_t)get_bits(w,35,16),.op=(uint8_t)get_bits(w,51,4),
       .token=get_bits(w,55,64),.session=get_bits(w,119,64),.lane=(uint8_t)get_bits(w,183,3)};
    return ATLAS_NE_OK;
}
static bool packet_echo(const atlas_ne_packet_request*q,const atlas_ne_packet_response*r){
    return q->lane==r->lane&&q->session==r->session&&q->token==r->token&&q->op==r->op&&q->index==r->index;
}
atlas_ne_result atlas_ne_admin_key_decode(const uint32_t w[7],atlas_ne_admin_key*k){
    if(!w||!k||w[6]>>3)return ATLAS_NE_INVALID;
    *k=(atlas_ne_admin_key){.op=(uint8_t)get_bits(w,0,3),.argument=get_bits(w,3,64),
        .id=get_bits(w,67,64),.epoch=get_bits(w,131,64)};
    return ATLAS_NE_OK;
}
atlas_ne_result atlas_ne_admin_reply_decode(const uint32_t w[13],atlas_ne_admin_reply*r){
    if(!w||!r||w[12]>>13||get_bits(w,136,2)==3)return ATLAS_NE_INVALID;
    *r=(atlas_ne_admin_reply){.ticket=get_bits(w,0,64),.session=get_bits(w,64,64),
        .status=(uint8_t)get_bits(w,128,8),.result=(uint8_t)get_bits(w,136,2),.next_epoch=get_bits(w,141,64),
        .key={.op=(uint8_t)get_bits(w,138,3),.argument=get_bits(w,205,64),.id=get_bits(w,269,64),.epoch=get_bits(w,333,64)}};
    return ATLAS_NE_OK;
}
static bool admin_echo(const atlas_ne_admin_key*a,const atlas_ne_admin_key*b){
    return a->epoch==b->epoch&&a->id==b->id&&a->argument==b->argument&&a->op==b->op;
}
static atlas_ne_result access(const atlas_ne_bus*b,bool write,uint8_t offset,uint32_t data,uint32_t*out){
    if(!b||!b->exchange||(!write&&!out))return ATLAS_NE_INVALID;
    uint32_t word=0;
    atlas_ne_bus_result bus=b->exchange(b->context,write,offset,data,&word);
    if(bus==ATLAS_NE_BUS_OK){if(!write)*out=word;return ATLAS_NE_OK;}
    if(bus==ATLAS_NE_BUS_REFUSED)return ATLAS_NE_REFUSED;
    return ATLAS_NE_UNCERTAIN;
}
static atlas_ne_result wr(const atlas_ne_bus*b,uint8_t offset,uint32_t data){return access(b,true,offset,data,NULL);}
static atlas_ne_result rd(const atlas_ne_bus*b,uint8_t offset,uint32_t*data){return access(b,false,offset,0,data);}
static atlas_ne_result read_words(const atlas_ne_bus*b,uint8_t offset,uint32_t*w,unsigned n){
    for(unsigned i=0;i<n;i++){atlas_ne_result r=rd(b,(uint8_t)(offset+i),&w[i]);if(r!=ATLAS_NE_OK)return r;}
    return ATLAS_NE_OK;
}
static atlas_ne_result stage(const atlas_ne_bus*b,uint32_t begin,const uint32_t*w,unsigned n,uint32_t commit){
    atlas_ne_result r=wr(b,0,begin);if(r!=ATLAS_NE_OK)return r;
    for(unsigned i=0;i<n;i++){r=wr(b,(uint8_t)(0x10+i),w[i]);if(r!=ATLAS_NE_OK)return r;}
    // No implicit retry, abort or second request after any non-OK result.
    return wr(b,0,commit);
}
atlas_ne_result atlas_ne_probe(const atlas_ne_bus*b,bool admin){
    uint32_t id;atlas_ne_result r=rd(b,0,&id);
    if(r!=ATLAS_NE_OK)return r;
    return id==(admin?UINT32_C(0x4e413031):UINT32_C(0x4e4f3031))?ATLAS_NE_OK:ATLAS_NE_INVALID;
}
atlas_ne_result atlas_ne_packet_submit(const atlas_ne_bus*b,const atlas_ne_packet_request*q){
    uint32_t w[6];if(!q||!q->session||atlas_ne_packet_encode(q,w)!=ATLAS_NE_OK)return ATLAS_NE_INVALID;
    return stage(b,1,w,6,2);
}
atlas_ne_result atlas_ne_packet_capture(const atlas_ne_bus*b,atlas_ne_packet_view*out){
    if(!out)return ATLAS_NE_INVALID;
    uint32_t s,req[6],rsp[6];atlas_ne_result r=wr(b,0,3);if(r!=ATLAS_NE_OK)return r;
    r=rd(b,0x20,&s);if(r!=ATLAS_NE_OK)return r;
    if((s>>5)||(s&7)>4)return ATLAS_NE_INVALID;
    // All reply words are read and their bus responses consumed,
    // including the padded high word, before any potential ACK.
    r=read_words(b,0x21,req,6);if(r!=ATLAS_NE_OK)return r;
    r=read_words(b,0x27,rsp,6);if(r!=ATLAS_NE_OK)return r;
    atlas_ne_packet_view v={.state=(uint8_t)(s&7),.response_valid=!!(s&8),.has_request=!!(s&16)};
    if((!v.has_request&&(v.state||v.response_valid||!all_zero(req,6)))||
        (v.state==2&&!v.response_valid)||(v.state==1&&v.response_valid)||(!v.response_valid&&!all_zero(rsp,6)))return ATLAS_NE_INVALID;
    if(atlas_ne_packet_decode(req,&v.request)!=ATLAS_NE_OK||atlas_ne_packet_response_decode(rsp,&v.response)!=ATLAS_NE_OK)return ATLAS_NE_INVALID;
    if(v.response_valid&&!packet_echo(&v.request,&v.response))return ATLAS_NE_INVALID;
    *out=v;return ATLAS_NE_OK;
}
atlas_ne_result atlas_ne_packet_ack(const atlas_ne_bus*b,const atlas_ne_packet_view*v){
    uint32_t w[6];
    if(!v||v->state!=2||!v->response_valid||!v->has_request||!packet_echo(&v->request,&v->response)||
       atlas_ne_packet_encode(&v->request,w)!=ATLAS_NE_OK)return ATLAS_NE_INVALID;
    // Re-observe the complete reply before consuming. A caller's stale or
    // altered view is not sufficient even when its request key matches.
    atlas_ne_packet_view fresh;atlas_ne_result r=atlas_ne_packet_capture(b,&fresh);
    if(r!=ATLAS_NE_OK)return r;
    if(fresh.state!=2||!fresh.has_request||!fresh.response_valid||
       !packet_echo(&v->request,&fresh.response)||fresh.request.data!=v->request.data||
       fresh.response.data!=v->response.data||fresh.response.result!=v->response.result||
       fresh.response.accepted!=v->response.accepted)return ATLAS_NE_INVALID;
    // Hardware checks exact current captured+live frame and read mask.
    return stage(b,4,w,6,5);
}
atlas_ne_result atlas_ne_packet_recover_local(const atlas_ne_bus*b){return wr(b,0,7);}
atlas_ne_result atlas_ne_admin_offer(const atlas_ne_bus*b,uint64_t epoch,uint64_t argument,uint64_t expected_last,uint8_t op){
    if(op>7||expected_last==UINT64_MAX)return ATLAS_NE_INVALID;
    // Offer differs from retained command: expected last ID then opcode.
    uint32_t w[7]={(uint32_t)epoch,(uint32_t)(epoch>>32),(uint32_t)argument,(uint32_t)(argument>>32),
                   (uint32_t)expected_last,(uint32_t)(expected_last>>32),op};
    return stage(b,2,w,7,4);
}
atlas_ne_result atlas_ne_admin_capture(const atlas_ne_bus*b,atlas_ne_admin_view*out){
    if(!out)return ATLAS_NE_INVALID;
    uint32_t w[27];atlas_ne_result r=wr(b,0,1);if(r!=ATLAS_NE_OK)return r;
    r=read_words(b,0x20,w,27);if(r!=ATLAS_NE_OK)return r;
    uint32_t s=w[6];if((s>>5)||(s&7)>4)return ATLAS_NE_INVALID;
    atlas_ne_admin_view v={.lifetime=get_bits(w,0,64),.generation=get_bits(w,64,64),.last_id=get_bits(w,128,64),
        .state=(uint8_t)(s&7),.response_valid=!!(s&8),.ingress_locked=!!(s&16)};
    if(!v.lifetime||!v.generation||(!v.last_id&&(v.state||v.response_valid||!all_zero(w+7,7)))||
        (v.state==3&&!v.response_valid)||((v.state==1||v.state==2||v.state==4)&&v.response_valid)||(!v.response_valid&&!all_zero(w+14,13)))return ATLAS_NE_INVALID;
    if(atlas_ne_admin_key_decode(w+7,&v.key)!=ATLAS_NE_OK||atlas_ne_admin_reply_decode(w+14,&v.response)!=ATLAS_NE_OK)return ATLAS_NE_INVALID;
    if(v.key.id!=v.last_id||(v.response_valid&&!admin_echo(&v.key,&v.response.key)))return ATLAS_NE_INVALID;
    *out=v;return ATLAS_NE_OK;
}
atlas_ne_result atlas_ne_admin_retire(const atlas_ne_bus*b,const atlas_ne_admin_view*v){
    if(!v||v->state!=3||!v->response_valid||v->ingress_locked||!v->key.id||v->key.id!=v->last_id||v->key.op>7||
       !admin_echo(&v->key,&v->response.key))return ATLAS_NE_INVALID;
    // A replacement must read its own generation and reconcile the
    // complete retained view before retirement. No implicit retry.
    atlas_ne_admin_view fresh;atlas_ne_result r=atlas_ne_admin_capture(b,&fresh);
    if(r!=ATLAS_NE_OK)return r;
    if(fresh.state!=3||!fresh.response_valid||fresh.ingress_locked||
       fresh.lifetime!=v->lifetime||fresh.generation!=v->generation||fresh.last_id!=v->last_id||
       !admin_echo(&fresh.key,&v->key)||fresh.response.ticket!=v->response.ticket||
       fresh.response.session!=v->response.session||fresh.response.result!=v->response.result||
       fresh.response.status!=v->response.status||fresh.response.next_epoch!=v->response.next_epoch)return ATLAS_NE_INVALID;
    uint32_t w[7]={0};put_bits(w,0,3,v->key.op);put_bits(w,3,64,v->key.argument);
    put_bits(w,67,64,v->key.id);put_bits(w,131,64,v->key.epoch);
    return stage(b,3,w,7,4);
}
