// Production typed C service across the actual authorized three-lane NIC.
// Test-only bounded provider via pipes, no MMIO, socket, or live I/O.
#include "atlas_ne2000_bulk_service.h"
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define C(x) do{assert(x);checks++;}while(0)
static unsigned checks,offers,peeks,takes,observes;
static bool revoke_after_offer,revoke_after_peek,wrong_offer;
static uint64_t fixture_lifetime;
static atlas_ne_bulk_reply wire_call(unsigned command,const atlas_ne_lease_id *id,const atlas_ne_bulk_request *q,unsigned *result){
    atlas_ne_lease_id z={0};atlas_ne_bulk_request zero={0};
    if(!id)id=&z;
    if(!q)q=&zero;
    printf("%x %x %" PRIx64 " %" PRIx64 " %" PRIx64 " %x %" PRIx64 " %x %x %x %x %x\n",
           command,(unsigned)q->lane,id->lifetime,id->lease,id->session,q->op,q->key,q->length,q->index,q->data,q->be,q->ok);
    fflush(stdout);
    atlas_ne_bulk_reply r={0};
    unsigned lane,op,len,index,be,ok,status,code,transport,local,desc,fault,release,complete,last,dlen;
    int n=scanf("%x %" SCNx64 " %" SCNx64 " %" SCNx64 " %x %x %" SCNx64 " %x %x %" SCNx32 " %x %x %x %x %x %x %x %x %x %x %x %" SCNx64 " %x",
        result,&r.id.lifetime,&r.id.lease,&r.id.session,&lane,&op,&r.key,&len,&index,&r.data,&be,&ok,&status,&code,&transport,&local,&desc,&fault,&release,&complete,&last,&r.descriptor_ticket,&dlen);
    C(n==23);C(*result<=2);C(lane<=2&&op<=7&&len<=2047&&index<=511&&be<=15&&ok<=1&&status<=3&&code<=15&&transport<=3&&local<=1&&desc<=1&&fault<=1&&release<=1&&complete<=1&&last<=1&&dlen<=2047);
    r.lane=(atlas_ne_bulk_lane)lane;r.op=(uint8_t)op;r.length=(uint16_t)len;r.index=(uint16_t)index;r.be=(uint8_t)be;r.ok=ok;r.status=(uint8_t)status;r.code=(uint8_t)code;r.transport=(uint8_t)transport;
    r.local_error=local;r.descriptor_valid=desc;r.word_fault=fault;r.release_ready=release;r.complete_ready=complete;r.last=last;r.descriptor_length=(uint16_t)dlen;return r;
}
static atlas_ne_bulk_reply ctl(unsigned command,const atlas_ne_bulk_request *q){unsigned result;atlas_ne_bulk_reply r=wire_call(command,NULL,q,&result);C(result==0);return r;}
static bool observe(void *unused,atlas_ne_bulk_observation *o){
    (void)unused;unsigned result;atlas_ne_bulk_reply r=wire_call(0,NULL,NULL,&result);observes++;
    *o=(atlas_ne_bulk_observation){r.id,r.ok,r.last};return result==0;
}
static atlas_ne_bus_result offer(void *unused,const atlas_ne_lease_id *id,const atlas_ne_bulk_request *q){
    (void)unused;unsigned result;atlas_ne_lease_id tag=*id;
    if(wrong_offer){wrong_offer=false;tag.lease^=UINT64_C(1)<<40;}
    wire_call(1,&tag,q,&result);offers++;
    if(revoke_after_offer&&result==0){revoke_after_offer=false;ctl(8,NULL);}
    return (atlas_ne_bus_result)result;
}
static atlas_ne_bus_result peek(void *unused,const atlas_ne_lease_id *id,atlas_ne_bulk_lane lane,atlas_ne_bulk_reply *reply){
    (void)unused;unsigned result;atlas_ne_bulk_request q={.lane=lane};*reply=wire_call(2,id,&q,&result);peeks++;
    if(revoke_after_peek&&result==0){revoke_after_peek=false;ctl(8,NULL);}
    return (atlas_ne_bus_result)result;
}
static bool same_reply(const atlas_ne_bulk_reply *a,const atlas_ne_bulk_reply *b){
    return a->id.lifetime==b->id.lifetime&&a->id.lease==b->id.lease&&a->id.session==b->id.session&&a->lane==b->lane&&a->op==b->op&&a->key==b->key&&a->length==b->length&&a->index==b->index&&a->data==b->data&&a->be==b->be&&a->ok==b->ok&&a->status==b->status&&a->code==b->code&&a->transport==b->transport&&a->local_error==b->local_error&&a->descriptor_valid==b->descriptor_valid&&a->word_fault==b->word_fault&&a->release_ready==b->release_ready&&a->complete_ready==b->complete_ready&&a->last==b->last&&a->descriptor_ticket==b->descriptor_ticket&&a->descriptor_length==b->descriptor_length;
}
static atlas_ne_bus_result take(void *unused,const atlas_ne_lease_id *id,const atlas_ne_bulk_reply *reply){
    (void)unused;unsigned result;atlas_ne_bulk_request q={.lane=reply->lane};atlas_ne_bulk_reply consumed=wire_call(3,id,&q,&result);takes++;
    if(result==0)C(same_reply(reply,&consumed));
    return (atlas_ne_bus_result)result;
}
static void init(atlas_ne_bulk_service *s,uint64_t lease,uint64_t session){
    atlas_ne_bulk_observation o;C(observe(NULL,&o));C(o.authorized&&o.id.lifetime==fixture_lifetime&&o.id.lease==lease&&o.id.session==session);
    atlas_ne_bulk_provider p={NULL,observe,offer,peek,take};C(atlas_ne_bulk_init(s,&p,o.id));
}
static void stage(bool stop){atlas_ne_bulk_request q={.op=stop};ctl(4,&q);}
static void guest(bool wr,bool word,unsigned port,uint16_t data,uint16_t expected){
    atlas_ne_bulk_request q={.op=(uint8_t)(wr+2u*word),.index=(uint16_t)port,.data=data,.key=expected};ctl(5,&q);
}
static void w(unsigned p,uint16_t d){guest(true,false,p,d,0);}
static void rd(unsigned p,uint16_t expected){guest(false,false,p,0,expected);}
static void descriptor(uint16_t address,uint16_t count){
    w(14,1);w(8,address&255);w(9,address>>8);w(10,count&255);w(11,count>>8);w(0,0x0a);
}
static uint8_t rx_byte(unsigned n,unsigned i){
    static const uint8_t mac[6]={2,0x41,0x54,0x16,0,1};
    if(i<6)return n==1514?255:mac[i];
    return n==1514?(uint8_t)((i-6)*107+9):(uint8_t)((i-6)*17+23);
}
static uint8_t tx_byte(unsigned i){return (uint8_t)((i*73)^(i>>4)^0xb5);}
static uint32_t crc32(const uint8_t *p,unsigned n){
    uint32_t crc=UINT32_MAX;
    for(unsigned i=0;i<n;i++){crc^=p[i];for(unsigned j=0;j<8;j++)crc=(crc>>1)^((crc&1)?UINT32_C(0xedb88320):0);}
    return ~crc;
}
static void prove_guest_rx(const uint8_t *frame,unsigned n){
    uint8_t packet[1522];uint32_t crc=crc32(frame,n);unsigned total=n+8;
    packet[0]=n==1514?0x21:1;packet[1]=n==1514?0x7d:0x47;packet[2]=(uint8_t)(n+4);packet[3]=(uint8_t)((n+4)>>8);
    memcpy(packet+4,frame,n);for(unsigned i=0;i<4;i++)packet[4+n+i]=(uint8_t)(crc>>(8*i));
    rd(7,1);w(7,1);
    unsigned first=n==1514?256:total;
    descriptor(n==1514?0x7f00:0x4600,(uint16_t)first);
    for(unsigned i=0;i<first;i+=2){
        if(i+1<first)guest(false,true,16,0,(uint16_t)(packet[i]|((uint16_t)packet[i+1]<<8)));
        else rd(16,packet[i]);
    }
    if(n==1514){descriptor(0x7800,(uint16_t)(total-first));for(unsigned i=first;i<total;i+=2)guest(false,true,16,0,(uint16_t)(packet[i]|((uint16_t)packet[i+1]<<8)));}
    w(7,0x7f);
}
static void rx(atlas_ne_bulk_service *s,unsigned n,uint64_t frame_id){
    uint8_t frame[1514];for(unsigned i=0;i<n;i++)frame[i]=rx_byte(n,i);
    stage(false);C(atlas_ne_bulk_queue_rx(s,frame,(uint16_t)n,1000));
    for(unsigned i=0;;i++){
        if(s->state==ATLAS_NE_BULK_RX_STOP){unsigned before=offers;C(atlas_ne_bulk_step(s)==ATLAS_NE_BULK_RX_STOP);C(offers==before);stage(true);}
        atlas_ne_bulk_state st=atlas_ne_bulk_step(s);
        if(st==ATLAS_NE_BULK_RX_DONE)break;
        C(st!=ATLAS_NE_BULK_FAULT&&i<1000);
    }
    atlas_ne_bulk_rx_result r;C(atlas_ne_bulk_get_rx(s,&r));C(r.frame==frame_id&&r.length==n&&!r.local_error&&r.code==7&&r.transport==0);
    prove_guest_rx(frame,n);
}
static void prepare_tx(unsigned n){atlas_ne_bulk_request q={.length=(uint16_t)n};ctl(6,&q);}
static void tx(atlas_ne_bulk_service *s,unsigned n,uint64_t ticket,bool okay){
    prepare_tx(n);C(atlas_ne_bulk_start_tx(s,1000));
    for(unsigned i=0;;i++){atlas_ne_bulk_state st=atlas_ne_bulk_step(s);if(st==ATLAS_NE_BULK_TX_HANDOFF)break;C(st!=ATLAS_NE_BULK_FAULT&&st!=ATLAS_NE_BULK_TX_DONE&&i<1000);}
    uint8_t frame[1514];atlas_ne_tx_descriptor desc;C(atlas_ne_bulk_copy_tx(s,frame,sizeof frame,&desc));C(desc.ticket==ticket&&desc.length==n);
    for(unsigned i=0;i<n;i++)C(frame[i]==tx_byte(i));
    C(!atlas_ne_bulk_copy_tx(s,frame,sizeof frame,&desc));
    C(atlas_ne_bulk_record_tx(s,desc.ticket,okay?ATLAS_NE_TX_DEFINITE_SUCCESS:ATLAS_NE_TX_DEFINITE_FAILURE));
    C(atlas_ne_bulk_step(s)==ATLAS_NE_BULK_TX_DONE);
    atlas_ne_bulk_tx_result result;C(atlas_ne_bulk_get_tx(s,&result));C(result.descriptor.ticket==ticket&&result.descriptor.length==n&&result.disposition==(okay?ATLAS_NE_TX_LOCAL_SUCCESS:ATLAS_NE_TX_LOCAL_FAILURE));
    rd(7,okay?2:8);w(7,0x7f);
    C(atlas_ne_bulk_start_tx(s,10));C(atlas_ne_bulk_step(s)==ATLAS_NE_BULK_TX_DONE);C(atlas_ne_bulk_get_tx(s,&result));C(result.disposition==ATLAS_NE_TX_NO_DESCRIPTOR);
}
static void new_grant(uint64_t session){atlas_ne_bulk_request q={.key=session};ctl(9,&q);}
int main(int argc,char **argv){
    C(argc==2);char *end=NULL;fixture_lifetime=strtoull(argv[1],&end,16);C(fixture_lifetime&&end&&!*end);
    atlas_ne_bulk_service first={0};init(&first,1,UINT64_C(0x300000001));
    rx(&first,60,1);ctl(7,NULL);rx(&first,1514,2);
    tx(&first,60,1,true);tx(&first,61,2,false);tx(&first,62,3,true);tx(&first,63,4,true);tx(&first,1514,5,true);
    // Real wrong high-tag offer is rejected by source hardware.
    stage(false);uint8_t frame[60];for(unsigned i=0;i<60;i++)frame[i]=rx_byte(60,i);
    C(atlas_ne_bulk_queue_rx(&first,frame,60,100));wrong_offer=true;unsigned prior_peeks=peeks,prior_takes=takes;
    C(atlas_ne_bulk_step(&first)==ATLAS_NE_BULK_FAULT);C(first.fault==ATLAS_NE_BULK_NO_ACCEPT&&peeks==prior_peeks&&takes==prior_takes);
    ctl(8,NULL);new_grant(UINT64_C(0x400000001));
    atlas_ne_bulk_service second={0};init(&second,2,UINT64_C(0x400000001));stage(false);
    C(atlas_ne_bulk_queue_rx(&second,frame,60,100));revoke_after_offer=true;prior_peeks=peeks;prior_takes=takes;
    C(atlas_ne_bulk_step(&second)==ATLAS_NE_BULK_FAULT);C(peeks==prior_peeks&&takes==prior_takes);
    unsigned prior=offers;C(atlas_ne_bulk_step(&second)==ATLAS_NE_BULK_FAULT&&offers==prior);
    new_grant(UINT64_C(0x500000001));atlas_ne_bulk_service third={0};init(&third,3,UINT64_C(0x500000001));
    // Query a real outstanding TX descriptor, then lose the exact lease
    // after a held real response and before its consuming/READY edge.
    prepare_tx(60);C(atlas_ne_bulk_start_tx(&third,100));revoke_after_peek=true;prior_takes=takes;
    C(atlas_ne_bulk_step(&third)==ATLAS_NE_BULK_FAULT);C(takes==prior_takes&&third.fault==ATLAS_NE_BULK_AUTHORITY);
    uint8_t scratch[1514];atlas_ne_tx_descriptor d;C(!atlas_ne_bulk_copy_tx(&third,scratch,sizeof scratch,&d));
    atlas_ne_bulk_reply stats=ctl(10,NULL);C(stats.descriptor_ticket==2&&stats.descriptor_length==2&&stats.code==5&&stats.transport==1);
    new_grant(UINT64_C(0x600000001));atlas_ne_bulk_service fourth={0};init(&fourth,4,UINT64_C(0x600000001));
    stats=ctl(10,NULL);C(stats.transport==0&&stats.descriptor_ticket==2&&stats.descriptor_length==2);
    // Independent actual supervisor cancel gave TXE; no old C completion.
    rd(7,8);w(7,0x7f);C(atlas_ne_bulk_start_tx(&fourth,10));C(atlas_ne_bulk_step(&fourth)==ATLAS_NE_BULK_TX_DONE);
    fprintf(stderr,"PASS typed C on actual NIC: %u checks, %u offers, %u peeks, %u takes, %u coherent observations; two actual RX, five actual TX, rejected wrong tag and revoked held reply\n",checks,offers,peeks,takes,observes);
    return 0;
}
