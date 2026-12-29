#include "atlas_ne2000_offline_loop.h"
#include <string.h>

bool atlas_ne_loop_init(atlas_ne_offline_loop*l,uint64_t generation,uint64_t session){
    if(!l||!generation||!session||l->generation||l->session||l->faulted||l->occupied)return false;
    *l=(atlas_ne_offline_loop){.generation=generation,.session=session};return true;
}
static bool live(atlas_ne_offline_loop*l,const atlas_ne_frame_service*s,uint64_t generation,uint64_t session){
    if(!l||!s||!l->generation||!l->session||l->faulted)return false;
    if(generation!=l->generation||session!=l->session||generation!=s->generation||session!=s->session){
        l->faulted=true;return false;
    }
    if(s->state==ATLAS_NE_FRAME_FAULT){l->faulted=true;return false;}
    return true;
}
bool atlas_ne_loop_start_tx(atlas_ne_offline_loop*l,atlas_ne_frame_service*s,uint64_t generation,uint64_t session,uint32_t budget){
    return live(l,s,generation,session)&&!l->occupied&&atlas_ne_frame_start_tx(s,budget);
}
atlas_ne_loop_result atlas_ne_loop_from_tx(atlas_ne_offline_loop*l,atlas_ne_frame_service*s,uint64_t generation,uint64_t session){
    if(!live(l,s,generation,session))return l&&l->faulted?ATLAS_NE_LOOP_FAULT:ATLAS_NE_LOOP_REFUSED;
    if(l->occupied)return ATLAS_NE_LOOP_BUSY;
    atlas_ne_tx_descriptor desc;
    if(!atlas_ne_frame_copy_tx(s,generation,session,l->bytes,sizeof(l->bytes),&desc))return ATLAS_NE_LOOP_REFUSED;
    if(!desc.ticket||desc.ticket<=l->high_ticket||desc.length<ATLAS_NE_MIN_FRAME||desc.length>ATLAS_NE_MAX_FRAME){
        memset(l->bytes,0,sizeof(l->bytes));l->faulted=true;return ATLAS_NE_LOOP_FAULT;
    }
    // This local queue is the entire diagnostic sink: accepting a private
    // copy is definitive for this offline queue, NOT wire delivery.
    l->ticket=l->high_ticket=desc.ticket;l->length=desc.length;l->occupied=true;
    if(!atlas_ne_frame_record_tx(s,generation,session,desc.ticket,ATLAS_NE_TX_DEFINITE_SUCCESS)){
        // If a concurrent/broken provider invalidated ownership, never
        // erase an already accepted local effect or fabricate completion.
        l->faulted=true;return ATLAS_NE_LOOP_FAULT;
    }
    return ATLAS_NE_LOOP_QUEUED;
}
atlas_ne_loop_result atlas_ne_loop_to_rx(atlas_ne_offline_loop*l,atlas_ne_frame_service*s,uint64_t generation,uint64_t session,uint32_t budget){
    if(!live(l,s,generation,session))return l&&l->faulted?ATLAS_NE_LOOP_FAULT:ATLAS_NE_LOOP_REFUSED;
    if(!budget)return ATLAS_NE_LOOP_REFUSED;
    if(!l->occupied)return ATLAS_NE_LOOP_EMPTY;
    if(s->rx_sequence==UINT64_MAX){l->faulted=true;return ATLAS_NE_LOOP_FAULT;}
    if(!atlas_ne_frame_queue_rx(s,l->bytes,l->length,budget))return ATLAS_NE_LOOP_BUSY;
    // RX owns a copy now; even if that later faults, never replay the queue.
    l->occupied=false;l->ticket=0;l->length=0;memset(l->bytes,0,sizeof(l->bytes));
    return ATLAS_NE_LOOP_TRANSFERRED;
}
