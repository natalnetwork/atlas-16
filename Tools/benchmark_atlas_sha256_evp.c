/* A bounded CPU-side reference benchmark for the exact AtlasFS EVP API.
 * No file I/O, MMIO, storage/media writes, root, or device configuration.
 * CPU and wall nanoseconds are measured on the executing host only. */
#define _POSIX_C_SOURCE 200809L
#include <inttypes.h>
#include <openssl/evp.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

static int ns(clockid_t clock, uint64_t *out) {
    struct timespec t;
    if (clock_gettime(clock,&t)!=0) return 0;
    *out=(uint64_t)t.tv_sec*UINT64_C(1000000000)+(uint64_t)t.tv_nsec;
    return 1;
}
static int cmp64(const void *a,const void *b) {
    uint64_t x=*(const uint64_t*)a,y=*(const uint64_t*)b;
    return (x>y)-(x<y);
}
static int benchmark(size_t size,unsigned repetitions) {
    uint8_t *input=malloc(size);
    if (!input) return 0;
    for (size_t i=0;i<size;i++)input[i]=(uint8_t)((i*73u)^(i>>3)^(i>>11)^(i>>19)^83u);
    uint8_t digest[32],reference[32]; unsigned length=0;
    if(EVP_Digest(input,size,reference,&length,EVP_sha256(),NULL)!=1||length!=32) {free(input);return 0;}
    uint64_t cpu[7],wall[7];
    for(unsigned sample=0;sample<7;sample++){
        uint64_t c0,c1,w0,w1;
        if(!ns(CLOCK_MONOTONIC,&w0)||!ns(CLOCK_PROCESS_CPUTIME_ID,&c0)){free(input);return 0;}
        for(unsigned i=0;i<repetitions;i++){
            if(EVP_Digest(input,size,digest,&length,EVP_sha256(),NULL)!=1||length!=32||
               memcmp(digest,reference,32)!=0){free(input);return 0;}
        }
        if(!ns(CLOCK_PROCESS_CPUTIME_ID,&c1)||!ns(CLOCK_MONOTONIC,&w1)||c1<c0||w1<w0){free(input);return 0;}
        cpu[sample]=c1-c0; wall[sample]=w1-w0;
    }
    qsort(cpu,7,sizeof cpu[0],cmp64);qsort(wall,7,sizeof wall[0],cmp64);
    printf("bytes=%zu repetitions=%u median_cpu_ns=%" PRIu64 " median_wall_ns=%" PRIu64 " sha256=",size,repetitions,cpu[3],wall[3]);
    for(unsigned i=0;i<32;i++)printf("%02x",(unsigned)reference[i]);
    puts("");
    free(input);return 1;
}
int main(void){
    if(!benchmark(4096,2000)||!benchmark(4194304,8)){
        fputs("SHA-256 benchmark failed\n",stderr);return 1;
    }
    return 0;
}
