#include "atlas_document_capture.h"
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <openssl/crypto.h>
#include <openssl/evp.h>

enum doc_phase { DOC_EMPTY,DOC_FILL,DOC_SEALED,DOC_REVOKED };
struct atlas_doc_capture {
    atlas_fwr_ingress ingress;
    atlas_fwr_receipt receipt;
    uint64_t counter,ticket;
    uint32_t length,received;
    enum doc_phase phase;
    uint8_t digest[32],*bytes;
};
static int canonical_receipt(const atlas_fwr_receipt *r)
{
    char prefix[22];
    if(!r||r->sectors<2||r->sectors>32767)return 0;
    if(snprintf(prefix,sizeof prefix,"GEN-%016" PRIX64 "-",r->generation)!=21||
       memcmp(prefix,r->image_name,21)||memcmp(r->image_name+53,".IMG",5))return 0;
    for(unsigned i=21;i<53;i++){
        char c=r->image_name[i];
        if(!((c>='0'&&c<='9')||(c>='a'&&c<='f')))return 0;
    }
    return 1;
}
static int same_receipt(const atlas_fwr_receipt *a,const atlas_fwr_receipt *b)
{
    return a&&b&&a->generation==b->generation&&a->sectors==b->sectors&&
        !memcmp(a->image_name,b->image_name,58)&&!CRYPTO_memcmp(a->digest,b->digest,32);
}
static void clear_capture(atlas_doc_capture *s)
{
    if(s->bytes){OPENSSL_cleanse(s->bytes,s->length);free(s->bytes);}
    s->bytes=NULL;s->ticket=0;s->length=0;s->received=0;
    OPENSSL_cleanse(s->digest,sizeof s->digest);
}
void atlas_doc_capture_revoke(atlas_doc_capture *s)
{
    if(s){clear_capture(s);s->phase=DOC_REVOKED;}
}
void atlas_doc_capture_close(atlas_doc_capture *s)
{
    if(s){atlas_doc_capture_revoke(s);OPENSSL_cleanse(s,sizeof *s);free(s);}
}
static uint16_t live(atlas_doc_capture *s,const atlas_fwr_ingress *g,const atlas_fwr_receipt *r)
{
    if(!s)return FWR_INPUT;
    if(s->phase==DOC_REVOKED)return FWR_STALE_GRANT;
    /* These are independent CURRENT supervisor fields, not wire fields.
       Any loss is sticky; an old owner cannot reactivate the object. */
    if(!g||g->boot!=s->ingress.boot||g->lease!=s->ingress.lease||g->owner!=s->ingress.owner){
        atlas_doc_capture_revoke(s);return FWR_STALE_GRANT;
    }
    if(!same_receipt(r,&s->receipt)){
        atlas_doc_capture_revoke(s);return FWR_STALE_GENERATION;
    }
    return FWR_OK;
}
uint16_t atlas_doc_capture_check_live(atlas_doc_capture *s,const atlas_fwr_ingress *g,const atlas_fwr_receipt *r)
{
    return live(s,g,r);
}
static uint16_t match(atlas_doc_capture *s,const atlas_fwr_ingress *g,const atlas_fwr_receipt *r,uint64_t ticket)
{
    uint16_t code=live(s,g,r);
    if(code!=FWR_OK)return code;
    if(!ticket||s->ticket!=ticket||s->phase==DOC_EMPTY)return FWR_STALE_TRANSACTION;
    return FWR_OK;
}
uint16_t atlas_doc_capture_open(const atlas_fwr_ingress *g,const atlas_fwr_receipt *r,atlas_doc_capture **out)
{
    if(!out||*out)return FWR_INPUT;
    if(!g||!g->boot||!g->lease||!g->owner)return FWR_BAD_OWNER;
    if(!canonical_receipt(r))return FWR_BAD_RECEIPT;
    atlas_doc_capture *s=calloc(1,sizeof *s);
    if(!s)return FWR_ALLOC;
    s->ingress=*g;s->receipt=*r;*out=s;
    return FWR_OK;
}
uint16_t atlas_doc_capture_begin(atlas_doc_capture *s,const atlas_fwr_ingress *g,const atlas_fwr_receipt *r,uint32_t length,uint64_t *ticket)
{
    if(!ticket)return FWR_INPUT;
    *ticket=0;
    uint16_t code=live(s,g,r);
    if(code!=FWR_OK)return code;
    if(s->phase!=DOC_EMPTY)return FWR_BUSY;
    if(length>ATLAS_FWR_MAX_FILE)return FWR_BAD_LENGTH;
    if(s->counter==UINT64_MAX)return FWR_ID_EXHAUSTED;
    uint8_t *bytes=length?malloc(length):NULL;
    if(length&&!bytes)return FWR_ALLOC;
    s->bytes=bytes;s->length=length;s->received=0;
    s->ticket=++s->counter;s->phase=DOC_FILL;*ticket=s->ticket;
    return FWR_OK;
}
uint16_t atlas_doc_capture_append(atlas_doc_capture *s,const atlas_fwr_ingress *g,const atlas_fwr_receipt *r,uint64_t ticket,uint32_t offset,const void *data,size_t bytes)
{
    uint16_t code=match(s,g,r,ticket);
    if(code!=FWR_OK)return code;
    if(s->phase==DOC_SEALED)return FWR_TERMINAL;
    if(offset!=s->received)return FWR_BAD_OFFSET;
    if(!data||!bytes||bytes>ATLAS_FWR_MAX_CHUNK||bytes>s->length-s->received)return FWR_BAD_CHUNK;
    memcpy(s->bytes+s->received,data,bytes);s->received+=(uint32_t)bytes;
    return FWR_OK;
}
uint16_t atlas_doc_capture_seal(atlas_doc_capture *s,const atlas_fwr_ingress *g,const atlas_fwr_receipt *r,uint64_t ticket,atlas_doc_seal *out)
{
    uint16_t code=match(s,g,r,ticket);
    if(code!=FWR_OK)return code;
    if(!out)return FWR_INPUT;
    if(s->phase==DOC_FILL){
        if(s->received!=s->length)return FWR_INCOMPLETE;
        unsigned n=0;
        const void *input=s->length?(const void *)s->bytes:(const void *)"";
        if(!EVP_Digest(input,s->length,s->digest,&n,EVP_sha256(),NULL)||n!=32){
            atlas_doc_capture_revoke(s);return FWR_HASH_FAULT;
        }
        s->phase=DOC_SEALED;
    }
    out->snapshot=s->ticket;out->length=s->length;memcpy(out->digest,s->digest,32);
    return FWR_OK;
}
uint16_t atlas_doc_capture_read(atlas_doc_capture *s,const atlas_fwr_ingress *g,const atlas_fwr_receipt *r,uint64_t ticket,uint32_t offset,void *out,size_t bytes)
{
    uint16_t code=match(s,g,r,ticket);
    if(code!=FWR_OK)return code;
    if(s->phase!=DOC_SEALED)return FWR_INCOMPLETE;
    if(!out||!bytes||bytes>ATLAS_FWR_MAX_CHUNK)return FWR_BAD_CHUNK;
    if(offset>s->length||bytes>s->length-offset)return FWR_BAD_OFFSET;
    memcpy(out,s->bytes+offset,bytes);
    return FWR_OK;
}
uint16_t atlas_doc_capture_release(atlas_doc_capture *s,const atlas_fwr_ingress *g,const atlas_fwr_receipt *r,uint64_t ticket)
{
    uint16_t code=match(s,g,r,ticket);
    if(code!=FWR_OK)return code;
    clear_capture(s);s->phase=DOC_EMPTY;
    return FWR_OK;
}
