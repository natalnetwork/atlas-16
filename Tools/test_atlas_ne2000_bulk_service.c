// Independent typed peer fixture; exact request scheduling and fault injection.
#include "atlas_ne2000_bulk_service.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define C(x) do { assert(x); checks++; } while(0)
static unsigned checks;
typedef struct {
    atlas_ne_lease_id id;
    bool authorized,stopped;
    unsigned offers,peeks,takes,observes,stage_words,tx_words,launches,releases,completes;
    unsigned mutation;
    atlas_ne_bulk_service *service;
    atlas_ne_bulk_request current;
    uint16_t length;
    uint64_t ticket;
    uint8_t bytes[1514];
} fixture;
static bool same(atlas_ne_lease_id a,atlas_ne_lease_id b){return a.lifetime==b.lifetime&&a.lease==b.lease&&a.session==b.session;}
static bool observe(void *v,atlas_ne_bulk_observation *o){
    fixture *f=v;f->observes++;*o=(atlas_ne_bulk_observation){f->id,f->authorized,f->stopped};return true;
}
static atlas_ne_bus_result offer(void *v,const atlas_ne_lease_id *id,const atlas_ne_bulk_request *q){
    fixture *f=v;C(same(*id,f->id));C(f->authorized);f->offers++;f->current=*q;
    if(f->mutation==1)return ATLAS_NE_BUS_REFUSED;
    if(f->mutation==2){f->authorized=false;return ATLAS_NE_BUS_OK;}
    if(f->mutation==15){C(atlas_ne_bulk_step(f->service)==ATLAS_NE_BULK_FAULT);return ATLAS_NE_BUS_OK;}
    if(q->lane==ATLAS_NE_BULK_STAGE){
        C(!f->stopped);
        if(q->op==0){C(q->length>=60&&q->length<=1514);f->length=q->length;f->stage_words=0;}
        else if(q->op==1){C(q->index==f->stage_words++);unsigned n=f->length-4u*q->index;if(n>4)n=4;C(q->be==(1u<<n)-1);for(unsigned i=0;i<n;i++)C((uint8_t)(q->data>>(i*8))==f->bytes[4u*q->index+i]);C(!(q->data&~(n==4?UINT32_MAX:(UINT32_C(1)<<(8*n))-1)));}
        else{C(q->op==2);C(f->stage_words==(f->length+3u)/4u);}
    }else if(q->lane==ATLAS_NE_BULK_CONTROL){C(f->stopped);C(q->length==f->length);f->launches++;}
    else if(q->op==0){C(q->key==f->ticket);C(q->index==f->tx_words++);}
    else if(q->op==1){C(q->key==f->ticket);f->releases++;}
    else if(q->op==2){C(q->key==f->ticket);f->completes++;}
    else C(q->op==3&&q->key==0);
    return ATLAS_NE_BUS_OK;
}
static atlas_ne_bus_result peek(void *v,const atlas_ne_lease_id *id,atlas_ne_bulk_lane lane,atlas_ne_bulk_reply *r){
    fixture *f=v;C(same(*id,f->id));C(lane==f->current.lane);f->peeks++;
    *r=(atlas_ne_bulk_reply){.id=*id,.lane=lane,.op=f->current.op,.key=f->current.key,.index=f->current.index,.ok=f->current.ok};
    if(lane==ATLAS_NE_BULK_CONTROL){r->length=f->current.length;r->code=7;}
    if(lane==ATLAS_NE_BULK_TX&&r->op==3&&f->ticket){r->descriptor_valid=true;r->descriptor_ticket=f->ticket;r->descriptor_length=f->length;}
    if(lane==ATLAS_NE_BULK_TX&&r->op==0){unsigned n=f->length-4u*r->index;if(n>4)n=4;r->be=(uint8_t)((1u<<n)-1);r->last=4u*r->index+n==f->length;for(unsigned i=0;i<n;i++)r->data|=(uint32_t)f->bytes[4u*r->index+i]<<(8*i);}
    if(f->mutation==3)r->key^=UINT64_C(1)<<40;
    if(f->mutation==4)r->id.lease^=UINT64_C(1)<<40;
    if(f->mutation==5)r->status=3;
    if(f->mutation==6){f->authorized=false;}
    if(f->mutation==8&&lane==ATLAS_NE_BULK_TX&&r->op==0)r->be^=1;
    if(f->mutation==9)return ATLAS_NE_BUS_UNCERTAIN;
    if(f->mutation==10&&lane==ATLAS_NE_BULK_TX&&r->op==0)r->last=!r->last;
    if(f->mutation==11&&lane==ATLAS_NE_BULK_CONTROL){r->status=2;r->code=0;}
    if(f->mutation==12&&lane==ATLAS_NE_BULK_CONTROL)r->transport=1;
    if(f->mutation==13&&lane==ATLAS_NE_BULK_CONTROL){r->code=6;r->transport=3;}
    if(f->mutation==14&&lane==ATLAS_NE_BULK_CONTROL){r->code=0;r->local_error=true;}
    return ATLAS_NE_BUS_OK;
}
static atlas_ne_bus_result take(void *v,const atlas_ne_lease_id *id,const atlas_ne_bulk_reply *r){
    fixture *f=v;C(same(*id,f->id));C(same(r->id,*id));f->takes++;
    if(f->mutation==7)return ATLAS_NE_BUS_UNCERTAIN;
    if(f->mutation==16)f->authorized=false;
    return ATLAS_NE_BUS_OK;
}
static fixture setup(void){
    fixture f={.id={UINT64_C(0x100000004),UINT64_C(0x200000007),UINT64_C(0x300000001)},.authorized=true,.length=61,.ticket=1};
    for(unsigned i=0;i<sizeof f.bytes;i++)f.bytes[i]=(uint8_t)(i*73+19);
    return f;
}
static void init(atlas_ne_bulk_service *s,fixture *f){
    f->service=s;atlas_ne_bulk_provider p={f,observe,offer,peek,take};C(atlas_ne_bulk_init(s,&p,f->id));
}
static void finish_rx(atlas_ne_bulk_service *s,fixture *f){
    for(unsigned i=0;i<1000&&s->state!=ATLAS_NE_BULK_RX_DONE&&s->state!=ATLAS_NE_BULK_FAULT;i++){
        if(s->state==ATLAS_NE_BULK_RX_STOP){unsigned before=f->offers;C(atlas_ne_bulk_step(s)==ATLAS_NE_BULK_RX_STOP);C(f->offers==before);f->stopped=true;}
        atlas_ne_bulk_step(s);
    }
}
static void finish_tx(atlas_ne_bulk_service *s){
    for(unsigned i=0;i<1000&&s->state!=ATLAS_NE_BULK_TX_HANDOFF&&s->state!=ATLAS_NE_BULK_TX_DONE&&s->state!=ATLAS_NE_BULK_FAULT;i++)atlas_ne_bulk_step(s);
}
int main(void){
    for(unsigned n=60;n<=1514;n+=(n<64?1:1450)){
        fixture f=setup();atlas_ne_bulk_service s={0};init(&s,&f);
        C(!atlas_ne_bulk_queue_rx(&s,f.bytes,59,1000));C(!atlas_ne_bulk_queue_rx(&s,f.bytes,1515,1000));
        C(atlas_ne_bulk_queue_rx(&s,f.bytes,(uint16_t)n,1000));finish_rx(&s,&f);C(s.state==ATLAS_NE_BULK_RX_DONE);
        atlas_ne_bulk_rx_result rx;C(atlas_ne_bulk_get_rx(&s,&rx));C(rx.frame==1&&rx.length==n&&rx.code==7&&!rx.local_error);
        C(f.launches==1&&f.stage_words==(n+3)/4&&f.offers==f.peeks&&f.peeks==f.takes);
        // Caller gives an authoritative stage stop; TX query is independent.
        C(atlas_ne_bulk_start_tx(&s,1000));finish_tx(&s);C(s.state==ATLAS_NE_BULK_TX_HANDOFF);
        C(!atlas_ne_bulk_record_tx(&s,f.ticket,ATLAS_NE_TX_DEFINITE_SUCCESS));
        uint8_t copy[1514];atlas_ne_tx_descriptor desc;
        C(!atlas_ne_bulk_copy_tx(&s,copy,(uint16_t)(n-1),&desc));C(atlas_ne_bulk_copy_tx(&s,copy,sizeof copy,&desc));
        C(desc.ticket==f.ticket&&desc.length==n&&!memcmp(copy,f.bytes,n));C(!atlas_ne_bulk_copy_tx(&s,copy,sizeof copy,&desc));
        C(!atlas_ne_bulk_record_tx(&s,f.ticket+1,ATLAS_NE_TX_DEFINITE_SUCCESS));
        C(atlas_ne_bulk_record_tx(&s,f.ticket,n==61?ATLAS_NE_TX_DEFINITE_FAILURE:ATLAS_NE_TX_DEFINITE_SUCCESS));
        C(!atlas_ne_bulk_record_tx(&s,f.ticket,ATLAS_NE_TX_DEFINITE_SUCCESS));C(atlas_ne_bulk_step(&s)==ATLAS_NE_BULK_TX_DONE);
        atlas_ne_bulk_tx_result tx;C(atlas_ne_bulk_get_tx(&s,&tx));C(tx.descriptor.ticket==1&&tx.descriptor.length==n&&tx.disposition==(n==61?ATLAS_NE_TX_LOCAL_FAILURE:ATLAS_NE_TX_LOCAL_SUCCESS));
        C(f.tx_words==(n+3)/4&&f.releases==1&&f.completes==1);
        // No descriptor returns a clean result without an invented completion.
        f.ticket=0;C(atlas_ne_bulk_start_tx(&s,10));finish_tx(&s);C(atlas_ne_bulk_get_tx(&s,&tx));C(tx.disposition==ATLAS_NE_TX_NO_DESCRIPTOR&&f.completes==1);
    }
    for(unsigned mut=1;mut<=16;mut++){
        if(mut==14)continue;
        fixture f=setup();atlas_ne_bulk_service s={0};init(&s,&f);
        f.mutation=mut;
        if(mut==8||mut==10){C(atlas_ne_bulk_start_tx(&s,100));finish_tx(&s);C(f.tx_words==1&&f.takes==1);}
        else{C(atlas_ne_bulk_queue_rx(&s,f.bytes,61,100));if(mut==16){C(atlas_ne_bulk_step(&s)==ATLAS_NE_BULK_FAULT);}else finish_rx(&s,&f);}
        C(s.state==ATLAS_NE_BULK_FAULT);
        if(mut==3||mut==4||mut==6||mut==9||mut==15)C(f.takes==0);
        if(mut==2)C(f.peeks==0&&f.takes==0);
        if(mut==16)C(f.takes==1);
        for(unsigned j=0;j<sizeof s.frame;j++)C(s.frame[j]==0);
        unsigned p=f.offers;C(atlas_ne_bulk_step(&s)==ATLAS_NE_BULK_FAULT);C(f.offers==p);
        atlas_ne_bulk_rx_result rx;C(!atlas_ne_bulk_get_rx(&s,&rx));
        C(!atlas_ne_bulk_start_tx(&s,100));C(!atlas_ne_bulk_queue_rx(&s,f.bytes,60,100));
    }
    {fixture f=setup();atlas_ne_bulk_service s={0};init(&s,&f);C(atlas_ne_bulk_queue_rx(&s,f.bytes,60,1));atlas_ne_bulk_step(&s);C(atlas_ne_bulk_step(&s)==ATLAS_NE_BULK_FAULT);C(f.offers==1);}
    {fixture f=setup();atlas_ne_bulk_service s={0};init(&s,&f);C(atlas_ne_bulk_start_tx(&s,100));finish_tx(&s);uint8_t b[1514];atlas_ne_tx_descriptor d;C(atlas_ne_bulk_copy_tx(&s,b,sizeof b,&d));C(atlas_ne_bulk_record_tx(&s,d.ticket,ATLAS_NE_TX_UNCERTAIN));C(s.state==ATLAS_NE_BULK_FAULT&&f.completes==0);}
    {fixture f=setup();atlas_ne_bulk_service s={0};init(&s,&f);C(atlas_ne_bulk_start_tx(&s,100));finish_tx(&s);f.authorized=false;uint8_t b[1514];atlas_ne_tx_descriptor d;C(!atlas_ne_bulk_copy_tx(&s,b,sizeof b,&d));C(s.state==ATLAS_NE_BULK_FAULT&&f.completes==0);}
    // A definitive local launch error leaves sealed stage ownership
    // unresolved: publish the historical error, but don't start another RX.
    {fixture f=setup();atlas_ne_bulk_service s={0};init(&s,&f);f.mutation=14;
     C(atlas_ne_bulk_queue_rx(&s,f.bytes,60,100));finish_rx(&s,&f);atlas_ne_bulk_rx_result r;C(atlas_ne_bulk_get_rx(&s,&r));C(r.local_error&&r.code==0&&r.transport==0);
     f.stopped=false;unsigned before=f.offers;C(!atlas_ne_bulk_queue_rx(&s,f.bytes,60,100));C(f.offers==before);}
    // Budget must reserve the final actual completion before releasing
    // a TX frame to the external owner, even though outgoing I/O is offline.
    {fixture f=setup();atlas_ne_bulk_service s={0};init(&s,&f);C(atlas_ne_bulk_start_tx(&s,18));finish_tx(&s);C(s.state==ATLAS_NE_BULK_FAULT&&f.releases==0&&f.completes==0);}
    {fixture f=setup();atlas_ne_bulk_service s={0};init(&s,&f);C(atlas_ne_bulk_start_tx(&s,100));finish_tx(&s);
     uint8_t b[1514];atlas_ne_tx_descriptor d;C(atlas_ne_bulk_copy_tx(&s,b,sizeof b,&d));C(atlas_ne_bulk_record_tx(&s,d.ticket,ATLAS_NE_TX_DEFINITE_SUCCESS));C(atlas_ne_bulk_step(&s)==ATLAS_NE_BULK_TX_DONE);
     C(atlas_ne_bulk_start_tx(&s,100));C(atlas_ne_bulk_step(&s)==ATLAS_NE_BULK_FAULT);C(f.releases==1&&f.completes==1);}
    {fixture f=setup();atlas_ne_bulk_service s={0};init(&s,&f);s.rx_high=UINT64_MAX;C(!atlas_ne_bulk_queue_rx(&s,f.bytes,60,100));C(s.state==ATLAS_NE_BULK_FAULT&&f.offers==0);}
    {fixture f=setup();atlas_ne_bulk_service s={0};atlas_ne_bulk_provider p={&f,observe,offer,peek,take};atlas_ne_lease_id old=f.id;old.session^=UINT64_C(1)<<40;C(!atlas_ne_bulk_init(&s,&p,old));C(s.state==ATLAS_NE_BULK_FAULT&&f.offers==0);C(!atlas_ne_bulk_init(&s,&p,f.id));}
    printf("PASS typed bulk C service %u checks, packed frame geometry, exact replies, 15 injected faults, no automatic retry\n",checks);
}
