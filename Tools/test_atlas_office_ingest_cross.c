/* Disposable stdin fixture only; exact typed receiver, no media/MMIO. */
#include "atlas_office_ingest.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static uint16_t get16(const uint8_t *p){return(uint16_t)((uint16_t)p[0]|(uint16_t)((uint16_t)p[1]<<8));}
static void no(atlas_app_capture_result r,uint16_t code){
    assert(r.code==code&&r.kind==0&&r.seal.snapshot==0&&r.seal.length==0);
    for(unsigned i=0;i<32;i++)assert(r.seal.digest[i]==0);
}
static atlas_office_ingest *opening(const atlas_fwr_ingress *g,const atlas_fwr_receipt *r,uint8_t profile){
    atlas_office_ingest *s=NULL;assert(atlas_office_ingest_open(g,r,profile,&s)==FWR_OK);return s;
}
static void feed(atlas_office_ingest *s,const atlas_fwr_ingress *g,const atlas_fwr_receipt *r,const uint8_t *raw,size_t size){
    static const size_t list[]={511,1,512,127,509};
    size_t off=0,i=0;
    while(off<size){
        size_t n=list[i++%5];if(n>size-off)n=size-off;
        assert(atlas_office_ingest_append(s,g,r,(uint32_t)off,raw+off,n)==FWR_OK);off+=n;
    }
}
int main(void){
    uint8_t h[5],raw[4394];
    atlas_fwr_ingress g={1,2,77};atlas_fwr_receipt r={0};r.generation=1;r.sectors=2;
    memcpy(r.image_name,"GEN-0000000000000001-0123456789abcdef0123456789abcdef.IMG",58);
    unsigned cases=0;
    while(fread(h,1,5,stdin)==5){
        unsigned profile=h[0];size_t ni=get16(h+1),ns=get16(h+3),total=ni+ns;
        assert(total<=sizeof raw&&ni>0&&ns>0&&fread(raw,1,total,stdin)==total);
        atlas_office_ingest *s=opening(&g,&r,(uint8_t)profile);uint8_t out[62]={0};
        no(atlas_office_ingest_seal(s,&g,&r),FWR_INCOMPLETE);
        assert(atlas_office_ingest_append(s,&g,&r,0,raw,513)==FWR_BAD_CHUNK);
        feed(s,&g,&r,raw,total);atlas_app_capture_result a=atlas_office_ingest_seal(s,&g,&r);
        assert(a.code==FWR_OK&&a.codec_status==0&&a.seal.length<=sizeof out);
        atlas_app_capture_result again=atlas_office_ingest_seal(s,&g,&r);
        assert(a.seal.snapshot==again.seal.snapshot&&!memcmp(a.seal.digest,again.seal.digest,32));
        assert(atlas_office_ingest_read(s,&g,&r,a.seal.snapshot,0,out,a.seal.length)==FWR_OK);
        printf("%u %u ",(unsigned)a.kind,(unsigned)a.seal.length);
        for(unsigned i=0;i<32;i++)printf("%02x",(unsigned)a.seal.digest[i]);
        putchar(' ');for(unsigned i=0;i<a.seal.length;i++)printf("%02x",(unsigned)out[i]);putchar('\n');
        assert(atlas_office_ingest_release(s,&g,&r,a.seal.snapshot)==FWR_OK);
        no(atlas_office_ingest_seal(s,&g,&r),FWR_STALE_GRANT);atlas_office_ingest_close(s);
        s=opening(&g,&r,(uint8_t)profile);raw[ni-1]^=1;
        feed(s,&g,&r,raw,total);no(atlas_office_ingest_seal(s,&g,&r),FWR_INVALID_REQUEST);
        no(atlas_office_ingest_seal(s,&g,&r),FWR_STALE_GRANT);atlas_office_ingest_close(s);raw[ni-1]^=1;
        s=opening(&g,&r,(uint8_t)profile);
        assert(atlas_office_ingest_append(s,&g,&r,0,raw,512)==FWR_OK);
        atlas_fwr_ingress stale=g;stale.owner++;
        assert(atlas_office_ingest_append(s,&stale,&r,512,raw+512,512)==FWR_STALE_GRANT);
        no(atlas_office_ingest_seal(s,&g,&r),FWR_STALE_GRANT);atlas_office_ingest_close(s);
        cases++;
    }
    assert(feof(stdin)&&cases==3);return 0;
}
