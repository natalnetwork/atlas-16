#include "atlas_ne2000_lane_service.h"
#include <string.h>

/* Command and view operations deliberately share a single packet runner. */
enum {BEGIN,WRITE,SUBMIT,QUERY,ACK,ACQUIRE,READ,RELEASE};
static atlas_ne_lane_state fault(atlas_ne_lane_service*s){s->state=ATLAS_NE_LANE_FAULT;return s->state;}
bool atlas_ne_lane_init(atlas_ne_lane_service*s,uint64_t generation,uint64_t session){
    if(!s||!generation||!session||s->generation||s->session||s->state!=ATLAS_NE_LANE_IDLE)return false;
    *s=(atlas_ne_lane_service){.generation=generation,.session=session};return true;
}
static bool ready(const atlas_ne_lane_service*s,unsigned lane,uint32_t budget){
    return s&&s->generation&&s->session&&budget&&lane<5&&s->highwater[lane]!=UINT64_MAX&&
        (s->state==ATLAS_NE_LANE_IDLE||s->state==ATLAS_NE_LANE_DONE);
}
static void start(atlas_ne_lane_service*s,unsigned lane,uint32_t budget,atlas_ne_lane_state state,unsigned phase){
    s->lane=(uint8_t)lane;s->token=++s->highwater[lane];s->remaining=budget;s->state=state;s->phase=(uint8_t)phase;
    s->index=0;s->verdict=0;s->result=(atlas_ne_lane_result){0};
    memset(s->words,0,sizeof(s->words));
}
bool atlas_ne_lane_command(atlas_ne_lane_service*s,unsigned lane,const uint32_t*w,unsigned count,uint32_t budget){
    if(lane>1||!w||count!=(lane==0?4u:3u)||!ready(s,lane,budget)||
       (lane==0?(w[3]>>12):(w[2]>>19)))return false;
    uint32_t copy[4]={0};memcpy(copy,w,count*sizeof(*w));
    start(s,lane,budget,ATLAS_NE_LANE_COMMAND,BEGIN);memcpy(s->words,copy,sizeof(copy));s->word_count=(uint8_t)count;
    return true;
}
bool atlas_ne_lane_view(atlas_ne_lane_service*s,unsigned lane,uint64_t expected_key,uint16_t expected_index,uint32_t budget){
    if(lane<2||lane>4||!ready(s,lane,budget)||((lane==2||lane==4)&&!expected_key)||
       (lane==4?expected_index>=1514:expected_index!=0))return false;
    start(s,lane,budget,ATLAS_NE_LANE_VIEW,ACQUIRE);s->expected_key=expected_key;s->expected_index=expected_index;s->word_count=3;
    return true;
}
static bool valid_view(const atlas_ne_lane_service*s){
    uint64_t key=((uint64_t)s->words[1]<<32)|s->words[0];uint32_t attr=s->words[2];
    if(!key||(s->expected_key&&key!=s->expected_key))return false;
    switch(s->lane){
    case 2:return !(attr>>6)&&(attr&15)<=10&&((attr>>4)&3)<=2;
    case 3:return attr>=60&&attr<=1514;
    case 4:return !(attr>>24)&&(attr&0xffff)==s->expected_index;
    default:return false;
    }
}
static bool prepare(atlas_ne_lane_service*s){
    atlas_ne_packet_request q={.session=s->session,.lane=s->lane,.token=s->token};
    switch(s->phase){
    case BEGIN:case ACQUIRE:q.op=0;break;
    case WRITE:q.op=1;q.index=s->index;q.data=s->words[s->index];break;
    case SUBMIT:case RELEASE:q.op=2;break;
    case QUERY:q.op=8;break;
    case ACK:q.op=3;break;
    case READ:q.op=1;q.index=s->index;break;
    default:return false;
    }
    return atlas_ne_runner_begin(&s->runner,s->generation,s->session,&q,s->remaining+1);
}
static atlas_ne_lane_state after_reply(atlas_ne_lane_service*s,const atlas_ne_packet_response*r){
    // The packet runner has already retired the exact local response.
    // Observe the lane verdict; no replay of a possibly accepted word.
    if(s->phase==QUERY){
        if(r->data)return fault(s);
        if(!r->accepted){if(r->result)return fault(s);return s->state;} // passive poll only
        if(r->result!=1&&r->result!=2)return fault(s);
        s->verdict=r->result;s->phase=ACK;return s->state;
    }
    if(r->result||(s->phase!=READ&&r->data))return fault(s);
    if(s->phase==ACQUIRE&&!r->accepted){s->state=ATLAS_NE_LANE_DONE;return s->state;}
    if(!r->accepted)return fault(s);
    switch(s->phase){
    case BEGIN:s->phase=WRITE;break;
    case WRITE:if(++s->index==s->word_count)s->phase=SUBMIT;break;
    case SUBMIT:s->phase=QUERY;break;
    case ACK:s->result.verdict=s->verdict;s->result.accepted=s->verdict==1;s->state=ATLAS_NE_LANE_DONE;break;
    case ACQUIRE:s->phase=READ;break;
    case READ:
        s->words[s->index]=r->data;
        if(++s->index==3){if(!valid_view(s))return fault(s);s->phase=RELEASE;}
        break;
    case RELEASE:
        memcpy(s->result.words,s->words,sizeof(s->result.words));s->result.accepted=true;s->state=ATLAS_NE_LANE_DONE;break;
    default:return fault(s);
    }
    return s->state;
}
atlas_ne_lane_state atlas_ne_lane_step(atlas_ne_lane_service*s,const atlas_ne_bus*b,uint64_t generation,uint64_t session){
    if(!s)return ATLAS_NE_LANE_FAULT;
    if(s->state!=ATLAS_NE_LANE_COMMAND&&s->state!=ATLAS_NE_LANE_VIEW)return s->state;
    if(generation!=s->generation||session!=s->session||!s->remaining||!b||!b->exchange)return fault(s);
    s->remaining--;
    if((s->runner.state==ATLAS_NE_RUN_IDLE||s->runner.state==ATLAS_NE_RUN_DONE)&&!prepare(s))return fault(s);
    atlas_ne_run_state state=atlas_ne_runner_step(&s->runner,b,generation,session);
    if(state==ATLAS_NE_RUN_FAULT)return fault(s);
    if(state!=ATLAS_NE_RUN_DONE)return s->state;
    atlas_ne_packet_response response;
    if(!atlas_ne_runner_result(&s->runner,&response))return fault(s);
    return after_reply(s,&response);
}
bool atlas_ne_lane_get(const atlas_ne_lane_service*s,atlas_ne_lane_result*out){
    if(!s||!out||s->state!=ATLAS_NE_LANE_DONE)return false;
    *out=s->result;return true;
}
