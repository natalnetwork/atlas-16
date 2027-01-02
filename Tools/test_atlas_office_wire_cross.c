/* Pure host/ARM wire fixture with independent expected witness metadata.
 * No actual hardware or file access. Input consists of canonical test
 * frames made from the actual CPU stream artifacts. */
#include "atlas_office_wire.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static int observe(void *p,atlas_office_wire_observed *o){*o=*(atlas_office_wire_observed *)p;return 0;}
static uint16_t u16(const uint8_t *p){return (uint16_t)(p[0]|((uint16_t)p[1]<<8));}
int main(void){
    uint8_t h[3],in[564],first[564],reply[124];
    static const uint8_t rom[32]={0x82,0xa7,0x73,0x52,0x52,0x7d,0x6a,0x0c,0x24,0x4c,0x0c,0x45,0x86,0x68,0x98,0x8b,0xb2,0xeb,0x80,0x7c,0x4c,0xaa,0xcc,0x42,0xbd,0x39,0xe7,0xd5,0x0d,0xf5,0x47,0x09};
    atlas_fwr_ingress g={1,2,77};
    atlas_fwr_receipt r={0};r.generation=1;r.sectors=2;
    memcpy(r.image_name,"GEN-0000000000000001-0123456789abcdef0123456789abcdef.IMG",58);
    unsigned cases=0;
    while(fread(h,1,3,stdin)==3){
        atlas_office_wire_observed o={0};o.ingress=g;o.receipt=r;memcpy(o.rom,rom,32);
        o.transport_epoch=3;o.version=7;o.session=5;o.freeze_epoch=6;o.profile=h[0];o.total=u16(h+1);
        o.mode=2;o.bank=1;o.scope=AOW_CAPTURE;o.marker=1;o.frozen=1;o.exclusive=1;
        atlas_office_wire_provider p={&o,observe};atlas_office_wire *w=NULL;
        assert(atlas_office_wire_open(&g,&r,3,o.profile,rom,&p,&w)==FWR_OK);
        atlas_office_wire_result z={0};assert(atlas_office_wire_take(w,&z)==FWR_INCOMPLETE);
        for(size_t off=0;off<o.total;off+=512){
            size_t n=o.total-off;if(n>512)n=512;o.offset=(uint32_t)off;o.count=(uint16_t)n;
            assert(fread(in,1,sizeof in,stdin)==sizeof in);if(!off)memcpy(first,in,sizeof in);
            assert(atlas_office_wire_exchange(w,in,sizeof in,reply,sizeof reply)==0);
            assert(fwrite(reply,1,sizeof reply,stdout)==sizeof reply);
        }
        assert(atlas_office_wire_take(w,&z)==FWR_INCOMPLETE);
        o.scope=AOW_RELEASE;o.marker=0;o.frozen=0;o.scrubbed=1;o.offset=o.total;o.count=0;
        assert(fread(in,1,sizeof in,stdin)==sizeof in);
        assert(atlas_office_wire_exchange(w,in,sizeof in,reply,sizeof reply)==0);
        assert(fwrite(reply,1,sizeof reply,stdout)==sizeof reply);
        assert(atlas_office_wire_take(w,&z)==FWR_INCOMPLETE);
        o.scope=AOW_DRAINING;o.exclusive=0;assert(atlas_office_wire_take(w,&z)==FWR_INCOMPLETE);
        o.scope=AOW_DELIVERED;
        assert(atlas_office_wire_take(w,&z)==FWR_OK&&z.version==7&&z.session==5&&z.freeze_epoch==6);
        assert(fputc(z.kind,stdout)!=EOF&&fputc(z.length,stdout)!=EOF);
        assert(fwrite(z.digest,1,32,stdout)==32&&fwrite(z.data,1,62,stdout)==62);
        assert(atlas_office_wire_take(w,&z)==FWR_INCOMPLETE);
        o.scope=AOW_CAPTURE;o.marker=1;o.frozen=1;o.exclusive=1;o.scrubbed=0;o.offset=0;o.count=512;
        memset(reply,0x5a,sizeof reply);
        assert(atlas_office_wire_exchange(w,first,sizeof first,reply,sizeof reply)!=0); // replay
        for(size_t i=0;i<sizeof reply;i++)assert(reply[i]==0x5a);
        atlas_office_wire_close(w);w=NULL;
        assert(atlas_office_wire_open(&g,&r,3,o.profile,rom,&p,&w)==FWR_OK);
        o.ingress.owner++;
        assert(atlas_office_wire_exchange(w,first,sizeof first,reply,sizeof reply)!=0);
        assert(atlas_office_wire_take(w,&z)==FWR_STALE_GRANT);
        atlas_office_wire_close(w);cases++;
    }
    assert(feof(stdin)&&cases==3);return 0;
}
