#include "atlas_keyboard_input.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
struct sink {uint16_t last;unsigned calls;bool fail;};
static int emit(void *p,uint16_t v){struct sink *s=p;s->calls++;if(s->fail)return -1;s->last=v;return 0;}
static void set(uint8_t *b,unsigned n){b[n/8]|=(uint8_t)(1u<<(n%8));}
static unsigned checks;
static void event(atlas_keyboard_input *k,struct sink *s,unsigned key,int val,uint16_t expected){assert(atlas_keyboard_event(k,EV_KEY,key,val)==0);assert(s->last==expected);checks++;}
int main(void){
 atlas_keyboard_input k=ATLAS_KEYBOARD_INPUT_INIT;struct sink s={0};uint8_t held[ATLAS_KBD_BITMAP_BYTES]={0};
 set(held,KEY_A);set(held,KEY_LEFTSHIFT);assert(atlas_keyboard_attach(&k,emit,&s,held,false)==0&&s.last==0);checks++;
 event(&k,&s,KEY_A,2,0);event(&k,&s,KEY_A,1,0);event(&k,&s,KEY_A,0,0);
 event(&k,&s,KEY_A,1,'A');event(&k,&s,KEY_B,1,'B');event(&k,&s,KEY_A,2,'B');event(&k,&s,KEY_B,0,'A');event(&k,&s,KEY_RIGHTSHIFT,1,'A');event(&k,&s,KEY_LEFTSHIFT,0,'A');event(&k,&s,KEY_RIGHTSHIFT,0,'a');
 event(&k,&s,KEY_CAPSLOCK,1,'A');event(&k,&s,KEY_CAPSLOCK,1,'A');event(&k,&s,KEY_CAPSLOCK,2,'A');event(&k,&s,KEY_CAPSLOCK,0,'A');event(&k,&s,KEY_LEFTSHIFT,1,'a');event(&k,&s,KEY_A,0,0);event(&k,&s,KEY_1,1,'!');event(&k,&s,KEY_1,0,0);event(&k,&s,KEY_LEFTSHIFT,0,0);
 for(unsigned i=0;i<12;i++){static const unsigned f[]={KEY_F1,KEY_F2,KEY_F3,KEY_F4,KEY_F5,KEY_F6,KEY_F7,KEY_F8,KEY_F9,KEY_F10,KEY_F11,KEY_F12};event(&k,&s,f[i],1,141+i);event(&k,&s,f[i],0,0);}
 unsigned arrows[]={KEY_LEFT,KEY_UP,KEY_RIGHT,KEY_DOWN,KEY_HOME,KEY_END,KEY_PAGEUP,KEY_PAGEDOWN,KEY_INSERT,KEY_DELETE,KEY_ESC};for(unsigned i=0;i<sizeof arrows/sizeof arrows[0];i++){event(&k,&s,arrows[i],1,130+i);event(&k,&s,arrows[i],0,0);}
 event(&k,&s,KEY_ENTER,1,128);event(&k,&s,KEY_ENTER,0,0);event(&k,&s,KEY_TAB,1,9);event(&k,&s,KEY_TAB,0,0);event(&k,&s,KEY_LEFTCTRL,1,0);event(&k,&s,KEY_LEFTCTRL,0,0);
 event(&k,&s,KEY_C,1,'C');assert(!atlas_keyboard_event(&k,EV_SYN,SYN_DROPPED,0)&&s.last==0);checks++;event(&k,&s,KEY_D,1,0);assert(atlas_keyboard_event(&k,EV_SYN,SYN_REPORT,0)==2);assert(atlas_keyboard_event(&k,EV_KEY,KEY_E,1)==2);checks+=2;
 memset(held,0,sizeof held);set(held,KEY_D);assert(!atlas_keyboard_resync(&k,held,false)&&s.last==0);checks++;event(&k,&s,KEY_D,1,0);event(&k,&s,KEY_D,0,0);event(&k,&s,KEY_D,1,'d');assert(!atlas_keyboard_disconnect(&k)&&s.last==0);checks++;
 assert(atlas_keyboard_event(&k,EV_KEY,KEY_A,1)==-1);checks++;
 memset(held,0,sizeof held);assert(!atlas_keyboard_attach(&k,emit,&s,held,false));s.fail=true;assert(atlas_keyboard_event(&k,EV_KEY,KEY_Z,1)==-1&&k.faulted);unsigned calls=s.calls;assert(atlas_keyboard_event(&k,EV_KEY,KEY_A,1)==-1&&s.calls==calls);assert(atlas_keyboard_attach(&k,emit,&s,held,false)==-1);checks+=3;
 printf("PASS keyboard typed projection %u checks, no replay after loss and terminal sink failure\n",checks);return 0;
}
