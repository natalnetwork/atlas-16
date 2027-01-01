#include "../Software/tools/atlas_protected_hid_linux.h"
#include <assert.h>
#include <stdio.h>
int main(void){
 assert(atlas_protected_hid_linux_paths("/dev/input/event1",NULL));
 assert(atlas_protected_hid_linux_paths("/dev/input/event1","/dev/input/event2"));
 assert(!atlas_protected_hid_linux_paths(NULL,"/dev/input/event2"));
 assert(!atlas_protected_hid_linux_paths("/dev/input/event1","/dev/input/event1"));
 assert(!atlas_protected_hid_linux_paths("/dev/input/event01","/dev/input/event1"));
 assert(!atlas_protected_hid_linux_paths("/dev/input/event1",""));
 assert(!atlas_protected_hid_linux_paths("/dev/input/event1","/dev/input/by-id/event1"));
 assert(!atlas_protected_hid_linux_paths("/dev/mem",NULL));
 assert(!atlas_protected_hid_linux_paths("/dev/input/event1000000",NULL));
 assert(atlas_protected_hid_linux_run(NULL,NULL,0,NULL,"/dev/input/event1",NULL,NULL,NULL)==ATLAS_HID_SESSION_BAD_INPUT);
 puts("PASS 10 explicit Linux selection cases, no device accessed");return 0;
}
