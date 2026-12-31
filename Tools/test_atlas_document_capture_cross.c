#include "atlas_document_capture.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
/* Pure-memory test executed as native x86 and statically linked ARMv7. */
static unsigned char pattern(uint32_t p){return (unsigned char)((p*73u)^(p>>3)^(p>>11)^83u);}
int main(void)
{
    atlas_fwr_ingress g={1,2,7};atlas_fwr_receipt r={0};
    r.generation=1;r.sectors=2;
    memcpy(r.image_name,"GEN-0000000000000001-0123456789abcdef0123456789abcdef.IMG",58);
    atlas_doc_capture *s=NULL;
    assert(atlas_doc_capture_open(&g,&r,&s)==FWR_OK&&s);
    const uint32_t lengths[]={0,515,4194304};
    uint64_t previous=0;
    for(unsigned k=0;k<sizeof lengths/sizeof lengths[0];k++){
        uint32_t length=lengths[k];uint64_t t=0;atlas_doc_seal m={0};
        unsigned char buf[512];
        assert(atlas_doc_capture_begin(s,&g,&r,length,&t)==FWR_OK&&t>previous);
        previous=t;
        for(uint32_t o=0;o<length;){
            uint32_t n=length-o<sizeof buf?length-o:sizeof buf;
            for(uint32_t i=0;i<n;i++)buf[i]=pattern(o+i);
            assert(atlas_doc_capture_append(s,&g,&r,t,o,buf,n)==FWR_OK);
            memset(buf,0,sizeof buf);o+=n;
        }
        assert(atlas_doc_capture_seal(s,&g,&r,t,&m)==FWR_OK&&m.length==length&&m.snapshot==t);
        for(uint32_t o=0;o<length;){
            uint32_t n=length-o<sizeof buf?length-o:sizeof buf;
            memset(buf,0,sizeof buf);
            assert(atlas_doc_capture_read(s,&g,&r,t,o,buf,n)==FWR_OK);
            for(uint32_t i=0;i<n;i++)assert(buf[i]==pattern(o+i));
            o+=n;
        }
        printf("%u ",length);for(unsigned i=0;i<32;i++)printf("%02x",m.digest[i]);puts("");
        assert(atlas_doc_capture_release(s,&g,&r,t)==FWR_OK);
        assert(atlas_doc_capture_seal(s,&g,&r,t,&m)==FWR_STALE_TRANSACTION);
    }
    uint64_t t=0;assert(atlas_doc_capture_begin(s,&g,&r,0,&t)==FWR_OK);
    r.digest[1]=7;atlas_doc_seal m={0};
    assert(atlas_doc_capture_seal(s,&g,&r,t,&m)==FWR_STALE_GENERATION);
    r.digest[1]=0;assert(atlas_doc_capture_seal(s,&g,&r,t,&m)==FWR_STALE_GRANT);
    atlas_doc_capture_close(s);
    return 0;
}
