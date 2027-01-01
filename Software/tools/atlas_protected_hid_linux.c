#define _POSIX_C_SOURCE 200809L
#include "atlas_protected_hid_linux.h"
#include "atlas_linux_keyboard.h"
#include "atlas_linux_protected_mouse.h"
#include <string.h>
#include <errno.h>
#include <time.h>
#include <stddef.h>
static bool canonical(const char*p){
 // Underlying adapters validate grammar, length and character device.
 // Reject leading zero aliases before claiming the exclusive loader.
 const size_t n=sizeof("/dev/input/event")-1;
 return p[n]!='0'||p[n+1]=='\0';
}
bool atlas_protected_hid_linux_paths(const char *keyboard,const char *mouse){
 return atlas_linux_keyboard_path(keyboard)&&canonical(keyboard)&&
    (!mouse||(atlas_linux_protected_mouse_path(mouse)&&canonical(mouse)&&strcmp(keyboard,mouse)));
}
struct selected {
 const char *keyboard_path,*mouse_path;
 atlas_linux_keyboard keyboard;atlas_linux_protected_mouse mouse;
 int (*stop)(void*);void *stop_context;
};
static int ms(void *p,uint64_t *v){
 (void)p;struct timespec t;
 if(clock_gettime(CLOCK_MONOTONIC,&t)||t.tv_sec<0||t.tv_nsec<0||t.tv_nsec>=1000000000L||
    (uint64_t)t.tv_sec>UINT64_MAX/1000u)return -1;
 *v=(uint64_t)t.tv_sec*1000u+(uint64_t)t.tv_nsec/1000000u;return 0;
}
static int wait_ms(void*p,unsigned n){
 struct selected*s=p;if(n>20)return -1;
 struct timespec t={0,(long)n*1000000L};
 if(nanosleep(&t,NULL)==0)return 0;
 // An explicit stop interrupted the idle sleep. Do not retry; let the
 // serialized session observe stop and request its terminal withdrawal.
 return errno==EINTR&&s->stop(s->stop_context)==1?0:-1;
}
static int stopped(void*p){struct selected*s=p;return s->stop(s->stop_context);}
static int open_sources(void*p,atlas_keyboard_emit key,atlas_protected_mouse_emit pointer,void*ctx){
 struct selected*s=p;
 if(atlas_linux_keyboard_open(&s->keyboard,s->keyboard_path,key,ctx))return -1;
 if(s->mouse_path&&atlas_linux_protected_mouse_open(&s->mouse,s->mouse_path,pointer,ctx))return -1;
 return 0;
}
static int poll_sources(void*p){
 struct selected*s=p;
 if(atlas_linux_keyboard_poll(&s->keyboard))return -1;
 if(s->mouse_path&&atlas_linux_protected_mouse_poll(&s->mouse))return -1;
 return 0;
}
static int close_sources(void*p){
 struct selected*s=p;int r=0;
 if(s->keyboard.fd>=0&&atlas_linux_keyboard_close(&s->keyboard))r=-1;
 if(s->mouse.fd>=0&&atlas_linux_protected_mouse_close(&s->mouse))r=-1;
 return r;
}
enum atlas_hid_session_result atlas_protected_hid_linux_run(atlas_kio_client*kio,
 const uint8_t*image,size_t size,const uint8_t pin[32],const char*keyboard,const char*mouse,
 int(*stop)(void*),void*ctx)
{
 if(!stop||!atlas_protected_hid_linux_paths(keyboard,mouse))return ATLAS_HID_SESSION_BAD_INPUT;
 struct selected s={.keyboard_path=keyboard,.mouse_path=mouse,.keyboard=ATLAS_LINUX_KEYBOARD_INIT,
   .mouse=ATLAS_LINUX_PROTECTED_MOUSE_INIT,.stop=stop,.stop_context=ctx};
 atlas_hid_session_ops ops={&s,ms,wait_ms,stopped,open_sources,poll_sources,close_sources};
 return atlas_protected_hid_session_run(kio,image,size,pin,&ops);
}
