#include "atlas_app_state_codec.h"
#include <openssl/evp.h>
#include <string.h>

static const char sheet_pool[]="Sheet N/P E = QCellERROR";
static const char db_pool[]="AtlasDB VAL FK JOINChildParentIN USEEMPTYNO PARENTRANGETableEDIT";
static const char query_pool[]="AtlasDB V FK JOINChildParentIN USEEMPTYNO PARENTRANGENO MATCHTableEDIT";
struct profile {
    const char *hash,*pool;
    size_t image_size,pool_offset,pool_size;
    uint8_t kind;
};
static const struct profile profiles[]={
    {"727d9f6da1305473e019a7c489de985de8e6f0634f204806c4d55641a87283b6",sheet_pool,4088,42,sizeof(sheet_pool)-1,AASC_SHEET},
    {"8852b2bdf64fcb21de8471b0c6bc0322bf2163ecef7b79ed7decabe6ee3d92eb",db_pool,4088,15,sizeof(db_pool)-1,AASC_DATABASE},
    {"160a86658e44b5ea1a449d5d78ee8baca30d8190fba9fd14f5f080b7e7761b16",query_pool,4096,15,sizeof(query_pool)-1,AASC_DATABASE}
};
static atlas_app_state_result fail(uint8_t code) {
    atlas_app_state_result r={0};r.status=code;return r;
}
static uint16_t word(const uint8_t *p,size_t i) {
    return (uint16_t)((uint16_t)p[2*i] | (uint16_t)((uint16_t)p[2*i+1]<<8));
}
static int32_t sw(uint16_t x) {
    return x<32768u ? (int32_t)x : (int32_t)x-65536;
}
static void put16(uint8_t *p,uint16_t v) {
    p[0]=(uint8_t)v;p[1]=(uint8_t)(v>>8);
}
static int digest_matches(const uint8_t digest[32],const char *expected) {
    static const char hex[]="0123456789abcdef";
    for(size_t i=0;i<32;i++)
        if(hex[digest[i]>>4]!=expected[2*i] || hex[digest[i]&15u]!=expected[2*i+1])return 0;
    return 1;
}
static atlas_app_state_result sheet(const uint8_t *m) {
    int32_t flag[9],value[9]={0};
    unsigned left[9]={0},right[9]={0},ready[9]={0};
    for(size_t i=0;i<9;i++) {
        flag[i]=sw(word(m,15+i));
        if(flag[i]<-2||flag[i]>2)return fail(AASC_RANGE);
        if(flag[i]==0) {
            value[i]=sw(word(m,6+i));
            if(value[i]<-999||value[i]>999)return fail(AASC_RANGE);
            ready[i]=1;
        } else {
            left[i]=word(m,24+i);right[i]=word(m,33+i);
            if(left[i]>=9||right[i]>=9)return fail(AASC_RELATION);
        }
    }
    /* The bounded fixed-point evaluation does not trust any guest
     * formula cache, and never follows an unvalidated reference.
     */
    for(size_t pass=0;pass<9;pass++) {
        for(size_t i=0;i<9;i++) {
            if(ready[i]||!ready[left[i]]||!ready[right[i]])continue;
            int32_t v=(flag[i]==1||flag[i]==-1) ?
                 value[left[i]]+value[right[i]] : value[left[i]]-value[right[i]];
            if(v>=-9999&&v<=9999) {value[i]=v;ready[i]=1;}
        }
    }
    for(size_t i=0;i<9;i++) {
        if(flag[i] && ((flag[i]<0)!=(ready[i]!=0)))return fail(AASC_CACHE);
        if(ready[i] && value[i]!=sw(word(m,6+i)))return fail(AASC_CACHE);
    }
    atlas_app_state_result r={0};
    r.kind=AASC_SHEET;r.length=62;
    memcpy(r.data,"ASH1\x01\x00\x09\x00",8);
    for(size_t i=0;i<9;i++) {
        uint8_t *p=r.data+8+6*i;
        if(!flag[i])put16(p+2,(uint16_t)value[i]);
        else {
            p[0]=(uint8_t)(flag[i]<0?-flag[i]:flag[i]);
            p[4]=(uint8_t)left[i];p[5]=(uint8_t)right[i];
        }
    }
    return r;
}
static atlas_app_state_result database(const uint8_t *m) {
    for(size_t i=0;i<3;i++) {
        uint16_t v=word(m,6+i),w=word(m,9+i),f=word(m,12+i);
        if(v>1999)return fail(AASC_RANGE);
        if(f>3)return fail(AASC_RELATION);
        if(!f) {if(w)return fail(AASC_RANGE);}
        else {
            if(sw(w)<-999||sw(w)>999)return fail(AASC_RANGE);
            uint16_t p=word(m,6+f-1);
            if(!p||p>1999)return fail(AASC_RELATION);
        }
    }
    atlas_app_state_result r={0};r.kind=AASC_DATABASE;r.length=26;
    memcpy(r.data,"ADB1\x01\x00\x03\x03",8);
    for(size_t i=0;i<3;i++) {
        uint8_t *p=r.data+8+6*i;
        put16(p,word(m,6+i));put16(p+2,word(m,9+i));put16(p+4,word(m,12+i));
    }
    return r;
}
atlas_app_state_result atlas_app_state_encode(const void *image,size_t image_size,
                                             const void *state,size_t state_size) {
    if(!image||!state)return fail(AASC_ARGUMENT);
    if(image_size!=4088&&image_size!=4096)return fail(AASC_IMAGE);
    uint8_t digest[32];unsigned n=0;
    const EVP_MD *md=EVP_sha256();
    if(!md||EVP_Digest(image,image_size,digest,&n,md,NULL)!=1||n!=sizeof(digest))return fail(AASC_HASH);
    const struct profile *p=NULL;
    for(size_t i=0;i<sizeof(profiles)/sizeof(profiles[0]);i++)
        if(profiles[i].image_size==image_size&&digest_matches(digest,profiles[i].hash)) {p=&profiles[i];break;}
    if(!p)return fail(AASC_IMAGE);
    if(state_size!=2*(64+p->pool_offset+p->pool_size))return fail(AASC_LAYOUT);
    const uint8_t *m=(const uint8_t *)state+128;
    for(size_t i=0;i<p->pool_size;i++)
        if(word(m,p->pool_offset+i)!=(uint16_t)(uint8_t)p->pool[i])return fail(AASC_LAYOUT);
    return p->kind==AASC_SHEET?sheet(m):database(m);
}
