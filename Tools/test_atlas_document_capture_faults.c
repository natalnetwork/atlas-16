#include "atlas_document_capture.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <openssl/evp.h>
/* Linker-level fault injection against actual implementation, never a
 * production fault hook. Only pure local memory is exercised. */
static int fail_alloc,fail_hash;
void *__real_malloc(size_t);
void *__wrap_malloc(size_t n){if(fail_alloc)return NULL;return __real_malloc(n);}
int __real_EVP_Digest(const void *,size_t,unsigned char *,unsigned int *,const EVP_MD *,ENGINE *);
int __wrap_EVP_Digest(const void *p,size_t n,unsigned char *m,unsigned int *sz,const EVP_MD *type,ENGINE *e)
{
    if(fail_hash)return 0;
    return __real_EVP_Digest(p,n,m,sz,type,e);
}
int main(void)
{
    atlas_fwr_ingress g={1,2,7};atlas_fwr_receipt r={0};
    r.generation=1;r.sectors=2;
    memcpy(r.image_name,"GEN-0000000000000001-0123456789abcdef0123456789abcdef.IMG",58);
    atlas_doc_capture *s=NULL;
    assert(atlas_doc_capture_open(&g,&r,&s)==FWR_OK);
    uint64_t t=42;fail_alloc=1;
    assert(atlas_doc_capture_begin(s,&g,&r,515,&t)==FWR_ALLOC&&t==0);
    fail_alloc=0;assert(atlas_doc_capture_begin(s,&g,&r,3,&t)==FWR_OK&&t==1);
    assert(atlas_doc_capture_append(s,&g,&r,t,0,"abc",3)==FWR_OK);
    atlas_doc_seal m={0};m.snapshot=1234;m.digest[0]=0xaa;
    fail_hash=1;
    assert(atlas_doc_capture_seal(s,&g,&r,t,&m)==FWR_HASH_FAULT);
    assert(m.snapshot==1234&&m.digest[0]==0xaa);
    fail_hash=0;unsigned char byte=0xbb;
    assert(atlas_doc_capture_read(s,&g,&r,t,0,&byte,1)==FWR_STALE_GRANT&&byte==0xbb);
    assert(atlas_doc_capture_seal(s,&g,&r,t,&m)==FWR_STALE_GRANT);
    assert(atlas_doc_capture_begin(s,&g,&r,1,&t)==FWR_STALE_GRANT);
    atlas_doc_capture_close(s);
    puts("PASS actual allocation/hash-failure injection: no partial output, no stale reuse");
    return 0;
}
