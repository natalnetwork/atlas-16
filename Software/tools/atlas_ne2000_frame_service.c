#include "atlas_ne2000_frame_service.h"
#include <string.h>

static atlas_ne_frame_state fault(atlas_ne_frame_service*s){
    s->state=ATLAS_NE_FRAME_FAULT;memset(s->frame,0,sizeof(s->frame));return s->state;
}
static atlas_ne_frame_state tx_done(atlas_ne_frame_service*s){
    s->state=ATLAS_NE_FRAME_TX_DONE;memset(s->frame,0,sizeof(s->frame));return s->state;
}
static bool ready(const atlas_ne_frame_service*s){
    return s&&(s->state==ATLAS_NE_FRAME_IDLE||s->state==ATLAS_NE_FRAME_RX_DONE||s->state==ATLAS_NE_FRAME_TX_DONE);
}
static atlas_ne_frame_state rx_done(atlas_ne_frame_service*s){
    s->state=ATLAS_NE_FRAME_RX_DONE;memset(s->frame,0,sizeof(s->frame));return s->state;
}
bool atlas_ne_frame_init(atlas_ne_frame_service*s,uint64_t generation,uint64_t session){
    if(!s||!generation||!session||s->generation||s->session||s->state!=ATLAS_NE_FRAME_IDLE)return false;
    *s=(atlas_ne_frame_service){.generation=generation,.session=session};
    return atlas_ne_lane_init(&s->lanes,generation,session);
}
bool atlas_ne_frame_queue_rx(atlas_ne_frame_service*s,const uint8_t*frame,uint16_t length,uint32_t step_budget){
    if(!s||!s->generation||!s->session||!frame||length<ATLAS_NE_MIN_FRAME||length>ATLAS_NE_MAX_FRAME||
       !step_budget||s->rx_sequence==UINT64_MAX||
       !ready(s))return false;
    memmove(s->frame,frame,length);s->length=length;s->index=0;s->remaining=step_budget;
    s->rx_sequence++;s->rx_result=(atlas_ne_rx_result){.sequence=s->rx_sequence};s->state=ATLAS_NE_FRAME_RX_BEGIN;
    return true;
}
bool atlas_ne_frame_start_tx(atlas_ne_frame_service*s,uint32_t step_budget){
    if(!ready(s)||!s->generation||!s->session||!step_budget)return false;
    s->tx_result=(atlas_ne_tx_result){0};s->length=s->index=0;s->remaining=step_budget;
    s->state=ATLAS_NE_FRAME_TX_DESCRIPTOR;return true;
}
bool atlas_ne_frame_copy_tx(const atlas_ne_frame_service*s,uint64_t generation,uint64_t session,
                            uint8_t*destination,uint16_t capacity,atlas_ne_tx_descriptor*out){
    if(!s||s->state!=ATLAS_NE_FRAME_TX_HANDOFF||generation!=s->generation||session!=s->session||
       !destination||!out||capacity<s->length)return false;
    memmove(destination,s->frame,s->length);*out=s->tx_result.descriptor;return true;
}
bool atlas_ne_frame_record_tx(atlas_ne_frame_service*s,uint64_t generation,uint64_t session,uint64_t ticket,atlas_ne_tx_outcome outcome){
    if(!s||s->state!=ATLAS_NE_FRAME_TX_HANDOFF)return false;
    if(generation!=s->generation||session!=s->session){fault(s);return false;}
    if(ticket!=s->tx_result.descriptor.ticket||
       (outcome!=ATLAS_NE_TX_DEFINITE_SUCCESS&&outcome!=ATLAS_NE_TX_DEFINITE_FAILURE&&outcome!=ATLAS_NE_TX_UNCERTAIN))return false;
    if(outcome==ATLAS_NE_TX_UNCERTAIN){fault(s);return true;}
    s->tx_outcome=outcome;s->state=ATLAS_NE_FRAME_TX_COMPLETE;return true;
}
bool atlas_ne_frame_get_tx(const atlas_ne_frame_service*s,atlas_ne_tx_result*out){
    if(!s||!out||s->state!=ATLAS_NE_FRAME_TX_DONE)return false;
    *out=s->tx_result;return true;
}
static bool tx_command(atlas_ne_frame_service*s,unsigned op,uint16_t index,bool success){
    uint64_t ticket=s->tx_result.descriptor.ticket;
    uint32_t w[3]={(uint32_t)ticket,(uint32_t)(ticket>>32),
        (uint32_t)index|((uint32_t)success<<16)|((uint32_t)op<<17)};
    return atlas_ne_lane_command(&s->lanes,1,w,3,s->remaining+1);
}
static bool rx_command(atlas_ne_frame_service*s,unsigned op,uint16_t len,uint16_t index,uint8_t data,bool last){
    uint32_t w[4]={(uint32_t)s->rx_sequence,(uint32_t)(s->rx_sequence>>32),
        (uint32_t)len|((uint32_t)index<<16),(uint32_t)data|((uint32_t)last<<8)|((uint32_t)op<<9)};
    return atlas_ne_lane_command(&s->lanes,0,w,4,s->remaining+1);
}
static bool prepare(atlas_ne_frame_service*s){
    switch(s->state){
    case ATLAS_NE_FRAME_RX_BEGIN:return rx_command(s,0,s->length,0,0,false);
    case ATLAS_NE_FRAME_RX_BYTE:
        return rx_command(s,1,s->length,s->index,s->frame[s->index],s->index+1u==s->length);
    case ATLAS_NE_FRAME_RX_COMMIT:return rx_command(s,2,s->length,0,0,false);
    case ATLAS_NE_FRAME_RX_RESULT:return atlas_ne_lane_view(&s->lanes,2,s->rx_sequence,0,s->remaining+1);
    case ATLAS_NE_FRAME_RX_ACK:return rx_command(s,4,0,0,0,false);
    case ATLAS_NE_FRAME_TX_DESCRIPTOR:return atlas_ne_lane_view(&s->lanes,3,0,0,s->remaining+1);
    case ATLAS_NE_FRAME_TX_READ:return tx_command(s,0,s->index,false);
    case ATLAS_NE_FRAME_TX_BYTE:return atlas_ne_lane_view(&s->lanes,4,s->tx_result.descriptor.ticket,s->index,s->remaining+1);
    case ATLAS_NE_FRAME_TX_RELEASE:return tx_command(s,1,0,false);
    case ATLAS_NE_FRAME_TX_COMPLETE:return tx_command(s,2,0,s->tx_outcome==ATLAS_NE_TX_DEFINITE_SUCCESS);
    default:return false;
    }
}
static atlas_ne_frame_state after_lane(atlas_ne_frame_service*s,const atlas_ne_lane_result*r){
    switch(s->state){
    case ATLAS_NE_FRAME_RX_BEGIN:
        if(!r->accepted)return rx_done(s); // known descriptor rejection, no RX result owner
        s->state=ATLAS_NE_FRAME_RX_BYTE;break;
    case ATLAS_NE_FRAME_RX_BYTE:
        // A genuine early terminal can make a byte reject. Observe and ACK
        // that exact terminal, but do not replay the byte or invent success.
        if(!r->accepted){s->state=ATLAS_NE_FRAME_RX_RESULT;break;}
        if(++s->index==s->length)s->state=ATLAS_NE_FRAME_RX_COMMIT;
        break;
    case ATLAS_NE_FRAME_RX_COMMIT:
        s->rx_result.commit_accepted=r->accepted;s->state=ATLAS_NE_FRAME_RX_RESULT;break;
    case ATLAS_NE_FRAME_RX_RESULT:
        if(!r->accepted)break; // known passive ACQUIRE refusal; next fresh token, finite budget
        s->rx_result.code=(uint8_t)(r->words[2]&15);s->rx_result.reason=(uint8_t)((r->words[2]>>4)&3);
        if((s->rx_result.code==7&&!s->rx_result.commit_accepted)||
           (s->rx_result.code==7&&s->rx_result.reason))return fault(s);
        s->rx_result.disposition=ATLAS_NE_RX_TERMINAL;s->state=ATLAS_NE_FRAME_RX_ACK;break;
    case ATLAS_NE_FRAME_RX_ACK:
        if(!r->accepted)return fault(s);
        return rx_done(s);
    case ATLAS_NE_FRAME_TX_DESCRIPTOR:
        if(!r->accepted)return tx_done(s); // known acquisition refusal, no handoff
        s->tx_result.descriptor.ticket=((uint64_t)r->words[1]<<32)|r->words[0];
        s->tx_result.descriptor.length=(uint16_t)r->words[2];s->length=s->tx_result.descriptor.length;
        s->state=ATLAS_NE_FRAME_TX_READ;break;
    case ATLAS_NE_FRAME_TX_READ:
        if(!r->accepted)return fault(s);
        s->state=ATLAS_NE_FRAME_TX_BYTE;break;
    case ATLAS_NE_FRAME_TX_BYTE:
        if(!r->accepted)break; // known passive ACQUIRE refusal, not replay of byte request
        s->frame[s->index]=(uint8_t)(r->words[2]>>16);
        if(++s->index==s->length)s->state=ATLAS_NE_FRAME_TX_RELEASE;
        else s->state=ATLAS_NE_FRAME_TX_READ;
        break;
    case ATLAS_NE_FRAME_TX_RELEASE:
        if(!r->accepted)return fault(s);
        s->state=ATLAS_NE_FRAME_TX_HANDOFF;break;
    case ATLAS_NE_FRAME_TX_COMPLETE:
        if(!r->accepted)return fault(s);
        s->tx_result.disposition=s->tx_outcome==ATLAS_NE_TX_DEFINITE_SUCCESS?ATLAS_NE_TX_LOCAL_SUCCESS:ATLAS_NE_TX_LOCAL_FAILURE;
        return tx_done(s);
    default:return fault(s);
    }
    return s->state;
}
atlas_ne_frame_state atlas_ne_frame_step(atlas_ne_frame_service*s,const atlas_ne_bus*b,uint64_t generation,uint64_t session){
    if(!s)return ATLAS_NE_FRAME_FAULT;
    if(!((s->state>=ATLAS_NE_FRAME_RX_BEGIN&&s->state<=ATLAS_NE_FRAME_RX_ACK)||
         (s->state>=ATLAS_NE_FRAME_TX_DESCRIPTOR&&s->state<=ATLAS_NE_FRAME_TX_COMPLETE)))return s->state;
    if(!b||!b->exchange||generation!=s->generation||session!=s->session||!s->remaining)return fault(s);
    s->remaining--;
    if(s->state==ATLAS_NE_FRAME_TX_HANDOFF)return s->state; // explicit caller decision only
    if((s->lanes.state==ATLAS_NE_LANE_IDLE||s->lanes.state==ATLAS_NE_LANE_DONE)&&!prepare(s))return fault(s);
    atlas_ne_lane_state state=atlas_ne_lane_step(&s->lanes,b,generation,session);
    if(state==ATLAS_NE_LANE_FAULT)return fault(s);
    if(state!=ATLAS_NE_LANE_DONE)return s->state;
    atlas_ne_lane_result r;
    if(!atlas_ne_lane_get(&s->lanes,&r))return fault(s);
    return after_lane(s,&r);
}
bool atlas_ne_frame_get_rx(const atlas_ne_frame_service*s,atlas_ne_rx_result*out){
    if(!s||!out||s->state!=ATLAS_NE_FRAME_RX_DONE)return false;
    *out=s->rx_result;return true;
}
