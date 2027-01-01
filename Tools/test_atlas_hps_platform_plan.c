/* Host-only tests of the kernel resource descriptor normalization. */
#include "atlas_hps_resource_map.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
int main(void){
    struct atlas_kio_platform_descriptor d[5]={
        {"atb2",0xff240000,0xff2400ff,1},
        {"afsm",0xff240880,0xff2408ff,1},
        {"afsb",0xff240400,0xff2407ff,1},
        {"afge",0xff240800,0xff24087f,1},
        {"adw1",0xff240900,0xff24097f,1},
    };
    struct atlas_kio_resource a[5];
    assert(atlas_kio_platform_plan(d,5,a)==0);
    for(unsigned i=0;i<5;i++){assert(a[i].port==i+1);assert(a[i].base==d[i].start&&a[i].span==d[i].end-d[i].start+1);}
    struct atlas_kio_platform_descriptor saved=d[0];
    d[0].is_mem=0;assert(atlas_kio_platform_plan(d,5,a)!=0);d[0]=saved;
    d[0].name="afsm";assert(atlas_kio_platform_plan(d,5,a)!=0);d[0]=saved;
    d[0].name=0;assert(atlas_kio_platform_plan(d,5,a)!=0);d[0]=saved;
    d[0].end=d[0].start-1;assert(atlas_kio_platform_plan(d,5,a)!=0);d[0]=saved;
    d[0].end=0x100000000ULL;assert(atlas_kio_platform_plan(d,5,a)!=0);d[0]=saved;
    assert(atlas_kio_platform_plan(d,4,a)!=0);
    assert(atlas_kio_platform_plan(d,6,a)!=0);
    /* The plan is names/types/geometry only; QMR exact base/span validation is separate. */
    struct atlas_kio_platform_descriptor x=d[0];d[0]=d[4];d[4]=x;
    assert(atlas_kio_platform_plan(d,5,a)==0&&a[0].port==5&&a[4].port==1);
    puts("PASS exact five named platform resource descriptors; seven malformed inventories refused");
}
