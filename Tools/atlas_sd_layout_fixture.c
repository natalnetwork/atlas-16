#include "atlas_sd_layout.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define TOTAL UINT64_C(243597312)
static struct atlas_sd_layout_evidence evidence(void) {
    struct atlas_sd_layout_evidence e={.total_sectors=TOTAL,.sector_bytes=512,.disk={179,0},.diskseq=42,.part_count=4};
    const uint64_t start[]={2048,133120,137216,16914432};
    const uint64_t size[]={131072,4096,16777216,226682880};
    for(unsigned i=0;i<4;i++)e.parts[i]=(struct atlas_sd_layout_part){.index=i+1,.device={179,i+1},.parent=e.disk,.start=start[i],.size=size[i]};
    return e;
}
static void reject(const unsigned char *m,size_t n,struct atlas_sd_layout_evidence *e) {
    struct atlas_sd_layout_result o;
    memset(&o,0xff,sizeof o);
    assert(!atlas_sd_layout_check(m,n,e,&o));
    assert(!o.internal.major&&!o.internal.minor&&!o.exchange.major&&!o.exchange.minor&&!o.diskseq);
}
int main(int argc,char **argv){
    assert(argc==2);
    FILE *f=fopen(argv[1],"rb"); assert(f);
    unsigned char m[512];assert(fread(m,1,512,f)==512&&fgetc(f)==EOF);assert(!fclose(f));
    struct atlas_sd_layout_evidence e=evidence();
    struct atlas_sd_layout_result o;
    assert(atlas_sd_layout_check(m,512,&e,&o));
    assert(o.internal.major==179&&o.internal.minor==3&&o.exchange.major==179&&o.exchange.minor==4&&o.diskseq==42);
    for(unsigned i=0;i<512;i++){m[i]^=1;reject(m,512,&e);m[i]^=1;}
    reject(m,511,&e);reject(m,513,&e);reject(NULL,512,&e);reject(m,512,NULL);
    for(unsigned i=0;i<4;i++){
        struct atlas_sd_layout_evidence b=e;b.parts[i].index=0;reject(m,512,&b);
        b=e;b.parts[i].start++;reject(m,512,&b);
        b=e;b.parts[i].size--;reject(m,512,&b);
        b=e;b.parts[i].parent.minor++;reject(m,512,&b);
        b=e;b.parts[i].device=e.disk;reject(m,512,&b);
        b=e;b.parts[i].device=e.parts[(i+1)%4].device;reject(m,512,&b);
    }
    struct atlas_sd_layout_evidence b=e;b.diskseq=0;reject(m,512,&b);
    b=e;b.sector_bytes=4096;reject(m,512,&b);
    b=e;b.total_sectors=UINT64_C(1)<<32;reject(m,512,&b);
    b=e;b.total_sectors-=2048;reject(m,512,&b);
    b=e;b.part_count=3;reject(m,512,&b);b.part_count=5;reject(m,512,&b);
    b=e;b.disk.major=0;reject(m,512,&b);
    b=e;b.parts[2].device.major=0;reject(m,512,&b);
    b=e;b.total_sectors+=123;assert(atlas_sd_layout_check(m,512,&b,&o));
    assert(!atlas_sd_layout_check(m,512,&e,NULL));
    puts("PASS canonical MBR, 512 byte mutations, 36 identity/geometry cases, aligned tail");
}
