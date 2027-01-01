#include "atlas_protected_mouse_input.h"
#include <stddef.h>
// Buttons are native left/right/middle/side; connected is bit 15.
static uint16_t bit_for(uint16_t code)
{
 switch(code){case BTN_LEFT:return 1;case BTN_RIGHT:return 2;case BTN_MIDDLE:return 4;case BTN_SIDE:return 8;default:return 0;}
}
static uint16_t move(uint16_t v,int32_t d,uint16_t upper)
{
 int64_t n=(int64_t)v+d;
 return n<0?0:n>upper?upper:(uint16_t)n;
}
static int publish(atlas_protected_mouse_input *m,uint16_t x,uint16_t y,uint16_t b)
{
 if(m->emit(m->context,x,y,b)){m->faulted=true;m->attached=false;return -1;}
 return 0;
}
int atlas_protected_mouse_attach(atlas_protected_mouse_input *m,atlas_protected_mouse_emit emit,void *ctx,uint16_t held)
{
 if(!m||!emit||held>15||m->attached||m->faulted)return -1;
 *m=(atlas_protected_mouse_input){.emit=emit,.context=ctx,.x=427,.y=240,.pending_x=427,.pending_y=240,.suppress=held,.attached=true};
 return publish(m,427,240,0x8000);
}
int atlas_protected_mouse_event(atlas_protected_mouse_input *m,uint16_t type,uint16_t code,int32_t value)
{
 if(!m||!m->attached||m->faulted||m->resync_required)return -1;
 if(type==EV_SYN&&code==SYN_DROPPED){
  if(!m->dropped&&publish(m,0,0,0))return -1;
  m->dropped=true;m->buttons=m->pending_buttons=0;m->pending_x=m->x;m->pending_y=m->y;return 0;
 }
 if(m->dropped){
  if(type==EV_SYN&&code==SYN_REPORT){m->resync_required=true;return 2;}
  return 0;
 }
 if(type==EV_REL){
  if(code==REL_X)m->pending_x=move(m->pending_x,value,853);
  if(code==REL_Y)m->pending_y=move(m->pending_y,value,479);
 }else if(type==EV_KEY){
  uint16_t bit=bit_for(code);
  if(bit&&value==0){m->suppress&=(uint16_t)~bit;m->pending_buttons&=(uint16_t)~bit;}
  else if(bit&&value==1&&!(m->suppress&bit))m->pending_buttons|=bit;
 }else if(type==EV_SYN&&code==SYN_REPORT){
  if(m->x!=m->pending_x||m->y!=m->pending_y||m->buttons!=m->pending_buttons){
   if(publish(m,m->pending_x,m->pending_y,0x8000u|m->pending_buttons))return -1;
   m->x=m->pending_x;m->y=m->pending_y;m->buttons=m->pending_buttons;
  }
 }
 return 0;
}
int atlas_protected_mouse_resync(atlas_protected_mouse_input *m,uint16_t held)
{
 if(!m||!m->attached||m->faulted||!m->resync_required||held>15)return -1;
 m->pending_x=m->x;m->pending_y=m->y;m->buttons=m->pending_buttons=0;m->suppress=held;
 m->dropped=m->resync_required=false;
 return publish(m,m->x,m->y,0x8000u);
}
int atlas_protected_mouse_disconnect(atlas_protected_mouse_input *m)
{
 if(!m||m->faulted||!m->attached)return -1;
 m->attached=false;
 return publish(m,0,0,0);
}
