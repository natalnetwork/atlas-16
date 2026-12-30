/* Offline CPU-only benchmark. No sockets, MMIO, storage operations or
 * board privilege required. Use identical binary build flags and inputs.
 * Elapsed time includes the loop/result reduction and scheduler effects;
 * it is not a measurement of FPGA-HPS bridge or physical CPU cycles. */
#define _GNU_SOURCE
#include "atlas_ne2000_host_driver.h"
#include <errno.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
static uint64_t rng=UINT64_C(0x81239123abcdef01);
static uint64_t next(void){rng^=rng<<13;rng^=rng>>7;rng^=rng<<17;return rng;}
static uint64_t ns(struct timespec t){return (uint64_t)t.tv_sec*UINT64_C(1000000000)+(uint64_t)t.tv_nsec;}
enum operation {ENCODE,REQUEST,RESPONSE,KEY,REPLY};
int main(int argc,char **argv){
    static const char *names[]={"encode","request_decode","response_decode","key_decode","reply_decode"};
    if(argc!=3){fprintf(stderr,"usage: %s <encode|request_decode|response_decode|key_decode|reply_decode> <iterations 1..10000000>\n",argv[0]);return 2;}
    unsigned op=0;while(op<sizeof names/sizeof names[0]&&strcmp(argv[1],names[op]))++op;
    char *end=NULL;errno=0;unsigned long count=strtoul(argv[2],&end,10);
    if(op>=sizeof names/sizeof names[0]||errno||end==argv[2]||*end||!count||count>10000000||argv[2][0]=='-'){
        fprintf(stderr,"invalid benchmark arguments\n");return 2;
    }
    uint32_t w[4][13];atlas_ne_packet_request q[4];
    for(unsigned j=0;j<4;++j){
        for(unsigned i=0;i<13;++i)w[j][i]=j==0?0:j==1?UINT32_MAX:j==2?(uint32_t)next():UINT32_C(0xaaaaaaaa);
        q[j]=(atlas_ne_packet_request){.data=w[j][0],.index=(uint16_t)w[j][1],.op=(uint8_t)(w[j][2]&15),
            .token=((uint64_t)w[j][3]<<32)|w[j][4],.session=((uint64_t)w[j][5]<<32)|w[j][6],.lane=(uint8_t)(w[j][7]&7)};
        w[j][5]&=0x7fffff;w[j][6]&=7;w[j][12]&=0x1fff;w[j][4]=(w[j][4]&~UINT32_C(0x300))|((j%3)<<8);
    }
    uint64_t digest=0;unsigned errors=0;struct timespec start,stop;
    uint32_t words[6]={0};atlas_ne_packet_request req={0};atlas_ne_packet_response rsp={0};
    atlas_ne_admin_key key={0};atlas_ne_admin_reply reply={0};
    if(clock_gettime(CLOCK_MONOTONIC_RAW,&start)!=0){perror("clock_gettime start");return 1;}
    switch(op){
    case ENCODE:
        for(unsigned long i=0;i<count;++i){errors|=atlas_ne_packet_encode(&q[i&3],words);digest+=words[0]^words[5];}
        break;
    case REQUEST:
        for(unsigned long i=0;i<count;++i){errors|=atlas_ne_packet_decode(w[i&3],&req);digest+=req.token^req.session;}
        break;
    case RESPONSE:
        for(unsigned long i=0;i<count;++i){errors|=atlas_ne_packet_response_decode(w[i&3],&rsp);digest+=rsp.token^rsp.session;}
        break;
    case KEY:
        for(unsigned long i=0;i<count;++i){errors|=atlas_ne_admin_key_decode(w[i&3],&key);digest+=key.id^key.epoch;}
        break;
    case REPLY:
        for(unsigned long i=0;i<count;++i){errors|=atlas_ne_admin_reply_decode(w[i&3],&reply);digest+=reply.next_epoch^reply.key.epoch;}
        break;
    }
    if(clock_gettime(CLOCK_MONOTONIC_RAW,&stop)!=0){perror("clock_gettime stop");return 1;}
    if(errors||ns(stop)<ns(start)){fprintf(stderr,"invalid benchmark result\n");return 1;}
    printf("operation=%s iterations=%lu elapsed_ns=%" PRIu64 " digest=%016" PRIx64 "\n",names[op],count,ns(stop)-ns(start),digest);
    return 0;
}
