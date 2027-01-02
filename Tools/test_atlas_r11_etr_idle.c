#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "atlas_r11_etr_idle.h"
int main(void)
{
    struct atlas_r11_etr_sample a={.clock_enable=0x30,.misc_reset=0,.mpu_reset=2,
       .component={0x0d,0x90,0x05,0xb1},.devid=0x1240,.integration=0,.control=0,.status=0x0c}, b=a;
    unsigned tests=0,i,j;
    assert(atlas_r11_etr_idle(&a,&b));tests++;
    assert(!atlas_r11_etr_idle(0,&b));tests++;
    assert(!atlas_r11_etr_idle(&a,0));tests++;
    for(i=0;i<sizeof(a)/sizeof(__u32);i++)for(j=0;j<32;j++){
        __u32 v[sizeof(a)/sizeof(__u32)];
        memcpy(v,&a,sizeof a);v[i]^=1u<<j;memcpy(&b,v,sizeof b);
        assert(!atlas_r11_etr_idle(&a,&b));tests++;
    }
    for(i=0;i<4;i++){b=a;b.component[i]^=1;assert(!atlas_r11_etr_idle(&b,&b));tests++;}
    b=a;b.clock_enable&=~(1u<<4);assert(!atlas_r11_etr_idle(&b,&b));tests++;
    b=a;b.clock_enable&=~(1u<<5);assert(!atlas_r11_etr_idle(&b,&b));tests++;
    for(i=13;i<=15;i++){b=a;b.misc_reset|=1u<<i;assert(!atlas_r11_etr_idle(&b,&b));tests++;}
    b=a;b.mpu_reset=0;assert(!atlas_r11_etr_idle(&b,&b));tests++;
    for(i=0;i<32;i++){b=a;b.control=1u<<i;assert(!atlas_r11_etr_idle(&b,&b));tests++;}
    for(i=0;i<32;i++){b=a;b.integration=1u<<i;assert(!atlas_r11_etr_idle(&b,&b));tests++;}
    for(i=0;i<4;i++)if(i!=1){b=a;b.devid=(a.devid&~0xc0u)|(i<<6);assert(!atlas_r11_etr_idle(&b,&b));tests++;}
    b=a;b.status&=~4u;assert(!atlas_r11_etr_idle(&b,&b));tests++;
    b=a;b.status&=~8u;assert(!atlas_r11_etr_idle(&b,&b));tests++;
    b=a;b.status|=32u;assert(!atlas_r11_etr_idle(&b,&b));tests++;
    /* Full, Triggered, Empty are not valid alternate drain proofs.
       Allow stable retained history when capture is actually disabled. */
    for(i=0;i<8;i++){b=a;b.status|=(i&3u)|((i&4u)<<2);assert(atlas_r11_etr_idle(&b,&b));tests++;}
    printf("PASS %u ETR idle observation cases (no I/O)\n",tests);
}
