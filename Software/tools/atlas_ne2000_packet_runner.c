#include "atlas_ne2000_packet_runner.h"

static bool same_request(const atlas_ne_packet_request*a,const atlas_ne_packet_request*b){
    return a->data==b->data&&a->index==b->index&&a->op==b->op&&a->token==b->token&&
           a->session==b->session&&a->lane==b->lane;
}
static bool same_response(const atlas_ne_packet_response*a,const atlas_ne_packet_response*b){
    return a->data==b->data&&a->index==b->index&&a->op==b->op&&a->token==b->token&&
           a->session==b->session&&a->lane==b->lane&&a->accepted==b->accepted&&a->result==b->result;
}
static atlas_ne_run_state fault(atlas_ne_packet_runner*r,atlas_ne_result e){
    r->error=e;r->state=ATLAS_NE_RUN_FAULT;return r->state;
}
bool atlas_ne_runner_begin(atlas_ne_packet_runner*r,uint64_t generation,uint64_t session,
                           const atlas_ne_packet_request*q,uint32_t step_budget){
    uint32_t words[6];
    if(!r||!q||!generation||!session||q->session!=session||!step_budget||
       (r->state!=ATLAS_NE_RUN_IDLE&&r->state!=ATLAS_NE_RUN_DONE)||
       (r->state==ATLAS_NE_RUN_DONE&&(r->generation!=generation||r->session!=session))||
       atlas_ne_packet_encode(q,words)!=ATLAS_NE_OK)return false;
    atlas_ne_packet_request request=*q;
    *r=(atlas_ne_packet_runner){.state=ATLAS_NE_RUN_BEGIN,.generation=generation,.session=session,
        .steps_remaining=step_budget,.request=request,.error=ATLAS_NE_OK};
    return true;
}
atlas_ne_run_state atlas_ne_runner_step(atlas_ne_packet_runner*r,const atlas_ne_bus*b,
                                        uint64_t generation,uint64_t session){
    if(!r)return ATLAS_NE_RUN_FAULT;
    if(r->state==ATLAS_NE_RUN_IDLE||r->state==ATLAS_NE_RUN_DONE||r->state==ATLAS_NE_RUN_FAULT)return r->state;
    // Lease/provider continuity is supplied independently, not inferred from
    // a packet or from this generation number. No I/O after a mismatch.
    if(!b||!b->exchange||generation!=r->generation||session!=r->session||!r->steps_remaining)
        return fault(r,ATLAS_NE_UNCERTAIN);
    r->steps_remaining--;
    atlas_ne_packet_view v={0};atlas_ne_result e;
    switch(r->state){
    case ATLAS_NE_RUN_BEGIN:
        e=atlas_ne_packet_capture(b,&v);
        if(e!=ATLAS_NE_OK)return fault(r,e);
        if(v.state!=0)return fault(r,ATLAS_NE_REFUSED);
        // Intent is staged exactly once; ambiguous submit is observed,
        // never replayed. A matching idle history cannot prove acceptance.
        e=atlas_ne_packet_submit(b,&r->request);
        if(e!=ATLAS_NE_OK&&e!=ATLAS_NE_UNCERTAIN)return fault(r,e);
        r->state=ATLAS_NE_RUN_WAIT;break;
    case ATLAS_NE_RUN_WAIT:
        e=atlas_ne_packet_capture(b,&v);
        if(e!=ATLAS_NE_OK)return fault(r,e);
        if(!v.has_request||!same_request(&v.request,&r->request))return fault(r,ATLAS_NE_UNCERTAIN);
        if(v.state==1)break;
        if(v.state!=2||!v.response_valid)return fault(r,ATLAS_NE_UNCERTAIN);
        r->reply=v;r->state=ATLAS_NE_RUN_ACK;break;
    case ATLAS_NE_RUN_ACK:
        // Driver re-observes the entire live response and checks identity
        // before consuming any owner. This is not an Ethernet TX ACK.
        e=atlas_ne_packet_ack(b,&r->reply);
        if(e==ATLAS_NE_UNCERTAIN){r->state=ATLAS_NE_RUN_ACK_CHECK;break;}
        if(e!=ATLAS_NE_OK)return fault(r,e);
        r->state=ATLAS_NE_RUN_DONE;break;
    case ATLAS_NE_RUN_ACK_CHECK:
        e=atlas_ne_packet_capture(b,&v);
        if(e!=ATLAS_NE_OK)return fault(r,e);
        // IDLE retaining the exact response after our one ACK, under the
        // same uninterrupted exclusive lease, proves local retirement only.
        // A live REPLY, LOST, reset, changed history or lost lease does not.
        if(v.state!=0||!v.has_request||!v.response_valid||
           !same_request(&v.request,&r->request)||!same_response(&v.response,&r->reply.response))
            return fault(r,ATLAS_NE_UNCERTAIN);
        r->state=ATLAS_NE_RUN_DONE;break;
    default:return fault(r,ATLAS_NE_INVALID);
    }
    return r->state;
}
bool atlas_ne_runner_result(const atlas_ne_packet_runner*r,atlas_ne_packet_response*out){
    if(!r||!out||r->state!=ATLAS_NE_RUN_DONE||!r->reply.response_valid)return false;
    *out=r->reply.response;return true;
}
