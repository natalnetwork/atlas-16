#include "atlas_terminal_input.h"
static uint64_t later(uint64_t now,unsigned delta){return UINT64_MAX-now<delta?UINT64_MAX:now+delta;}
static int push(atlas_terminal_input *t,uint16_t k){
    if(t->count==ATLAS_TERM_QUEUE){t->faulted=true;return -1;}
    t->queue[(t->head+t->count)%ATLAS_TERM_QUEUE]=k;++t->count;return 0;
}
static int advance(atlas_terminal_input *t,uint64_t now){
    if(!t||t->faulted||now<t->last_ms)return -1;
    t->last_ms=now;
    if(t->escape_state&&now>=t->escape_deadline){
        unsigned mode=t->escape_state;t->escape_state=0;t->escape_len=0;
        if(mode==1&&push(t,140))return -1;
    }
    return 0;
}
int atlas_terminal_feed(atlas_terminal_input *t,uint8_t c,uint64_t now){
    if(advance(t,now))return -1;
    if(t->escape_state==1){
        if(c=='['||c=='O'){
            t->escape_state=2;t->escape_len=0;t->escape_deadline=later(now,60);return 0;
        }
        t->escape_state=0;if(push(t,140))return -1;
    }else if(t->escape_state==2){
        if((c>=0x40&&c<=0x7e)||++t->escape_len>=16)t->escape_state=0;
        return 0;
    }
    if(c==27){t->escape_state=1;t->escape_deadline=later(now,ATLAS_TERM_ESC_MS);return 0;}
    if(c==10||c==13)return push(t,128);
    if(c==8||c==127)return push(t,129);
    if(c>=32&&c<=126)return push(t,c);
    return 0;
}
int atlas_terminal_tick(atlas_terminal_input *t,uint64_t now,atlas_terminal_emit emit,void *context){
    if(!emit||advance(t,now))return -1;
    if(now<t->deadline)return 0;
    if(t->current){
        if(emit(context,0)){t->faulted=true;return -1;}
        t->current=0;t->deadline=later(now,ATLAS_TERM_KEY_MS);return 0;
    }
    if(t->count){
        uint16_t k=t->queue[t->head];
        if(emit(context,k)){t->faulted=true;return -1;}
        t->head=(t->head+1)%ATLAS_TERM_QUEUE;--t->count;
        t->current=k;t->deadline=later(now,ATLAS_TERM_KEY_MS);
    }
    return 0;
}
