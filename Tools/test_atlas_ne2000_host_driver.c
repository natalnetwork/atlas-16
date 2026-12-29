// Mock relative register exchange only; no MMIO or live Ethernet.
#include "atlas_ne2000_host_driver.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define EQ(a,b) do { assert((a)==(b)); checks++; } while(0)
static unsigned checks;
static const uint32_t reqgold[6]={0x12345678u,0xdefd9abcu,0x56789abcu,0x21001234u,0xa9876543u,0x005fedcbu};
static const uint32_t rspgold[6]={0x7ab6fbbeu,0xf7ecd5e7u,0xb3c4d5e6u,0x080091a2u,0x4c3b2a19u,0x02ff6e5du};
static const uint32_t keygold[7]={0xab33bc43u,0x89119a22u,0xd5e6f780u,0x91a2b3c4u,0xb2a19080u,0xf6e5d4c3u,0x00000007u};
static const uint32_t admingold[13]={0x77889900u,0x33445566u,0x00aabbccu,0x44332211u,0x95fc0ea5u,0xbf59d75bu,0xcef11e01u,0x46688aacu,0x9bde0224u,0x8acf1357u,0x86420246u,0x97530ecau,0x00001fdbu};
static const atlas_ne_packet_request request={.data=0x12345678,.index=0x9abc,.op=13,.token=UINT64_C(0x0123456789abcdef),.session=UINT64_C(0xfedcba9876543210),.lane=5};
typedef struct { bool write; uint8_t offset; uint32_t word; atlas_ne_bus_result result; } operation;
typedef struct { operation ops[64]; unsigned n,p; } fixture;
static void add(fixture*f,bool w,uint8_t o,uint32_t x,atlas_ne_bus_result r){assert(f->n<64);f->ops[f->n++]=(operation){w,o,x,r};}
static void wr(fixture*f,uint8_t o,uint32_t x){add(f,true,o,x,ATLAS_NE_BUS_OK);}
static void rd(fixture*f,uint8_t o,uint32_t x){add(f,false,o,x,ATLAS_NE_BUS_OK);}
static atlas_ne_bus_result exchange(void*ctx,bool write,uint8_t offset,uint32_t wdata,uint32_t*rdata){
    fixture*f=ctx;assert(f->p<f->n);operation*a=&f->ops[f->p++];EQ(write,a->write);EQ(offset,a->offset);
    if(write)EQ(wdata,a->word);else if(a->result==ATLAS_NE_BUS_OK)*rdata=a->word;
    return a->result;
}
static atlas_ne_bus bus(fixture*f){return(atlas_ne_bus){.context=f,.exchange=exchange};}
static void end(fixture*f){EQ(f->n,f->p);memset(f,0,sizeof(*f));}
static void packet_capture(fixture*f,uint32_t status,const uint32_t*req,const uint32_t*rsp){
    wr(f,0,3);rd(f,0x20,status);
    for(unsigned i=0;i<6;i++)rd(f,(uint8_t)(0x21+i),req[i]);
    for(unsigned i=0;i<6;i++)rd(f,(uint8_t)(0x27+i),rsp[i]);
}
static void stage(fixture*f,uint32_t begin,const uint32_t*words,unsigned n,uint32_t commit,atlas_ne_bus_result final){
    wr(f,0,begin);for(unsigned i=0;i<n;i++)wr(f,(uint8_t)(0x10+i),words[i]);add(f,true,0,commit,final);
}
static void admin_capture(fixture*f,uint32_t status){
    wr(f,0,1);rd(f,0x20,0x55);rd(f,0x21,0);rd(f,0x22,9);rd(f,0x23,0);
    rd(f,0x24,0x9abcdef0u);rd(f,0x25,0x12345678u);rd(f,0x26,status);
    for(unsigned i=0;i<7;i++)rd(f,(uint8_t)(0x27+i),keygold[i]);
    for(unsigned i=0;i<13;i++)rd(f,(uint8_t)(0x2e + i),admingold[i]);
}
static uint64_t rng=UINT64_C(0xa197b3228f53e1e9);
static uint64_t randomword(void){rng^=rng<<13;rng^=rng>>7;rng^=rng<<17;return rng;}
int main(void){
    uint32_t words[6]={0};atlas_ne_packet_request out;atlas_ne_packet_response rsp;
    EQ(atlas_ne_packet_encode(&request,words),ATLAS_NE_OK);EQ(memcmp(words,reqgold,sizeof(words)),0);
    EQ(atlas_ne_packet_decode(words,&out),ATLAS_NE_OK);EQ(out.data,request.data);EQ(out.index,request.index);EQ(out.op,request.op);EQ(out.token,request.token);EQ(out.session,request.session);EQ(out.lane,request.lane);
    EQ(atlas_ne_packet_response_decode(rspgold,&rsp),ATLAS_NE_OK);EQ(rsp.data,0xdeadbeefu);EQ(rsp.result,2);EQ(rsp.accepted,true);EQ(rsp.index,request.index);EQ(rsp.op,request.op);EQ(rsp.token,request.token);EQ(rsp.session,request.session);EQ(rsp.lane,request.lane);
    for(unsigned i=0;i<1000;i++){
        atlas_ne_packet_request r={.data=(uint32_t)randomword(),.index=(uint16_t)randomword(),.op=(uint8_t)(randomword()&15),.token=randomword(),.session=randomword(),.lane=(uint8_t)(randomword()&7)};
        EQ(atlas_ne_packet_encode(&r,words),ATLAS_NE_OK);EQ(atlas_ne_packet_decode(words,&out),ATLAS_NE_OK);
        EQ(out.data,r.data);EQ(out.index,r.index);EQ(out.op,r.op);EQ(out.token,r.token);EQ(out.session,r.session);EQ(out.lane,r.lane);
    }
    words[5]|=0x80000000u;EQ(atlas_ne_packet_decode(words,&out),ATLAS_NE_INVALID);
    atlas_ne_packet_request invalid=request;invalid.op=16;EQ(atlas_ne_packet_encode(&invalid,words),ATLAS_NE_INVALID);
    fixture f={0};atlas_ne_bus b=bus(&f);
    rd(&f,0,0x4e4f3031u);EQ(atlas_ne_probe(&b,false),ATLAS_NE_OK);end(&f);
    rd(&f,0,0);EQ(atlas_ne_probe(&b,false),ATLAS_NE_INVALID);end(&f);
    stage(&f,1,reqgold,6,2,ATLAS_NE_BUS_OK);EQ(atlas_ne_packet_submit(&b,&request),ATLAS_NE_OK);end(&f);
    stage(&f,1,reqgold,6,2,ATLAS_NE_BUS_REFUSED);EQ(atlas_ne_packet_submit(&b,&request),ATLAS_NE_REFUSED);end(&f);
    stage(&f,1,reqgold,6,2,ATLAS_NE_BUS_UNCERTAIN);EQ(atlas_ne_packet_submit(&b,&request),ATLAS_NE_UNCERTAIN);end(&f);
    wr(&f,0,1);wr(&f,0x10,reqgold[0]);add(&f,true,0x11,reqgold[1],ATLAS_NE_BUS_UNCERTAIN);
    EQ(atlas_ne_packet_submit(&b,&request),ATLAS_NE_UNCERTAIN);end(&f);
    atlas_ne_packet_view view={0};
    packet_capture(&f,2u|8u|16u,reqgold,rspgold);EQ(atlas_ne_packet_capture(&b,&view),ATLAS_NE_OK);end(&f);
    EQ(view.state,2);EQ(view.has_request,true);EQ(view.response_valid,true);EQ(view.request.token,request.token);
    EQ(view.response.data,0xdeadbeefu);packet_capture(&f,2u|8u|16u,reqgold,rspgold);stage(&f,4,reqgold,6,5,ATLAS_NE_BUS_OK);EQ(atlas_ne_packet_ack(&b,&view),ATLAS_NE_OK);end(&f);
    packet_capture(&f,2u|8u|16u,reqgold,rspgold);stage(&f,4,reqgold,6,5,ATLAS_NE_BUS_REFUSED);EQ(atlas_ne_packet_ack(&b,&view),ATLAS_NE_REFUSED);end(&f);
    packet_capture(&f,2u|8u|16u,reqgold,rspgold);stage(&f,4,reqgold,6,5,ATLAS_NE_BUS_UNCERTAIN);EQ(atlas_ne_packet_ack(&b,&view),ATLAS_NE_UNCERTAIN);end(&f);
    // Stale/malformed reply cannot be acknowledged or overwrite last view.
    atlas_ne_packet_view prior=view;uint32_t bad[6];memcpy(bad,rspgold,sizeof(bad));bad[4]^=1;
    packet_capture(&f,2u|8u|16u,reqgold,bad);EQ(atlas_ne_packet_capture(&b,&view),ATLAS_NE_INVALID);end(&f);EQ(view.response.token,prior.response.token);
    wr(&f,0,3);add(&f,false,0x20,0,ATLAS_NE_BUS_UNCERTAIN);
    EQ(atlas_ne_packet_capture(&b,&view),ATLAS_NE_UNCERTAIN);end(&f);
    packet_capture(&f,1u|8u|16u,reqgold,rspgold);
    EQ(atlas_ne_packet_capture(&b,&view),ATLAS_NE_INVALID);end(&f);
    view.response.data^=1;packet_capture(&f,2u|8u|16u,reqgold,rspgold);
    EQ(atlas_ne_packet_ack(&b,&view),ATLAS_NE_INVALID);end(&f);view=prior;
    view.state=4;EQ(atlas_ne_packet_ack(&b,&view),ATLAS_NE_INVALID);end(&f);
    wr(&f,0,7);EQ(atlas_ne_packet_recover_local(&b),ATLAS_NE_OK);end(&f);
    // Admin wire fields are independently packed, high padding rejected.
    atlas_ne_admin_key key;atlas_ne_admin_reply reply;
    EQ(atlas_ne_admin_key_decode(keygold,&key),ATLAS_NE_OK);
    EQ(key.op,3);EQ(key.argument,UINT64_C(0x1122334455667788));EQ(key.id,UINT64_C(0x123456789abcdef0));EQ(key.epoch,UINT64_C(0xfedcba9876543210));
    EQ(atlas_ne_admin_reply_decode(admingold,&reply),ATLAS_NE_OK);
    EQ(reply.key.id,key.id);EQ(reply.next_epoch,UINT64_C(0xf00dfacebadcafe0));EQ(reply.result,2);EQ(reply.status,0xa5);EQ(reply.session,UINT64_C(0x4433221100aabbcc));EQ(reply.ticket,UINT64_C(0x3344556677889900));
    rd(&f,0,0x4e413031u);EQ(atlas_ne_probe(&b,true),ATLAS_NE_OK);end(&f);
    uint32_t offer[7]={0x76543210u,0xfedcba98u,0x55667788u,0x11223344u,0x9abcdef0u,0x12345678u,3};
    stage(&f,2,offer,7,4,ATLAS_NE_BUS_OK);EQ(atlas_ne_admin_offer(&b,key.epoch,key.argument,key.id,key.op),ATLAS_NE_OK);end(&f);
    stage(&f,2,offer,7,4,ATLAS_NE_BUS_UNCERTAIN);EQ(atlas_ne_admin_offer(&b,key.epoch,key.argument,key.id,key.op),ATLAS_NE_UNCERTAIN);end(&f);
    atlas_ne_admin_view av={0};admin_capture(&f,3u|8u);
    EQ(atlas_ne_admin_capture(&b,&av),ATLAS_NE_OK);end(&f);EQ(av.lifetime,0x55);EQ(av.generation,9);EQ(av.last_id,key.id);EQ(av.state,3);EQ(av.response_valid,true);
    admin_capture(&f,3u|8u);stage(&f,3,keygold,7,4,ATLAS_NE_BUS_OK);EQ(atlas_ne_admin_retire(&b,&av),ATLAS_NE_OK);end(&f);
    av.generation--;admin_capture(&f,3u|8u);EQ(atlas_ne_admin_retire(&b,&av),ATLAS_NE_INVALID);end(&f);av.generation++;
    admin_capture(&f,2u|8u);EQ(atlas_ne_admin_capture(&b,&av),ATLAS_NE_INVALID);end(&f);
    av.ingress_locked=true;EQ(atlas_ne_admin_retire(&b,&av),ATLAS_NE_INVALID);end(&f);
    printf("PASS NE2000 protected host wire/relative driver %u checks, no live I/O\n",checks);
    return 0;
}
