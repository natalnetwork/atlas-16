#include "atlas_linux_protected_mouse.h"
#include <assert.h>
#include <stdio.h>
#include <stddef.h>
static int emitted(void *p,uint16_t x,uint16_t y,uint16_t b){(void)p;(void)x;(void)y;(void)b;assert(0);return -1;}
int main(void)
{
 const char *bad[]={NULL,"","/dev/input/event","/dev/input/event-1","/dev/input/event0/","/dev/input/event1234567","/dev/input/by-id/event0","/dev/input/../input/event1","/dev/null"};
 for(size_t i=0;i<sizeof bad/sizeof bad[0];i++)assert(!atlas_linux_protected_mouse_path(bad[i]));
 assert(atlas_linux_protected_mouse_path("/dev/input/event0")&&atlas_linux_protected_mouse_path("/dev/input/event123456"));
 atlas_linux_protected_mouse m=ATLAS_LINUX_PROTECTED_MOUSE_INIT;
 assert(atlas_linux_protected_mouse_open(&m,"/dev/null",emitted,NULL)==-1&&m.fd==-1);
 assert(atlas_linux_protected_mouse_poll(&m)==-1&&atlas_linux_protected_mouse_close(&m)==-1);
 puts("PASS 13 explicit relative pointer node validation cases; no physical input accessed");return 0;
}
