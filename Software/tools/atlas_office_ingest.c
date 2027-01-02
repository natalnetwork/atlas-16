#include "atlas_office_ingest.h"
#include <openssl/crypto.h>
#include <stdlib.h>
#include <string.h>

enum phase { RECEIVE,SEALED,REVOKED };
struct atlas_office_ingest {
    atlas_doc_capture *capture;
    size_t image_size,state_size,received;
    enum phase phase;
    atlas_app_capture_result sealed;
    uint8_t raw[4096+298];
};
static atlas_app_capture_result failure(uint16_t code){
    atlas_app_capture_result r={0};r.code=code;return r;
}
static void scrub(atlas_office_ingest *s){
    OPENSSL_cleanse(s->raw,sizeof s->raw);
    s->received=0;
}
static void revoke(atlas_office_ingest *s){
    scrub(s);OPENSSL_cleanse(&s->sealed,sizeof s->sealed);
    atlas_doc_capture_revoke(s->capture);s->phase=REVOKED;
}
void atlas_office_ingest_close(atlas_office_ingest *s){
    if(s){revoke(s);atlas_doc_capture_close(s->capture);OPENSSL_cleanse(s,sizeof *s);free(s);}
}
static uint16_t scope(atlas_office_ingest *s,const atlas_fwr_ingress *g,const atlas_fwr_receipt *r){
    if(!s)return FWR_INPUT;
    if(s->phase==REVOKED)return FWR_STALE_GRANT;
    uint16_t c=atlas_doc_capture_check_live(s->capture,g,r);
    if(c!=FWR_OK)revoke(s);
    return c;
}
uint16_t atlas_office_ingest_open(const atlas_fwr_ingress *g,const atlas_fwr_receipt *r,
    uint8_t profile,atlas_office_ingest **out){
    if(!out||*out)return FWR_INPUT;
    size_t ni=0,ns=0;
    switch(profile){
        case AOI_SHEET01:ni=4088;ns=260;break;
        case AOI_DB01:ni=4088;ns=286;break;
        case AOI_DB02:ni=4096;ns=298;break;
        default:return FWR_INVALID_REQUEST;
    }
    atlas_office_ingest *s=calloc(1,sizeof *s);
    if(!s)return FWR_ALLOC;
    uint16_t c=atlas_doc_capture_open(g,r,&s->capture);
    if(c!=FWR_OK){free(s);return c;}
    s->image_size=ni;s->state_size=ns;*out=s;return FWR_OK;
}
uint16_t atlas_office_ingest_append(atlas_office_ingest *s,const atlas_fwr_ingress *g,
    const atlas_fwr_receipt *r,uint32_t offset,const void *data,size_t bytes){
    uint16_t c=scope(s,g,r);if(c!=FWR_OK)return c;
    if(s->phase!=RECEIVE)return FWR_TERMINAL;
    if(offset!=s->received)return FWR_BAD_OFFSET;
    if(!data||!bytes||bytes>ATLAS_FWR_MAX_CHUNK||bytes>s->image_size+s->state_size-s->received)return FWR_BAD_CHUNK;
    memcpy(s->raw+s->received,data,bytes);s->received+=bytes;return FWR_OK;
}
atlas_app_capture_result atlas_office_ingest_seal(atlas_office_ingest *s,const atlas_fwr_ingress *g,const atlas_fwr_receipt *r){
    uint16_t c=scope(s,g,r);if(c!=FWR_OK)return failure(c);
    if(s->phase==SEALED)return s->sealed;
    if(s->received!=s->image_size+s->state_size)return failure(FWR_INCOMPLETE);
    atlas_app_capture_result result=atlas_app_state_capture_seal(s->capture,g,r,
        s->raw,s->image_size,s->raw+s->image_size,s->state_size);
    /* The schema's fixed byte lengths also determine the intended kind:
     * Sheet01 = 260 state bytes, DB = 286/298. An alternate executable
     * cannot pass the exact codec/length/layout checks.
     */
    scrub(s);
    if(result.code!=FWR_OK){revoke(s);return result;}
    s->sealed=result;s->phase=SEALED;return result;
}
uint16_t atlas_office_ingest_read(atlas_office_ingest *s,const atlas_fwr_ingress *g,
    const atlas_fwr_receipt *r,uint64_t ticket,uint32_t offset,void *out,size_t bytes){
    uint16_t c=scope(s,g,r);if(c!=FWR_OK)return c;
    if(s->phase!=SEALED)return FWR_INCOMPLETE;
    return atlas_doc_capture_read(s->capture,g,r,ticket,offset,out,bytes);
}
uint16_t atlas_office_ingest_release(atlas_office_ingest *s,const atlas_fwr_ingress *g,
    const atlas_fwr_receipt *r,uint64_t ticket){
    uint16_t c=scope(s,g,r);if(c!=FWR_OK)return c;
    if(s->phase!=SEALED)return FWR_INCOMPLETE;
    c=atlas_doc_capture_release(s->capture,g,r,ticket);
    if(c==FWR_OK)revoke(s);
    return c;
}
