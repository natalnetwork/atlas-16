#include "atlas_sd_layout.h"
#include <string.h>
#define ALIGN UINT64_C(2048)
#define INTERNAL UINT64_C(16777216)
#define MIN_EXCHANGE UINT64_C(2097152)
static int same(struct atlas_sd_device a,struct atlas_sd_device b){
    return a.major==b.major&&a.minor==b.minor;
}
static void le32(unsigned char *p,uint64_t v){
    for(unsigned i=0;i<4;i++){p[i]=(unsigned char)(v&255);v>>=8;}
}
int atlas_sd_layout_check(const unsigned char *m,size_t n,
                          const struct atlas_sd_layout_evidence *e,
                          struct atlas_sd_layout_result *r){
    if(!r)return 0;
    memset(r,0,sizeof *r);
    if(!m||n!=512||!e||!e->diskseq||!e->disk.major||
       e->sector_bytes!=512||e->part_count!=4||
       e->total_sectors>=UINT64_C(4294967296))return 0;
    const uint64_t end=e->total_sectors/ALIGN*ALIGN;
    const uint64_t start[4]={2048,133120,137216,137216+INTERNAL};
    if(end<start[3]+MIN_EXCHANGE)return 0;
    const uint64_t count[4]={131072,4096,INTERNAL,end-start[3]};
    const unsigned char kind[4]={0x0c,0xa2,0x83,0x0c};
    unsigned char expected[512]={0};
    for(unsigned i=0;i<4;i++){
        const struct atlas_sd_layout_part *p=&e->parts[i];
        if(p->index!=i+1||!p->device.major||!same(p->parent,e->disk)||
           same(p->device,e->disk)||p->start!=start[i]||p->size!=count[i])return 0;
        for(unsigned j=0;j<i;j++)if(same(p->device,e->parts[j].device))return 0;
        unsigned char *b=expected+446+i*16;
        b[1]=b[5]=0xfe;b[2]=b[3]=b[6]=b[7]=0xff;b[4]=kind[i];
        le32(b+8,start[i]);le32(b+12,count[i]);
    }
    expected[510]=0x55;expected[511]=0xaa;
    if(memcmp(m,expected,sizeof expected))return 0;
    r->internal=e->parts[2].device;r->exchange=e->parts[3].device;r->diskseq=e->diskseq;
    return 1;
}
