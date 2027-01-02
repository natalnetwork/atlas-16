#include "atlas_sd_boot_card.h"
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
static int all_zero(const uint8_t *p){for(unsigned i=0;i<16;i++)if(p[i])return 0;return 1;}
int main(void){
    const unsigned char good[]="aa585951454d552101deadbeef006218\n";
    const uint8_t expected[]={0xaa,0x58,0x59,0x51,0x45,0x4d,0x55,0x21,0x01,0xde,0xad,0xbe,0xef,0x00,0x62,0x18};
    uint8_t out[16];assert(atlas_sd_cid_parse(good,33,out)&&!memcmp(out,expected,16));
    unsigned denied=0,accepted=0;
    for(unsigned i=0;i<33;i++)for(unsigned c=0;c<256;c++){
        unsigned char b[33];memcpy(b,good,33);b[i]=(unsigned char)c;memset(out,0xcc,sizeof out);
        int valid=i==32?c=='\n':(c>='0'&&c<='9')||(c>='a'&&c<='f');
        int rc=atlas_sd_cid_parse(b,33,out);assert(rc==valid);
        if(valid){
            unsigned k=i/2,nyb=c>='a'?c-'a'+10:c-'0';
            uint8_t target[16];memcpy(target,expected,16);if(i<32)target[k]=(uint8_t)((i%2)?(target[k]&0xf0u)|nyb:(target[k]&0x0fu)|(nyb<<4));
            assert(!memcmp(out,target,16));accepted++;
        }else{assert(all_zero(out));denied++;}
    }
    for(unsigned i=0;i<33;i++){memset(out,0xcc,16);assert(!atlas_sd_cid_parse(good,i,out)&&all_zero(out));denied++;}
    const unsigned char zero[]="00000000000000000000000000000000\n",ones[]="ffffffffffffffffffffffffffffffff\n";
    assert(!atlas_sd_cid_parse(zero,33,out)&&all_zero(out));assert(!atlas_sd_cid_parse(ones,33,out)&&all_zero(out));
    assert(!atlas_sd_cid_parse(good,34,out)&&all_zero(out));assert(!atlas_sd_cid_parse(NULL,33,out)&&all_zero(out));assert(!atlas_sd_cid_parse(good,33,NULL));
    struct atlas_sd_layout_result r;memset(&r,0xcc,sizeof r);assert(!atlas_sd_boot_card_layout_match(-1,(struct atlas_sd_device){179,0},1,expected,&r));
    struct atlas_sd_layout_result empty={0};assert(!memcmp(&r,&empty,sizeof r));
    printf("PASS canonical CID grammar: %u accepted, %u denied single-byte/length observations, zero/all-ones rejected; no device authority\n",accepted,denied);
    return 0;
}
