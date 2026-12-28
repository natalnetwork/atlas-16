#include "atlas_mouse_input.h"
#include <linux/input-event-codes.h>
static uint16_t saturate(uint16_t old,int32_t delta,uint16_t max){
    int64_t next=(int64_t)old+delta;
    return next<0?0:next>max?max:(uint16_t)next;
}
static int publish(atlas_mouse_input *m,uint16_t x,uint16_t y,uint16_t buttons){
    if(m->emit(m->context,x,y,buttons)){
        m->faulted=true;m->attached=false;return -1;
    }
    return 0;
}
static int connected(atlas_mouse_input *m,uint16_t b){
    if(publish(m,m->x,m->y,(uint16_t)(0x8000u|b)))return -1;
    m->committed_x=m->x;m->committed_y=m->y;m->buttons=m->committed_buttons=b;
    m->dirty=false;m->attached=true;m->dropped=false;m->resync_required=false;return 0;
}
int atlas_mouse_attach(atlas_mouse_input *m,atlas_mouse_emit emit,void *context,uint16_t buttons){
    if(!m||!emit||m->faulted||m->attached||buttons>15u)return -1;
    m->emit=emit;m->context=context;
    m->x=m->committed_x;m->y=m->committed_y;
    return connected(m,buttons);
}
int atlas_mouse_event(atlas_mouse_input *m,uint16_t type,uint16_t code,int32_t value){
    if(!m||m->faulted||!m->attached)return -1;
    if(m->resync_required)return 2;
    if(m->dropped){
        if(type==EV_SYN&&code==SYN_REPORT){m->resync_required=true;return 2;}
        return 0;
    }
    if(type==EV_SYN&&code==SYN_DROPPED){
        if(publish(m,m->committed_x,m->committed_y,0))return -1;
        m->dropped=true;m->dirty=false;
        m->x=m->committed_x;m->y=m->committed_y;m->buttons=0;
        return 0;
    }
    if(type==EV_REL){
        if(code==REL_X)m->x=saturate(m->x,value,853);
        else if(code==REL_Y)m->y=saturate(m->y,value,479);
    } else if(type==EV_KEY&&(value==0||value==1)){
        unsigned bit=code==BTN_LEFT?1u:code==BTN_RIGHT?2u:code==BTN_MIDDLE?4u:code==BTN_TOUCH?8u:0u;
        m->buttons=(uint16_t)(value?(m->buttons|bit):(m->buttons&~bit));
    }
    m->dirty=m->x!=m->committed_x||m->y!=m->committed_y||m->buttons!=m->committed_buttons;
    if(type==EV_SYN&&code==SYN_REPORT&&m->dirty)return connected(m,m->buttons);
    return 0;
}
int atlas_mouse_resync(atlas_mouse_input *m,uint16_t buttons){
    if(!m||!m->attached||m->faulted||!m->dropped||!m->resync_required||buttons>15u)return -1;
    return connected(m,buttons);
}
int atlas_mouse_disconnect(atlas_mouse_input *m){
    if(!m||m->faulted)return -1;
    if(!m->attached)return 0;
    if(!m->dropped&&publish(m,m->committed_x,m->committed_y,0))return -1;
    m->attached=false;m->dirty=false;m->dropped=false;m->resync_required=false;
    m->x=m->committed_x;m->y=m->committed_y;m->buttons=m->committed_buttons=0;
    return 0;
}
