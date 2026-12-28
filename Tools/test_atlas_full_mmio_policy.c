#include "atlas_full_mmio_policy.h"
#include <assert.h>
#include <stdio.h>
int main(void){
    for(unsigned a=0;a<1024;a++){
        bool base=a==0||a==1||a==2||a==3||a==11||a==30||a==31;
        assert(atlas_full_read_allowed(false,a)==base);
        assert(atlas_full_read_allowed(true,a)==(base||a==5||a==14||(a>=16&&a<=26)));
        if(!base)assert(!atlas_full_write_allowed(false,10,a,0));
    }
    assert(atlas_full_write_allowed(false,10,0,0xa716dd11u));
    assert(atlas_full_write_allowed(false,10,2,9)&&!atlas_full_write_allowed(false,10,2,10));
    assert(atlas_full_write_allowed(false,10,3,0x30000000u)&&!atlas_full_write_allowed(false,10,3,0x30000001u));
    assert(!atlas_full_write_allowed(false,10,5,140)&&atlas_full_write_allowed(true,10,5,140));
    assert(!atlas_full_write_allowed(true,10,5,141));
    assert(atlas_full_write_allowed(true,10,14,0xa6d77f55u)); /* x853, y479, connected */
    assert(!atlas_full_write_allowed(true,10,14,0xa6d77f56u));
    assert(!atlas_full_write_allowed(true,10,14,0xa67fffffu));
    assert(!atlas_full_write_allowed(true,10,14,0xa7000000u));
    assert(atlas_full_write_allowed(true,10,20,1)&&!atlas_full_write_allowed(true,10,20,0));
    assert(atlas_full_write_allowed(true,10,22,0x8003)&&!atlas_full_write_allowed(true,10,22,0x8103));
    assert(atlas_full_write_allowed(true,10,23,255)&&!atlas_full_write_allowed(true,10,23,256));
    assert(atlas_full_write_allowed(true,10,24,65535)&&!atlas_full_write_allowed(true,10,24,65536));
    for(unsigned a=0;a<1024;a++)if(a!=0&&a!=2&&a!=3&&a!=5&&a!=14&&(a<20||a>24))
        assert(!atlas_full_write_allowed(true,10,a,0));
    puts("PASS physical full-profile read/write allowlist: no raw DDR, no extra ports, explicit interactive gates");return 0;
}
