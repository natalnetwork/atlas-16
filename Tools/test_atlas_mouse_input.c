#include "atlas_mouse_input.h"
#include <assert.h>
#include <limits.h>
#include <linux/input-event-codes.h>
#include <stdio.h>
typedef struct { unsigned n; uint16_t x,y,b; int fail; } Sink;
static int emit(void *ctx,uint16_t x,uint16_t y,uint16_t b){
    Sink *s=ctx;s->n++;s->x=x;s->y=y;s->b=b;return s->fail;
}
int main(void){
    Sink s={0};atlas_mouse_input m=ATLAS_MOUSE_INPUT_INIT;
    assert(atlas_mouse_attach(&m,emit,&s,1)==0&&s.n==1&&s.x==427&&s.y==240&&s.b==0x8001);
    assert(atlas_mouse_event(&m,EV_REL,REL_X,INT_MAX)==0&&s.n==1);
    assert(atlas_mouse_event(&m,EV_REL,REL_Y,INT_MIN)==0&&s.n==1);
    assert(atlas_mouse_event(&m,EV_KEY,BTN_LEFT,0)==0&&s.n==1);
    assert(atlas_mouse_event(&m,EV_KEY,BTN_RIGHT,1)==0&&s.n==1);
    assert(atlas_mouse_event(&m,EV_SYN,SYN_REPORT,0)==0&&s.n==2&&s.x==853&&s.y==0&&s.b==0x8002);
    assert(atlas_mouse_event(&m,EV_REL,REL_WHEEL,1)==0);
    assert(atlas_mouse_event(&m,EV_KEY,BTN_RIGHT,2)==0);
    assert(atlas_mouse_event(&m,EV_SYN,SYN_REPORT,0)==0&&s.n==2);
    assert(atlas_mouse_event(&m,EV_REL,REL_X,-20)==0);
    assert(atlas_mouse_event(&m,EV_SYN,SYN_DROPPED,0)==0&&s.n==3&&s.x==853&&s.b==0);
    assert(atlas_mouse_resync(&m,1)!=0&&s.n==3);
    assert(atlas_mouse_event(&m,EV_KEY,BTN_LEFT,1)==0);
    assert(atlas_mouse_event(&m,EV_REL,REL_Y,400)==0);
    assert(atlas_mouse_event(&m,EV_SYN,SYN_REPORT,0)==2&&s.n==3);
    assert(atlas_mouse_event(&m,EV_REL,REL_X,-5)==2);
    assert(atlas_mouse_resync(&m,16)!=0&&s.n==3);
    assert(atlas_mouse_resync(&m,1)==0&&s.n==4&&s.x==853&&s.y==0&&s.b==0x8001);
    assert(atlas_mouse_event(&m,EV_REL,REL_Y,INT_MAX)==0);
    assert(atlas_mouse_event(&m,EV_KEY,BTN_LEFT,0)==0);
    assert(atlas_mouse_event(&m,EV_SYN,SYN_REPORT,0)==0&&s.n==5&&s.y==479&&s.b==0x8000);
    assert(atlas_mouse_disconnect(&m)==0&&s.n==6&&s.b==0);
    assert(atlas_mouse_disconnect(&m)==0&&s.n==6);
    assert(atlas_mouse_attach(&m,emit,&s,0)==0&&s.n==7&&s.y==479&&s.b==0x8000);
    s.fail=1;assert(atlas_mouse_event(&m,EV_KEY,BTN_LEFT,1)==0);
    assert(atlas_mouse_event(&m,EV_SYN,SYN_REPORT,0)==-1&&s.n==8);
    assert(atlas_mouse_disconnect(&m)==-1&&s.n==8);
    assert(atlas_mouse_attach(&m,emit,&s,0)==-1&&s.n==8);
    puts("PASS native evdev frame decoder: saturation, atomic SYN_REPORT, dropped frame resync, reconnect, fail closed");return 0;
}
