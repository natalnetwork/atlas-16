/* Fault injection via linker wrappers only, no production fault hooks. */
#include "atlas_app_state_capture.h"
#include <assert.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
#include <openssl/evp.h>
static unsigned fail_hash_call,digest_calls;
static int fail_alloc,fail_append;
void *__real_malloc(size_t);
void *__wrap_malloc(size_t n){return fail_alloc?NULL:__real_malloc(n);}
int __real_EVP_Digest(const void *,size_t,unsigned char *,unsigned int *,const EVP_MD *,ENGINE *);
int __wrap_EVP_Digest(const void *p,size_t n,unsigned char *m,unsigned int *sz,const EVP_MD *type,ENGINE *e){
    if(++digest_calls==fail_hash_call)return 0;
    return __real_EVP_Digest(p,n,m,sz,type,e);
}
uint16_t __real_atlas_doc_capture_append(atlas_doc_capture *,const atlas_fwr_ingress *,const atlas_fwr_receipt *,uint64_t,uint32_t,const void *,size_t);
uint16_t __wrap_atlas_doc_capture_append(atlas_doc_capture *s,const atlas_fwr_ingress *g,const atlas_fwr_receipt *r,uint64_t t,uint32_t o,const void *data,size_t n) {
    if(fail_append)return FWR_IO;
    return __real_atlas_doc_capture_append(s,g,r,t,o,data,n);
}
static void no_output(atlas_app_capture_result r,uint16_t code,uint8_t codec){
    assert(r.code==code&&r.codec_status==codec&&r.kind==0&&r.seal.snapshot==0&&r.seal.length==0);
    for(size_t i=0;i<32;i++)assert(r.seal.digest[i]==0);
}
static atlas_doc_capture *opening(const atlas_fwr_ingress *g,const atlas_fwr_receipt *r){
    atlas_doc_capture *c=NULL;assert(atlas_doc_capture_open(g,r,&c)==FWR_OK);return c;
}
static uint16_t parse16(const uint8_t *b){return(uint16_t)((uint16_t)b[0]|(uint16_t)((uint16_t)b[1]<<8));}
int main(void){
    uint8_t h[4],img[4096],state[512];
    assert(fread(h,1,4,stdin)==4);
    size_t ni=parse16(h),ns=parse16(h+2);assert(ni<=sizeof img&&ns<=sizeof state);
    assert(fread(img,1,ni,stdin)==ni&&fread(state,1,ns,stdin)==ns);
    atlas_fwr_ingress g={1,2,7};atlas_fwr_receipt r={0};r.generation=1;r.sectors=2;
    memcpy(r.image_name,"GEN-0000000000000001-0123456789abcdef0123456789abcdef.IMG",58);
    atlas_doc_capture *c=opening(&g,&r);atlas_app_capture_result z;
#define RUN() atlas_app_state_capture_seal(c,&g,&r,img,ni,state,ns)
    digest_calls=0;fail_hash_call=1;
    z=RUN();no_output(z,FWR_HASH_FAULT,AASC_HASH);
    fail_hash_call=0;no_output(RUN(),FWR_STALE_GRANT,0);
    atlas_doc_capture_close(c);
    c=opening(&g,&r);fail_alloc=1;no_output(RUN(),FWR_ALLOC,0);
    fail_alloc=0;z=RUN();assert(z.code==FWR_OK&&z.seal.snapshot==1);
    assert(atlas_doc_capture_release(c,&g,&r,z.seal.snapshot)==FWR_OK);
    fail_append=1;no_output(RUN(),FWR_IO,0);fail_append=0;
    z=RUN();assert(z.code==FWR_OK&&z.seal.snapshot==3);
    assert(atlas_doc_capture_release(c,&g,&r,z.seal.snapshot)==FWR_OK);
    digest_calls=0;fail_hash_call=2;no_output(RUN(),FWR_HASH_FAULT,0);
    fail_hash_call=0;no_output(RUN(),FWR_STALE_GRANT,0);
    atlas_doc_capture_close(c);
    puts("PASS codec hash, allocation, append and seal faults: no partial output, sticky hash failures, safe retry after release");
    return 0;
}
