#define _POSIX_C_SOURCE 200809L
#include "atlas_file_snapshot_import.h"
#include <openssl/crypto.h>
#include <openssl/evp.h>
#include <stdbool.h>
#include <errno.h>
#include <sys/random.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

enum { BEGIN=1,CHUNK=2,COMMIT=4 };
static uint16_t get16(const uint8_t *p){return (uint16_t)(p[0]|((uint16_t)p[1]<<8));}
static uint32_t get32(const uint8_t *p){return (uint32_t)get16(p)|((uint32_t)get16(p+2)<<16);}
static uint64_t get64(const uint8_t *p){return (uint64_t)get32(p)|((uint64_t)get32(p+4)<<32);}
static void put16(uint8_t *p,uint16_t v){p[0]=(uint8_t)v;p[1]=(uint8_t)(v>>8);}
static void put32(uint8_t *p,uint32_t v){put16(p,(uint16_t)v);put16(p+2,(uint16_t)(v>>16));}
static void put64(uint8_t *p,uint64_t v){put32(p,(uint32_t)v);put32(p+4,(uint32_t)(v>>32));}
static bool zero(const uint8_t *p,size_t n){while(n--)if(*p++)return false;return true;}
static void crc_table(uint32_t t[256]){
    for(unsigned i=0;i<256;++i){uint32_t c=i;for(unsigned j=0;j<8;++j)c=(c>>1)^((0u-(c&1u))&UINT32_C(0xedb88320));t[i]=c;}
}
static uint32_t crc(const uint32_t t[256],const uint8_t *p,size_t n){
    uint32_t c=UINT32_MAX;while(n--)c=(c>>8)^t[(c^*p++)&255u];return ~c;
}
static bool name16(const char *s,uint8_t out[16]){
    if(!s||!s[0])return false;
    memset(out,0,16);
    for(unsigned i=0;i<=16;++i){
        unsigned char c=(unsigned char)s[i];if(!c)return true;
        if(i==16||!((c>='A'&&c<='Z')||(c>='0'&&c<='9')||(i&&(c=='.'||c=='_'||c=='-'))))return false;
        out[i]=c;
    }
    return false;
}
static bool monotonic(uint64_t *ms){
    struct timespec t;
    if(clock_gettime(CLOCK_MONOTONIC,&t)||t.tv_sec<0||t.tv_nsec<0||t.tv_nsec>=1000000000L||
       (uint64_t)t.tv_sec>(UINT64_MAX-999)/1000)return false;
    *ms=(uint64_t)t.tv_sec*1000+(uint64_t)t.tv_nsec/1000000;return true;
}
static bool send(atlas_durable *d,const atlas_fwr_ingress *g,uint32_t epoch,
    const uint32_t table[256],unsigned op,uint32_t tx,uint32_t offset,
    const uint8_t name[16],const void *payload,uint16_t bytes,
    struct atlas_snapshot_import_result *out,uint8_t reply[ATLAS_FWR_REPLY_BYTES]){
    uint64_t now;if(!monotonic(&now))return false;
    uint8_t q[ATLAS_FWR_REQUEST_BYTES]={0};
    memcpy(q,"AFW1",4);q[4]=1;q[5]=(uint8_t)op;put64(q+8,g->boot);
    put32(q+16,epoch);put16(q+20,g->owner);put16(q+22,bytes);put32(q+24,tx);put32(q+28,offset);
    if(name)memcpy(q+32,name,16);
    if(bytes)memcpy(q+48,payload,bytes);
    put32(q+560,crc(table,q,560));
    ++out->frames;
    int rc=atlas_durable_exchange(d,g,now,q,sizeof q,reply,ATLAS_FWR_REPLY_BYTES);
    OPENSSL_cleanse(q,sizeof q);
    if(rc||memcmp(reply,"AFR1",4)||reply[4]!=1||reply[5]!=op||
       get64(reply+8)!=g->boot||get32(reply+16)!=epoch||get16(reply+20)!=g->owner||
       get16(reply+6)>FWR_WRITE_TIMEOUT||get32(reply+120)!=crc(table,reply,120))
        return false;
    memcpy(out->last_reply,reply,ATLAS_FWR_REPLY_BYTES);return true;
}
static bool no_result(const uint8_t *r){
    return zero(r+36,44)&&get32(r+80)==UINT32_MAX&&zero(r+84,4)&&zero(r+104,16);
}
static bool stage(const uint8_t *r,const uint8_t name[16],uint32_t tx,uint32_t seen,uint32_t size){
    return get16(r+6)==FWR_OK&&r[22]==FWR_NONE&&r[23]==1&&tx&&get32(r+24)==tx&&
        get32(r+28)==seen&&get32(r+32)==size&&!memcmp(r+88,name,16)&&no_result(r);
}
static bool explicit_reject(const uint8_t *r,uint32_t tx){
    return get16(r+6)!=FWR_OK&&r[22]==FWR_NONE&&r[23]==0&&get32(r+24)==tx&&
        zero(r+28,8)&&no_result(r)&&zero(r+88,16);
}
static int done(struct atlas_snapshot_import_result *out,int code){
    out->code=code;return code;
}
int atlas_file_snapshot_import(atlas_durable *d,const atlas_fwr_ingress *g,uint32_t epoch,
    const char *name,const void *payload,size_t size,const uint8_t digest[32],
    struct atlas_snapshot_import_result *out){
    if(!out)return ASI_INVALID;
    memset(out,0,sizeof *out);uint8_t encoded[16];
    if(!d||!g||!epoch||!g->boot||!g->lease||!g->owner||!name16(name,encoded)||
       (!payload&&size)||size>ATLAS_FWR_MAX_FILE||!digest)return done(out,ASI_INVALID);
    if(!atlas_durable_capture_idle(d,g))return done(out,ASI_REJECTED);
    uint8_t *snapshot=malloc(size?size:1);
    if(!snapshot)return done(out,ASI_INVALID);
    if(size)memcpy(snapshot,payload,size);
    unsigned int n=0;uint8_t computed[32];int code=ASI_SOURCE_DIGEST;
    if(EVP_Digest(snapshot,size,computed,&n,EVP_sha256(),NULL)!=1||n!=32||
       CRYPTO_memcmp(computed,digest,32))goto exit;
    code=ASI_REJECTED;
    if(!atlas_durable_capture_idle(d,g))goto exit;
    /* The existing store uses nonblocking kernel randomness for unique
     * sealed generations. Fail BEFORE BEGIN if the boot entropy source
     * is not ready. Never bypass it or retry COMMIT. */
    uint8_t entropy_probe;ssize_t er;unsigned interrupted=0;
    do{er=getrandom(&entropy_probe,1,GRND_NONBLOCK);}while(er<0&&errno==EINTR&&interrupted++<7);
    if(er!=1){code=ASI_ENTROPY_UNAVAILABLE;goto exit;}
    uint32_t table[256];crc_table(table);
    uint8_t reply[ATLAS_FWR_REPLY_BYTES]={0};
    code=ASI_STAGE_STOPPED;
    if(!send(d,g,epoch,table,BEGIN,0,(uint32_t)size,encoded,computed,32,out,reply)){
        if(!out->frames)code=ASI_REJECTED;
        goto exit;
    }
    if(explicit_reject(reply,0)){code=ASI_REJECTED;goto exit;}
    uint32_t tx=get32(reply+24);
    if(!stage(reply,encoded,tx,0,(uint32_t)size))goto exit;
    for(uint32_t offset=0;offset<(uint32_t)size;){
        uint32_t remaining=(uint32_t)size-offset;
        uint16_t bytes=(uint16_t)(remaining>ATLAS_FWR_MAX_CHUNK?ATLAS_FWR_MAX_CHUNK:remaining);
        if(!send(d,g,epoch,table,CHUNK,tx,offset,NULL,snapshot+offset,bytes,out,reply)||
           !stage(reply,encoded,tx,offset+bytes,(uint32_t)size))goto exit;
        offset+=bytes;
    }
    /* Only one COMMIT attempt; any invalid reply or unknown terminal is
     * reported as uncertain and kept for the original recovery path. */
    code=ASI_UNCERTAIN;
    if(!send(d,g,epoch,table,COMMIT,tx,0,NULL,NULL,0,out,reply))goto exit;
    if(reply[23]!=2||get32(reply+24)!=tx||get32(reply+28)!=size||
       get32(reply+32)!=size||memcmp(reply+88,encoded,16))goto exit;
    if(reply[22]==FWR_COMMITTED&&get16(reply+6)==FWR_OK&&
       get32(reply+44)>=2&&get32(reply+44)<=32767&&!zero(reply+48,32)&&
       get32(reply+80)==UINT32_MAX&&zero(reply+84,4)&&zero(reply+104,16))
        code=ASI_COMMITTED;
    else if(reply[22]==FWR_UNCHANGED&&get16(reply+6)!=FWR_OK&&zero(reply+36,44))
        code=ASI_UNCHANGED;
exit:
    OPENSSL_cleanse(snapshot,size);free(snapshot);OPENSSL_cleanse(computed,sizeof computed);
    return done(out,code);
}

const char *atlas_file_snapshot_import_description(int code){
    switch(code){
    case ASI_COMMITTED:return "Snapshot imported into verified new AtlasFS generation";
    case ASI_INVALID:return "Invalid import request or snapshot allocation";
    case ASI_SOURCE_DIGEST:return "Source snapshot digest does not match; nothing imported";
    case ASI_REJECTED:return "Import admission refused; no transaction started";
    case ASI_STAGE_STOPPED:return "Import staging stopped; preserve evidence and close the original grant";
    case ASI_UNCHANGED:return "Import failed; verified previous AtlasFS generation unchanged";
    case ASI_UNCERTAIN:return "Import commit uncertain; inspect recorded result, do not retry";
    case ASI_ENTROPY_UNAVAILABLE:return "Kernel random source not ready; no import transaction started";
    default:return "Unknown import error; inspect state before retrying";
    }
}
