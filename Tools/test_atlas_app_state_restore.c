/* Pure bounded file -> typed state test fixture. No file/device/MMIO authority. */
#include "atlas_app_state_codec.h"
#include <assert.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
static uint16_t u16(const uint8_t *b) {
    return (uint16_t)((uint16_t)b[0] | (uint16_t)((uint16_t)b[1]<<8));
}
int main(void) {
    uint8_t h[4],image[4096],payload[128];
    atlas_app_restore_result z=atlas_app_state_decode(NULL,0,NULL,0);
    assert(z.status&&z.kind==0&&z.length==0);
    for(size_t i=0;i<sizeof z.data;i++)assert(!z.data[i]);
    while(fread(h,1,sizeof h,stdin)==sizeof h){
        size_t a=u16(h),b=u16(h+2);
        if(a>sizeof image||b>sizeof payload||fread(image,1,a,stdin)!=a||fread(payload,1,b,stdin)!=b)return 2;
        z=atlas_app_state_decode(image,a,payload,b);
        if(!z.status){
            atlas_app_state_result r=atlas_app_state_encode(image,a,z.data,z.length);
            assert(!r.status&&r.kind==z.kind&&r.length==b&&memcmp(r.data,payload,b)==0);
        }
        printf("%u %u %u ",(unsigned)z.status,(unsigned)z.kind,(unsigned)z.length);
        for(size_t i=0;i<sizeof z.data;i++)printf("%02x",(unsigned)z.data[i]);
        putchar('\n');
    }
    return feof(stdin)?0:3;
}
