// MIT — portable typed bulk host service. The real provider owns authority,
// bounded actual edge detection, peer proof and physical link policy.
#include "atlas_ne2000_bulk_service.h"
#include <string.h>
static bool same(atlas_ne_lease_id a,atlas_ne_lease_id b){
    return a.lifetime==b.lifetime&&a.lease==b.lease&&a.session==b.session;
}
static bool fault(atlas_ne_bulk_service *s,atlas_ne_bulk_fault why){
    if(s->state!=ATLAS_NE_BULK_FAULT)s->fault=why;
    s->state=ATLAS_NE_BULK_FAULT;
    memset(s->frame,0,sizeof s->frame);memset(&s->rx,0,sizeof s->rx);memset(&s->tx,0,sizeof s->tx);
    s->handoff_copied=false;return false;
}
static bool enter(atlas_ne_bulk_service *s){
    if(!s||!s->initialized||s->state==ATLAS_NE_BULK_FAULT)return false;
    if(s->busy)return fault(s,ATLAS_NE_BULK_REENTRANT);
    s->busy=true;return true;
}
static bool leave(atlas_ne_bulk_service *s,bool ok){s->busy=false;return ok&&s->state!=ATLAS_NE_BULK_FAULT;}
static bool observe(atlas_ne_bulk_service *s,atlas_ne_bulk_observation *o){
    *o=(atlas_ne_bulk_observation){0};
    if(s->state==ATLAS_NE_BULK_FAULT)return false;
    if(!s->provider.observe(s->provider.context,o)||!o->authorized||!same(s->id,o->id))
        return fault(s,ATLAS_NE_BULK_AUTHORITY);
    return s->state!=ATLAS_NE_BULK_FAULT;
}
static bool current(atlas_ne_bulk_service *s){atlas_ne_bulk_observation o;return observe(s,&o);}
static bool idle(const atlas_ne_bulk_service *s){
    return s->state==ATLAS_NE_BULK_IDLE||s->state==ATLAS_NE_BULK_RX_DONE||s->state==ATLAS_NE_BULK_TX_DONE;
}
static bool length_ok(uint16_t n){return n>=ATLAS_NE_MIN_FRAME&&n<=ATLAS_NE_MAX_FRAME;}
bool atlas_ne_bulk_init(atlas_ne_bulk_service *s,const atlas_ne_bulk_provider *p,atlas_ne_lease_id id){
    if(!s||s->initialized||!p||!p->observe||!p->offer||!p->peek||!p->consume||!id.lifetime||!id.lease||!id.session)return false;
    *s=(atlas_ne_bulk_service){.provider=*p,.id=id,.initialized=true,.busy=true};
    return leave(s,current(s));
}
bool atlas_ne_bulk_queue_rx(atlas_ne_bulk_service *s,const uint8_t *frame,uint16_t n,uint32_t budget){
    if(!enter(s))return false;
    atlas_ne_bulk_observation o;
    if(!idle(s)||s->rx_stage_blocked||!frame||!length_ok(n)||!budget||!observe(s,&o)||o.stage_stopped)return leave(s,false);
    if(s->rx_high==UINT64_MAX)return leave(s,fault(s,ATLAS_NE_BULK_PROTOCOL));
    // Copy before zeroing old result fields; no external pointer retained.
    memmove(s->frame,frame,n);memset(s->frame+n,0,sizeof s->frame-n);
    s->rx=(atlas_ne_bulk_rx_result){.frame=++s->rx_high,.length=n};
    s->tx=(atlas_ne_bulk_tx_result){0};s->length=n;s->index=0;s->remaining=budget;
    s->handoff_copied=false;s->state=ATLAS_NE_BULK_RX_BEGIN;return leave(s,true);
}
bool atlas_ne_bulk_start_tx(atlas_ne_bulk_service *s,uint32_t budget){
    if(!enter(s))return false;
    if(!idle(s)||!budget||!current(s))return leave(s,false);
    memset(s->frame,0,sizeof s->frame);s->rx=(atlas_ne_bulk_rx_result){0};
    s->tx=(atlas_ne_bulk_tx_result){0};s->length=0;s->index=0;s->remaining=budget;
    s->handoff_copied=false;s->state=ATLAS_NE_BULK_TX_QUERY;return leave(s,true);
}
static bool descriptor_zero(const atlas_ne_bulk_reply *r){
    return !r->descriptor_valid&&!r->descriptor_ticket&&!r->descriptor_length&&!r->word_fault&&!r->release_ready&&!r->complete_ready;
}
static bool word_zero(const atlas_ne_bulk_reply *r){return !r->data&&!r->be&&!r->last;}
static bool terminal_zero(const atlas_ne_bulk_reply *r){return !r->local_error&&!r->code&&!r->transport;}
static unsigned word_bytes(uint16_t length,uint16_t index){
    unsigned start=(unsigned)index*4u;
    if(start>=length)return 0;
    unsigned n=(unsigned)length-start;return n>4?4:n;
}
static uint32_t data_mask(unsigned n){return n==4?UINT32_MAX:n?((UINT32_C(1)<<(8u*n))-1):0;}
static bool validate(const atlas_ne_bulk_service *s,const atlas_ne_bulk_request *q,const atlas_ne_bulk_reply *r){
    if(!same(s->id,r->id)||r->lane!=q->lane||r->op!=q->op||r->key!=q->key||r->index!=q->index||r->ok!=q->ok||
       r->status>3||r->length!=(q->lane==ATLAS_NE_BULK_CONTROL?q->length:0))return false;
    if(r->status!=0){
        if(q->lane==ATLAS_NE_BULK_CONTROL&&r->status==1)return false;
        return descriptor_zero(r)&&word_zero(r)&&terminal_zero(r);
    }
    if(q->lane==ATLAS_NE_BULK_STAGE)return descriptor_zero(r)&&word_zero(r)&&terminal_zero(r);
    if(q->lane==ATLAS_NE_BULK_CONTROL)
        return descriptor_zero(r)&&word_zero(r)&&r->code<=15&&r->transport<=2&&(!r->local_error||(!r->code&&!r->transport))&&(r->code!=7||r->transport==0);
    if(q->lane!=ATLAS_NE_BULK_TX||!terminal_zero(r))return false;
    if(q->op==3){
        if(!word_zero(r)||r->word_fault||r->release_ready||r->complete_ready)return false;
        if(!r->descriptor_valid)return !r->descriptor_ticket&&!r->descriptor_length;
        return r->descriptor_ticket>s->tx_high&&length_ok(r->descriptor_length);
    }
    if(!descriptor_zero(r))return false;
    if(q->op==0){
        unsigned n=word_bytes(s->length,q->index);
        return n&&r->be==(1u<<n)-1&&r->last==((unsigned)q->index*4+n==s->length)&&!(r->data&~data_mask(n));
    }
    return word_zero(r);
}
static bool exchange(atlas_ne_bulk_service *s,const atlas_ne_bulk_request *q,atlas_ne_bulk_reply *r){
    if(!current(s))return false;
    atlas_ne_bus_result b=s->provider.offer(s->provider.context,&s->id,q);
    if(s->state==ATLAS_NE_BULK_FAULT)return false;
    if(b!=ATLAS_NE_BUS_OK)return fault(s,b==ATLAS_NE_BUS_REFUSED?ATLAS_NE_BULK_NO_ACCEPT:ATLAS_NE_BULK_TRANSPORT);
    if(!current(s))return false;
    *r=(atlas_ne_bulk_reply){0};
    b=s->provider.peek(s->provider.context,&s->id,q->lane,r);
    if(s->state==ATLAS_NE_BULK_FAULT)return false;
    if(b!=ATLAS_NE_BUS_OK)return fault(s,ATLAS_NE_BULK_TRANSPORT);
    if(!validate(s,q,r))return fault(s,ATLAS_NE_BULK_PROTOCOL); // no READY on malformed reply
    if(!current(s))return false;
    b=s->provider.consume(s->provider.context,&s->id,r);
    if(s->state==ATLAS_NE_BULK_FAULT)return false;
    if(b!=ATLAS_NE_BUS_OK)return fault(s,ATLAS_NE_BULK_TRANSPORT);
    if(!current(s))return false;
    if(r->status!=0)return fault(s,r->status==2?ATLAS_NE_BULK_NO_ACCEPT:r->status==3?ATLAS_NE_BULK_TRANSPORT:ATLAS_NE_BULK_REJECTED);
    return true;
}
atlas_ne_bulk_state atlas_ne_bulk_step(atlas_ne_bulk_service *s){
    if(!s)return ATLAS_NE_BULK_FAULT;
    if(!enter(s))return s->state;
    atlas_ne_bulk_observation o;
    if(!observe(s,&o))goto done;
    if(idle(s)||s->state==ATLAS_NE_BULK_TX_HANDOFF)goto done;
    if(!s->remaining){fault(s,ATLAS_NE_BULK_DEADLINE);goto done;}
    s->remaining--;
    atlas_ne_bulk_request q={0};atlas_ne_bulk_reply r;
    switch(s->state){
    case ATLAS_NE_BULK_RX_BEGIN:
        if(o.stage_stopped){fault(s,ATLAS_NE_BULK_NO_ACCEPT);break;}
        q=(atlas_ne_bulk_request){.lane=ATLAS_NE_BULK_STAGE,.op=0,.key=s->rx.frame,.length=s->length,.be=15};
        if(exchange(s,&q,&r))s->state=ATLAS_NE_BULK_RX_WORD;
        break;
    case ATLAS_NE_BULK_RX_WORD:{
        if(o.stage_stopped){fault(s,ATLAS_NE_BULK_NO_ACCEPT);break;}
        unsigned n=word_bytes(s->length,s->index);
        if(!n){fault(s,ATLAS_NE_BULK_PROTOCOL);break;}
        q=(atlas_ne_bulk_request){.lane=ATLAS_NE_BULK_STAGE,.op=1,.key=s->rx.frame,.index=s->index,.be=(uint8_t)((1u<<n)-1)};
        for(unsigned i=0;i<n;i++)q.data|=(uint32_t)s->frame[4u*s->index+i]<<(8u*i);
        if(exchange(s,&q,&r)&&++s->index==(s->length+3u)/4u)s->state=ATLAS_NE_BULK_RX_SEAL;
        break;}
    case ATLAS_NE_BULK_RX_SEAL:
        if(o.stage_stopped){fault(s,ATLAS_NE_BULK_NO_ACCEPT);break;}
        q=(atlas_ne_bulk_request){.lane=ATLAS_NE_BULK_STAGE,.op=2,.key=s->rx.frame,.be=15};
        if(exchange(s,&q,&r))s->state=ATLAS_NE_BULK_RX_STOP;
        break;
    case ATLAS_NE_BULK_RX_STOP:
        if(o.stage_stopped)s->state=ATLAS_NE_BULK_RX_LAUNCH;
        break;
    case ATLAS_NE_BULK_RX_LAUNCH:
        if(!o.stage_stopped){fault(s,ATLAS_NE_BULK_NO_ACCEPT);break;}
        q=(atlas_ne_bulk_request){.lane=ATLAS_NE_BULK_CONTROL,.key=s->rx.frame,.length=s->length};
        if(exchange(s,&q,&r)){s->rx.local_error=r.local_error;s->rx.code=r.code;s->rx.transport=r.transport;s->rx_stage_blocked=r.local_error;s->state=ATLAS_NE_BULK_RX_DONE;}
        break;
    case ATLAS_NE_BULK_TX_QUERY:
        q=(atlas_ne_bulk_request){.lane=ATLAS_NE_BULK_TX,.op=3};
        if(exchange(s,&q,&r)){
            if(!r.descriptor_valid){s->tx.disposition=ATLAS_NE_TX_NO_DESCRIPTOR;s->state=ATLAS_NE_BULK_TX_DONE;}
            else{s->tx_high=r.descriptor_ticket;s->tx.descriptor=(atlas_ne_tx_descriptor){r.descriptor_ticket,r.descriptor_length};s->length=r.descriptor_length;s->index=0;s->state=ATLAS_NE_BULK_TX_WORD;}
        }
        break;
    case ATLAS_NE_BULK_TX_WORD:
        q=(atlas_ne_bulk_request){.lane=ATLAS_NE_BULK_TX,.op=0,.key=s->tx.descriptor.ticket,.index=s->index};
        if(exchange(s,&q,&r)){
            unsigned n=word_bytes(s->length,s->index);
            for(unsigned i=0;i<n;i++)s->frame[4u*s->index+i]=(uint8_t)(r.data>>(8u*i));
            if(++s->index==(s->length+3u)/4u)s->state=ATLAS_NE_BULK_TX_RELEASE;
        }
        break;
    case ATLAS_NE_BULK_TX_RELEASE:
        if(!s->remaining){fault(s,ATLAS_NE_BULK_DEADLINE);break;} // reserve COMPLETE before external handoff
        q=(atlas_ne_bulk_request){.lane=ATLAS_NE_BULK_TX,.op=1,.key=s->tx.descriptor.ticket};
        if(exchange(s,&q,&r))s->state=ATLAS_NE_BULK_TX_HANDOFF;
        break;
    case ATLAS_NE_BULK_TX_COMPLETE:
        q=(atlas_ne_bulk_request){.lane=ATLAS_NE_BULK_TX,.op=2,.key=s->tx.descriptor.ticket,.ok=s->outcome==ATLAS_NE_TX_DEFINITE_SUCCESS};
        if(exchange(s,&q,&r)){s->tx.disposition=q.ok?ATLAS_NE_TX_LOCAL_SUCCESS:ATLAS_NE_TX_LOCAL_FAILURE;s->state=ATLAS_NE_BULK_TX_DONE;memset(s->frame,0,sizeof s->frame);}
        break;
    default:fault(s,ATLAS_NE_BULK_PROTOCOL);break;
    }
done:
    leave(s,true);return s->state;
}
bool atlas_ne_bulk_copy_tx(atlas_ne_bulk_service *s,uint8_t *out,uint16_t cap,atlas_ne_tx_descriptor *d){
    if(!enter(s))return false;
    if(s->state!=ATLAS_NE_BULK_TX_HANDOFF||s->handoff_copied||!out||!d||cap<s->length||!current(s))return leave(s,false);
    memmove(out,s->frame,s->length);*d=s->tx.descriptor;s->handoff_copied=true;return leave(s,true);
}
bool atlas_ne_bulk_record_tx(atlas_ne_bulk_service *s,uint64_t ticket,atlas_ne_tx_outcome outcome){
    if(!enter(s))return false;
    if(s->state!=ATLAS_NE_BULK_TX_HANDOFF||!s->handoff_copied||ticket!=s->tx.descriptor.ticket||
       (outcome!=ATLAS_NE_TX_DEFINITE_SUCCESS&&outcome!=ATLAS_NE_TX_DEFINITE_FAILURE&&outcome!=ATLAS_NE_TX_UNCERTAIN)||!current(s))return leave(s,false);
    if(outcome==ATLAS_NE_TX_UNCERTAIN){fault(s,ATLAS_NE_BULK_TRANSPORT);s->busy=false;return true;}
    s->outcome=outcome;s->state=ATLAS_NE_BULK_TX_COMPLETE;return leave(s,true);
}
bool atlas_ne_bulk_get_rx(atlas_ne_bulk_service *s,atlas_ne_bulk_rx_result *r){
    if(!enter(s))return false;
    if(!r||s->state!=ATLAS_NE_BULK_RX_DONE||!current(s))return leave(s,false);
    *r=s->rx;return leave(s,true);
}
bool atlas_ne_bulk_get_tx(atlas_ne_bulk_service *s,atlas_ne_bulk_tx_result *r){
    if(!enter(s))return false;
    if(!r||s->state!=ATLAS_NE_BULK_TX_DONE||!current(s))return leave(s,false);
    *r=s->tx;return leave(s,true);
}
