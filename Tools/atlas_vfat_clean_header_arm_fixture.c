/* Test-only stdin packet of at most four synthetic sectors. No device,
 * path argument, mounting or write operation. */
#include "atlas_vfat_clean_header.h"
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <inttypes.h>
struct packet {
    uint64_t offsets[4],capacity,fail_at;
    unsigned sector,block_bytes,calls;
    uint8_t bytes[4][4096];
};
static int rd(void *ctx,uint64_t off,void *dst,size_t n){
    struct packet *p=ctx;++p->calls;
    if(off==p->fail_at||n!=p->block_bytes||off>p->capacity||n>p->capacity-off)return 1;
    for(unsigned i=0;i<4;++i)if(p->offsets[i]==off){memcpy(dst,p->bytes[i],n);return 0;}
    return 1;
}
static uint64_t le(const uint8_t *b,unsigned n){
    uint64_t v=0;for(unsigned i=0;i<n;++i)v|=(uint64_t)b[i]<<(8*i);return v;
}
int main(void){
    struct packet p={0};uint8_t h[24];
    if(fread(h,1,sizeof h,stdin)!=sizeof h)return 2;
    p.capacity=le(h,8);p.fail_at=le(h+8,8);p.sector=(unsigned)le(h+16,4);p.block_bytes=(unsigned)le(h+20,4);
    if(p.block_bytes<512||p.block_bytes>4096)return 2;
    for(unsigned i=0;i<4;++i){
        uint8_t off[8];
        if(fread(off,1,8,stdin)!=8||fread(p.bytes[i],1,p.block_bytes,stdin)!=p.block_bytes)return 2;
        p.offsets[i]=le(off,8);
    }
    if(fgetc(stdin)!=EOF)return 2;
    struct atlas_vfat_header_report r;memset(&r,0xa5,sizeof r);
    int rc=atlas_vfat_clean_header(rd,&p,p.capacity,p.sector,&r);
    const uint8_t *b=(const uint8_t*)&r;unsigned empty=1;
    for(size_t i=0;i<sizeof r;++i)if(b[i])empty=0;
    printf("%d %u %u %u %" PRIu64 " %u %u %" PRIu32 " %" PRIu32 " %u\n",
           rc,p.calls,r.sector_bytes,r.cluster_count,r.volume_bytes,r.boot_status[0],r.boot_status[1],r.fat1[0],r.fat1[1],empty);
    return 0;
}
