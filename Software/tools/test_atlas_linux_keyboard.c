#include "atlas_linux_keyboard.h"
#include <assert.h>
#include <stdio.h>
static int emit(void *ctx,uint16_t key){(void)ctx;(void)key;assert(!"must not emit for invalid device");return -1;}
int main(void){
 const char *invalid[]={NULL,"","/dev/input/event","/dev/input/event-1","/dev/input/event1/","/dev/input/event1/../event2","/dev/input/event1234567","/dev/input/by-id/event1","/dev/null","/tmp/event0","/dev/input/event1a"};
 for(unsigned i=0;i<sizeof invalid/sizeof invalid[0];i++){assert(!atlas_linux_keyboard_path(invalid[i]));atlas_linux_keyboard k=ATLAS_LINUX_KEYBOARD_INIT;assert(atlas_linux_keyboard_open(&k,invalid[i],emit,NULL)==-1&&k.fd==-1);}
 assert(atlas_linux_keyboard_path("/dev/input/event0"));assert(atlas_linux_keyboard_path("/dev/input/event999999"));
 puts("PASS 13 explicit keyboard path and no-device open cases; no physical input accessed");return 0;
}
