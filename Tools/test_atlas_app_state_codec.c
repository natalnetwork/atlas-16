/* Disposable stdin fixture for pure state conversion; no device or paths. */
#include "atlas_app_state_codec.h"
#include <assert.h>
#include <stdio.h>
#include <stdint.h>
static uint16_t u16(const uint8_t *b) {
    return (uint16_t)((uint16_t)b[0] | (uint16_t)((uint16_t)b[1]<<8));
}
int main(void) {
    uint8_t h[4],image[4096],state[512];
    atlas_app_state_result z=atlas_app_state_encode(NULL,0,NULL,0);
    assert(z.status!=0 && z.kind==0 && z.length==0 && z.reserved==0);
    for (size_t i=0;i<sizeof(z.data);i++) assert(z.data[i]==0);
    unsigned count=0;
    while (fread(h,1,sizeof(h),stdin)==sizeof(h)) {
        uint16_t n=u16(h),s=u16(h+2);
        if(n>sizeof(image)||s>sizeof(state))return 2;
        if(fread(image,1,n,stdin)!=n || fread(state,1,s,stdin)!=s)return 3;
        z=atlas_app_state_encode(image,n,state,s);
        printf("%u %u %u %u ",(unsigned)z.status,(unsigned)z.kind,(unsigned)z.length,(unsigned)z.reserved);
        for(size_t i=0;i<sizeof(z.data);i++)printf("%02x",(unsigned)z.data[i]);
        putchar('\n');
        if(++count>20000)return 4;
    }
    if(!feof(stdin))return 5;
    return 0;
}
