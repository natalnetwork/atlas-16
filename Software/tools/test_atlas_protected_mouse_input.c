#include "atlas_protected_mouse_input.h"
#include <assert.h>
#include <stdio.h>
#include <limits.h>
struct sink {unsigned n;uint16_t x,y,b;bool fail;};
static int emit(void *p,uint16_t x,uint16_t y,uint16_t b)
{struct sink *s=p;s->n++;s->x=x;s->y=y;s->b=b;return s->fail?-1:0;}
int main(void)
{
 atlas_protected_mouse_input m=ATLAS_PROTECTED_MOUSE_INPUT_INIT;struct sink s={0};unsigned checks=0;
 #define CK(x) do{assert(x);checks++;}while(0)
 #define EVENT(t,c,v) CK(atlas_protected_mouse_event(&m,t,c,v)==0)
 #define REPORT() EVENT(EV_SYN,SYN_REPORT,0)
 CK(atlas_protected_mouse_attach(&m,emit,&s,1)==0&&s.n==1&&s.x==427&&s.y==240&&s.b==0x8000);
 EVENT(EV_KEY,BTN_LEFT,1);REPORT();CK(s.n==1);
 EVENT(EV_KEY,BTN_LEFT,0);EVENT(EV_KEY,BTN_LEFT,1);
 EVENT(EV_REL,REL_X,100);EVENT(EV_REL,REL_Y,-200);CK(s.n==1);
 REPORT();CK(s.n==2&&s.x==527&&s.y==40&&s.b==0x8001);
 EVENT(EV_REL,REL_X,INT_MAX);EVENT(EV_REL,REL_Y,INT_MIN);EVENT(EV_KEY,BTN_RIGHT,1);REPORT();
 CK(s.n==3&&s.x==853&&s.y==0&&s.b==0x8003);
 EVENT(EV_SYN,SYN_DROPPED,0);CK(s.n==4&&s.b==0);
 EVENT(EV_SYN,SYN_DROPPED,0);EVENT(EV_REL,REL_X,-300);EVENT(EV_KEY,BTN_MIDDLE,1);CK(s.n==4);
 CK(atlas_protected_mouse_event(&m,EV_SYN,SYN_REPORT,0)==2);
 CK(atlas_protected_mouse_resync(&m,4)==0&&s.n==5&&s.x==853&&s.y==0&&s.b==0x8000);
 EVENT(EV_KEY,BTN_MIDDLE,1);REPORT();CK(s.n==5);
 EVENT(EV_KEY,BTN_MIDDLE,0);EVENT(EV_KEY,BTN_MIDDLE,1);EVENT(EV_KEY,BTN_SIDE,1);REPORT();CK(s.b==0x800c);
 CK(atlas_protected_mouse_disconnect(&m)==0&&s.b==0);CK(atlas_protected_mouse_disconnect(&m)==-1);
 m=(atlas_protected_mouse_input)ATLAS_PROTECTED_MOUSE_INPUT_INIT;s.fail=true;CK(atlas_protected_mouse_attach(&m,emit,&s,0)==-1&&m.faulted);
 unsigned n=s.n;CK(atlas_protected_mouse_event(&m,EV_SYN,SYN_REPORT,0)==-1&&s.n==n);CK(atlas_protected_mouse_disconnect(&m)==-1&&s.n==n);
 printf("PASS %u atomic native relative pointer checks; no device access\n",checks);return 0;
}
