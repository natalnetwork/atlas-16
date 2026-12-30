/* Independent bitwise oracle and paired pure RAM public codec profile.
 * NO MMIO/bus callbacks, real hardware or network. */
#include "atlas_ne2000_host_driver.h"
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned long checks;
#define CHECK(x) do { if(!(x)){fprintf(stderr,"failed at line %d\n",__LINE__);abort();} checks++; } while(0)
static uint64_t rng=UINT64_C(0x81239123abcdef01);
static uint64_t next(void){rng^=rng<<13;rng^=rng>>7;rng^=rng<<17;return rng;}
static uint64_t bits(const uint32_t *p,unsigned off,unsigned n){
    uint64_t value=0;
    for(unsigned i=0;i<n;++i)value|=((uint64_t)((p[(off+i)/32]>>((off+i)%32))&1u))<<i;
    return value;
}
static void put(uint32_t *p,unsigned off,unsigned n,uint64_t value){
    for(unsigned i=0;i<n;++i)p[(off+i)/32]|=(uint32_t)((value>>i)&1u)<<((off+i)%32);
}
static void request_ref(uint32_t *p,const atlas_ne_packet_request *r){
    memset(p,0,6*sizeof(*p));put(p,0,32,r->data);put(p,32,16,r->index);put(p,48,4,r->op);
    put(p,52,64,r->token);put(p,116,64,r->session);put(p,180,3,r->lane);
}
static void req_fields(const uint32_t *w,const atlas_ne_packet_request *r){
    CHECK(r->data==bits(w,0,32));CHECK(r->index==bits(w,32,16));CHECK(r->op==bits(w,48,4));
    CHECK(r->token==bits(w,52,64));CHECK(r->session==bits(w,116,64));CHECK(r->lane==bits(w,180,3));
}
static void rsp_fields(const uint32_t *w,const atlas_ne_packet_response *r){
    CHECK(r->result==bits(w,0,2));CHECK(r->data==bits(w,2,32));CHECK(r->accepted==!!bits(w,34,1));
    CHECK(r->index==bits(w,35,16));CHECK(r->op==bits(w,51,4));CHECK(r->token==bits(w,55,64));
    CHECK(r->session==bits(w,119,64));CHECK(r->lane==bits(w,183,3));
}
static void key_fields(const uint32_t *w,const atlas_ne_admin_key *r){
    CHECK(r->op==bits(w,0,3));CHECK(r->argument==bits(w,3,64));CHECK(r->id==bits(w,67,64));
    CHECK(r->epoch==bits(w,131,64));
}
static void reply_fields(const uint32_t *w,const atlas_ne_admin_reply *r){
    CHECK(r->ticket==bits(w,0,64));CHECK(r->session==bits(w,64,64));CHECK(r->status==bits(w,128,8));
    CHECK(r->result==bits(w,136,2));CHECK(r->next_epoch==bits(w,141,64));CHECK(r->key.op==bits(w,138,3));
    CHECK(r->key.argument==bits(w,205,64));CHECK(r->key.id==bits(w,269,64));CHECK(r->key.epoch==bits(w,333,64));
}
static void requests(const uint32_t *w){
    uint32_t input[6];memcpy(input,w,sizeof input);
    atlas_ne_packet_request r={0};uint32_t out[8]={0xdeadbeef,0,0,0,0,0,0,0xfacefeed};
    uint32_t ref[6];uint8_t prior[sizeof r];memcpy(prior,&r,sizeof r);
    if(w[5]>>23){CHECK(atlas_ne_packet_decode(w,&r)==ATLAS_NE_INVALID);CHECK(!memcmp(prior,&r,sizeof r));CHECK(!memcmp(input,w,sizeof input));return;}
    CHECK(atlas_ne_packet_decode(w,&r)==ATLAS_NE_OK);CHECK(!memcmp(input,w,sizeof input));req_fields(input,&r);
    request_ref(ref,&r);CHECK(!memcmp(ref,w,6*sizeof(*w)));
    CHECK(atlas_ne_packet_encode(&r,out+1)==ATLAS_NE_OK);CHECK(!memcmp(out+1,ref,sizeof ref));
    CHECK(out[0]==0xdeadbeef&&out[7]==0xfacefeed);
}
static void responses(const uint32_t *w){
    uint32_t input[6];memcpy(input,w,sizeof input);
    atlas_ne_packet_response r={0};uint8_t prior[sizeof r];memcpy(prior,&r,sizeof r);
    if(w[5]>>26){CHECK(atlas_ne_packet_response_decode(w,&r)==ATLAS_NE_INVALID);CHECK(!memcmp(prior,&r,sizeof r));CHECK(!memcmp(input,w,sizeof input));return;}
    CHECK(atlas_ne_packet_response_decode(w,&r)==ATLAS_NE_OK);CHECK(!memcmp(input,w,sizeof input));rsp_fields(input,&r);
}
static void keys(const uint32_t *w){
    uint32_t input[7];memcpy(input,w,sizeof input);
    atlas_ne_admin_key r={0};uint8_t prior[sizeof r];memcpy(prior,&r,sizeof r);
    if(w[6]>>3){CHECK(atlas_ne_admin_key_decode(w,&r)==ATLAS_NE_INVALID);CHECK(!memcmp(prior,&r,sizeof r));CHECK(!memcmp(input,w,sizeof input));return;}
    CHECK(atlas_ne_admin_key_decode(w,&r)==ATLAS_NE_OK);CHECK(!memcmp(input,w,sizeof input));key_fields(input,&r);
}
static void replies(const uint32_t *w){
    uint32_t input[13];memcpy(input,w,sizeof input);
    atlas_ne_admin_reply r={0};uint8_t prior[sizeof r];memcpy(prior,&r,sizeof r);
    if(w[12]>>13||bits(w,136,2)==3){CHECK(atlas_ne_admin_reply_decode(w,&r)==ATLAS_NE_INVALID);CHECK(!memcmp(prior,&r,sizeof r));CHECK(!memcmp(input,w,sizeof input));return;}
    CHECK(atlas_ne_admin_reply_decode(w,&r)==ATLAS_NE_OK);CHECK(!memcmp(input,w,sizeof input));reply_fields(input,&r);
}
static void negatives(void){
    atlas_ne_packet_request q={0};uint32_t w[13];memset(w,0xa5,sizeof w);uint32_t prior[13];memcpy(prior,w,sizeof w);
    q.op=16;CHECK(atlas_ne_packet_encode(&q,w)==ATLAS_NE_INVALID);CHECK(!memcmp(prior,w,sizeof w));
    q.op=0;q.lane=8;CHECK(atlas_ne_packet_encode(&q,w)==ATLAS_NE_INVALID);CHECK(!memcmp(prior,w,sizeof w));
    CHECK(atlas_ne_packet_encode(NULL,w)==ATLAS_NE_INVALID);CHECK(!memcmp(prior,w,sizeof w));
    q.lane=0;CHECK(atlas_ne_packet_encode(&q,NULL)==ATLAS_NE_INVALID);
    atlas_ne_packet_response r={0};atlas_ne_admin_key k={0};atlas_ne_admin_reply a={0};
    CHECK(atlas_ne_packet_decode(NULL,&q)==ATLAS_NE_INVALID);CHECK(atlas_ne_packet_decode(w,NULL)==ATLAS_NE_INVALID);
    CHECK(atlas_ne_packet_response_decode(NULL,&r)==ATLAS_NE_INVALID);CHECK(atlas_ne_packet_response_decode(w,NULL)==ATLAS_NE_INVALID);
    CHECK(atlas_ne_admin_key_decode(NULL,&k)==ATLAS_NE_INVALID);CHECK(atlas_ne_admin_key_decode(w,NULL)==ATLAS_NE_INVALID);
    CHECK(atlas_ne_admin_reply_decode(NULL,&a)==ATLAS_NE_INVALID);CHECK(atlas_ne_admin_reply_decode(w,NULL)==ATLAS_NE_INVALID);
}
static void vectors(unsigned count,unsigned offset){
    // malloc exact arrays: sanitizer can flag speculative word overread.
    uint32_t *req_base=malloc((6+offset)*sizeof(*req_base)),*rsp_base=malloc((6+offset)*sizeof(*rsp_base)),
        *key_base=malloc((7+offset)*sizeof(*key_base)),*reply_base=malloc((13+offset)*sizeof(*reply_base));
    CHECK(req_base&&rsp_base&&key_base&&reply_base);
    uint32_t *req=req_base+offset,*rsp=rsp_base+offset,*key=key_base+offset,*reply=reply_base+offset;
    if(offset)req_base[0]=rsp_base[0]=key_base[0]=reply_base[0]=UINT32_C(0x5ca1ab1e);
    for(unsigned i=0;i<32*13;++i){
        memset(req,0,6*sizeof(*req));memset(rsp,0,6*sizeof(*rsp));memset(key,0,7*sizeof(*key));memset(reply,0,13*sizeof(*reply));
        if(i<192){req[i/32]=UINT32_C(1)<<(i%32);requests(req);rsp[i/32]=req[i/32];responses(rsp);}
        if(i<224){key[i/32]=UINT32_C(1)<<(i%32);keys(key);}
        reply[i/32]=UINT32_C(1)<<(i%32);replies(reply);
    }
    for(unsigned result=0;result<4;++result){
        memset(reply,0,13*sizeof(*reply));reply[4]=result<<8;replies(reply);
    }
    for(unsigned i=0;i<count;++i){
        for(unsigned j=0;j<13;++j)reply[j]=(uint32_t)next();
        memcpy(req,reply,6*sizeof(*req));memcpy(rsp,reply,6*sizeof(*rsp));memcpy(key,reply,7*sizeof(*key));
        // Both valid and malformed copies from identical random base.
        requests(req);responses(rsp);keys(key);replies(reply);
        req[5]&=0x7fffff;rsp[5]&=0x3ffffff;key[6]&=7;reply[12]&=0x1fff;
        reply[4]=(reply[4]&~UINT32_C(0x300))|((i%3)<<8);
        requests(req);responses(rsp);keys(key);replies(reply);
    }
    if(offset)CHECK(req_base[0]==0x5ca1ab1e&&rsp_base[0]==0x5ca1ab1e&&key_base[0]==0x5ca1ab1e&&reply_base[0]==0x5ca1ab1e);
    negatives();free(req_base);free(rsp_base);free(key_base);free(reply_base);
}
/* Mark exactly one codec operation, including branch/call/return overhead
 * in caller. Different instructions prevent identical-function folding. */
#if defined(__GNUC__)
__attribute__((noipa,used)) void atlas_perf_begin(void){__asm__ volatile("nop" ::: "memory");}
__attribute__((noipa,used)) void atlas_perf_end(void){__asm__ volatile("nop; nop" ::: "memory");}
#else
#error "GCC required for repeatable profile markers"
#endif
static void profile(void){
    for(unsigned fill=0;fill<4;++fill){
        uint32_t w[13]={0},out[6]={0};
        atlas_ne_packet_request q={0},qout={0};atlas_ne_packet_response r={0};
        atlas_ne_admin_key k={0};atlas_ne_admin_reply a={0};
        for(unsigned i=0;i<13;++i)w[i]=fill==0?0:fill==1?UINT32_MAX:fill==2?(uint32_t)next():UINT32_C(0xaaaaaaaa);
        q=(atlas_ne_packet_request){.data=w[0],.index=(uint16_t)w[1],.op=(uint8_t)(w[2]&15),.token=((uint64_t)w[3]<<32)|w[4],
            .session=((uint64_t)w[5]<<32)|w[6],.lane=(uint8_t)(w[7]&7)};
        w[5]&=0x7fffff;
        atlas_perf_begin();atlas_ne_result e=atlas_ne_packet_encode(&q,out);atlas_perf_end();
        CHECK(e==ATLAS_NE_OK);uint32_t ref[6];request_ref(ref,&q);CHECK(!memcmp(ref,out,sizeof ref));
        printf("PROFILE encode %u %u %08" PRIx32 "\n",fill,e,out[5]);
        atlas_perf_begin();e=atlas_ne_packet_decode(w,&qout);atlas_perf_end();
        CHECK(e==ATLAS_NE_OK);req_fields(w,&qout);
        printf("PROFILE request_decode %u %u %016" PRIx64 "\n",fill,e,qout.session);
        w[5]&=0x3ffffff;
        atlas_perf_begin();e=atlas_ne_packet_response_decode(w,&r);atlas_perf_end();
        CHECK(e==ATLAS_NE_OK);rsp_fields(w,&r);
        printf("PROFILE response_decode %u %u %016" PRIx64 "\n",fill,e,r.token);
        w[6]&=7;
        atlas_perf_begin();e=atlas_ne_admin_key_decode(w,&k);atlas_perf_end();
        CHECK(e==ATLAS_NE_OK);key_fields(w,&k);
        printf("PROFILE key_decode %u %u %016" PRIx64 "\n",fill,e,k.epoch);
        w[12]&=0x1fff;w[4]=(w[4]&~UINT32_C(0x300))|((fill%3)<<8);
        atlas_perf_begin();e=atlas_ne_admin_reply_decode(w,&a);atlas_perf_end();
        CHECK(e==ATLAS_NE_OK);reply_fields(w,&a);
        printf("PROFILE reply_decode %u %u %016" PRIx64 "\n",fill,e,a.key.epoch);
    }
    atlas_ne_packet_request q={.op=16},r={0};uint32_t bad[13]={0};
    atlas_perf_begin();atlas_ne_result e=atlas_ne_packet_encode(&q,bad);atlas_perf_end();CHECK(e==ATLAS_NE_INVALID);
    printf("PROFILE invalid_encode 0 %u 0\n",e);
    bad[5]=UINT32_MAX;atlas_perf_begin();e=atlas_ne_packet_decode(bad,&r);atlas_perf_end();CHECK(e==ATLAS_NE_INVALID);
    printf("PROFILE invalid_request 0 %u 0\n",e);
    atlas_ne_packet_response s={0};atlas_perf_begin();e=atlas_ne_packet_response_decode(bad,&s);atlas_perf_end();CHECK(e==ATLAS_NE_INVALID);
    printf("PROFILE invalid_response 0 %u 0\n",e);
    bad[6]=8;atlas_ne_admin_key k={0};atlas_perf_begin();e=atlas_ne_admin_key_decode(bad,&k);atlas_perf_end();CHECK(e==ATLAS_NE_INVALID);
    printf("PROFILE invalid_key 0 %u 0\n",e);
    bad[12]=0;bad[4]=0x300;atlas_ne_admin_reply a={0};atlas_perf_begin();e=atlas_ne_admin_reply_decode(bad,&a);atlas_perf_end();CHECK(e==ATLAS_NE_INVALID);
    printf("PROFILE invalid_reply 0 %u 0\n",e);
}
int main(int argc,char **argv){
    if(argc==2&&!strcmp(argv[1],"profile")){profile();return 0;}
    vectors(20000,0);vectors(20000,1);printf("PASS independent codec oracle %lu checks\n",checks);return 0;
}
