#include "atlas_native_doc_ingest.h"
#include <stdlib.h>
#include <string.h>
#include <openssl/crypto.h>

struct atlas_native_doc_ingest {
    atlas_fwr_ingress ingress;
    atlas_fwr_receipt receipt;
    atlas_native_doc_provider source;
    uint8_t expected_writer[32];
    uint32_t high_water;
    int revoked,busy;
};
static int receipt_equal(const atlas_fwr_receipt *a,const atlas_fwr_receipt *b)
{
    return a->generation==b->generation&&a->sectors==b->sectors&&
        !memcmp(a->image_name,b->image_name,sizeof a->image_name)&&
        !CRYPTO_memcmp(a->digest,b->digest,sizeof a->digest);
}
static uint16_t identity(const atlas_native_doc_ingest *s,const atlas_native_doc_record *r)
{
    if(r->ingress.boot!=s->ingress.boot||r->ingress.lease!=s->ingress.lease||
       r->ingress.owner!=s->ingress.owner)return FWR_STALE_GRANT;
    if(!receipt_equal(&r->receipt,&s->receipt))return FWR_STALE_GENERATION;
    if(CRYPTO_memcmp(r->writer_digest,s->expected_writer,32))return FWR_BAD_DIGEST;
    return FWR_OK;
}
static uint16_t inspect(const atlas_native_doc_ingest *s,atlas_native_doc_record *r)
{
    memset(r,0,sizeof *r);
    if(s->source.inspect(s->source.context,r))return FWR_READ_IO;
    return identity(s,r);
}
static int released(const atlas_native_doc_record *r)
{
    return r->marker==0&&r->frozen==0&&r->exclusive==0&&r->scrubbed==1&&
        r->owner==0&&r->mode==0&&r->bank==0&&r->length==0;
}
static uint16_t ready(const atlas_native_doc_ingest *s,const atlas_native_doc_record *r)
{
    if(r->active_mode<1||r->active_mode>2||r->active_bank>1)return FWR_INVALID_REQUEST;
    if(released(r))return FWR_INCOMPLETE;
    if(r->marker!=1||r->frozen!=1||r->exclusive!=1||r->scrubbed!=0||
       r->owner!=s->ingress.owner||r->mode!=r->active_mode||r->bank!=r->active_bank)
        return FWR_INVALID_REQUEST;
    if(!r->version||r->version<=s->high_water)return FWR_STALE_TRANSACTION;
    if(r->length>1024)return FWR_BAD_LENGTH;
    return FWR_OK;
}
static int same_snapshot(const atlas_native_doc_record *a,const atlas_native_doc_record *b)
{
    return a->version==b->version&&a->active_mode==b->active_mode&&a->active_bank==b->active_bank&&
        a->marker==b->marker&&a->frozen==b->frozen&&a->exclusive==b->exclusive&&a->scrubbed==b->scrubbed&&
        a->owner==b->owner&&a->mode==b->mode&&a->bank==b->bank&&a->length==b->length;
}
uint16_t atlas_native_doc_ingest_open(const atlas_fwr_ingress *g,const atlas_fwr_receipt *r,const uint8_t pin[32],const atlas_native_doc_provider *p,atlas_native_doc_ingest **out)
{
    if(!out||*out||!pin||!p||!p->inspect||!p->read_words||!p->release)return FWR_INPUT;
    static const uint8_t zero[32]={0};
    if(!CRYPTO_memcmp(pin,zero,32))return FWR_BAD_DIGEST;
    /* Reuse the canonical receipt/identity validation in capture itself. */
    atlas_doc_capture *validate=NULL;
    uint16_t code=atlas_doc_capture_open(g,r,&validate);
    if(code!=FWR_OK)return code;
    atlas_doc_capture_close(validate);
    atlas_native_doc_ingest *s=calloc(1,sizeof *s);
    if(!s)return FWR_ALLOC;
    s->ingress=*g;s->receipt=*r;s->source=*p;memcpy(s->expected_writer,pin,32);
    *out=s;return FWR_OK;
}
uint16_t atlas_native_doc_ingest_take(atlas_native_doc_ingest *s,atlas_doc_capture **out,atlas_doc_seal *seal,uint32_t *version)
{
    if(!s||!out||*out||!seal||!version)return FWR_INPUT;
    if(s->revoked)return FWR_STALE_GRANT;
    if(s->busy)return FWR_BUSY;
    s->busy=1;
    atlas_native_doc_record before,after;
    uint16_t words[256];uint8_t bytes[1024];
    atlas_doc_capture *cap=NULL;atlas_doc_seal meta;uint64_t token=0;
    uint16_t code=inspect(s,&before);
    if(code!=FWR_OK)goto fail;
    code=ready(s,&before);
    if(code==FWR_INCOMPLETE)goto done;
    if(code!=FWR_OK)goto fail;
    /* Consume the version even on a later transfer error. The source
       provider must enforce nonreuse independently across sessions. */
    s->high_water=before.version;
    for(uint16_t offset=0;offset<512;offset+=256){
        /* An incomplete provider fill cannot expose uninitialized words
           or reuse the preceding block; FFFF is never canonical. */
        memset(words,0xff,sizeof words);
        if(s->source.read_words(s->source.context,before.version,offset,256,words)){
            code=FWR_READ_IO;goto fail;
        }
        code=inspect(s,&after);
        if(code!=FWR_OK)goto fail;
        if(!same_snapshot(&before,&after)){code=FWR_STALE_TRANSACTION;goto fail;}
        for(unsigned j=0;j<256;j++){
            bytes[2u*(offset+j)]=(uint8_t)words[j];
            bytes[2u*(offset+j)+1]=(uint8_t)(words[j]>>8);
        }
    }
    for(unsigned j=0;j<sizeof bytes;j++){
        uint8_t b=bytes[j];
        if(j<before.length?(b!=10&&(b<32||b>126)):b!=0){code=FWR_BAD_CHUNK;goto fail;}
    }
    code=atlas_doc_capture_open(&s->ingress,&s->receipt,&cap);if(code!=FWR_OK)goto fail;
    code=atlas_doc_capture_begin(cap,&s->ingress,&s->receipt,before.length,&token);if(code!=FWR_OK)goto fail;
    for(uint32_t offset=0;offset<before.length;offset+=512){
        size_t count=before.length-offset;if(count>512)count=512;
        code=atlas_doc_capture_append(cap,&s->ingress,&s->receipt,token,offset,bytes+offset,count);
        if(code!=FWR_OK)goto fail;
    }
    code=atlas_doc_capture_seal(cap,&s->ingress,&s->receipt,token,&meta);if(code!=FWR_OK)goto fail;
    /* Recheck after hashing and immediately before releasing native
       storage; no sealed host data is visible to the caller yet. */
    code=inspect(s,&after);if(code!=FWR_OK)goto fail;
    if(!same_snapshot(&before,&after)){code=FWR_STALE_TRANSACTION;goto fail;}
    if(s->source.release(s->source.context,before.version)){code=FWR_WRITE_IO;goto fail;}
    code=inspect(s,&after);if(code!=FWR_OK)goto fail;
    if(after.version!=before.version||after.active_mode!=before.active_mode||
       after.active_bank!=before.active_bank||!released(&after)){code=FWR_STALE_TRANSACTION;goto fail;}
    *out=cap;cap=NULL;*seal=meta;*version=before.version;
    code=FWR_OK;goto done;
fail:
    /* No automatic retry or blind source release after uncertainty;
       the trusted supervisor must quarantine/recover the native slot. */
    s->revoked=1;
done:
    if(cap)atlas_doc_capture_close(cap);
    OPENSSL_cleanse(words,sizeof words);OPENSSL_cleanse(bytes,sizeof bytes);
    OPENSSL_cleanse(&meta,sizeof meta);OPENSSL_cleanse(&before,sizeof before);OPENSSL_cleanse(&after,sizeof after);
    s->busy=0;return code;
}
void atlas_native_doc_ingest_close(atlas_native_doc_ingest *s)
{
    if(s){OPENSSL_cleanse(s,sizeof *s);free(s);}
}
