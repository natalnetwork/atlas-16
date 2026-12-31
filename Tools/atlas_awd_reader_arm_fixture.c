/* Native ARM/host structural event fixture. Only regular test files. */
#include "atlas_awd_reader.h"
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
typedef struct {const uint8_t *base;uint64_t hash;unsigned count;} state;
static void byte(state *s,unsigned value){s->hash^=(uint8_t)value;s->hash*=UINT64_C(1099511628211);}
static void value(state *s,uint32_t v){for(unsigned i=0;i<4;i++){byte(s,v);v>>=8;}}
static int visit(void *ctx,const atlas_awd_event *e)
{
    state *s=ctx;s->count++;
    const uint32_t fields[]={e->kind,e->alignment,e->tab_count,e->font,e->half_points,e->flags,e->mime,e->paragraph_index,
        e->item_index,e->item_count,e->width,e->height,e->pixel_width,e->pixel_height,e->desc_length,e->tabs_offset,e->payload_offset,
        e->payload_length,e->desc_offset};
    for(size_t i=0;i<sizeof fields/sizeof fields[0];i++)value(s,fields[i]);
    if(e->kind==AWD_PARAGRAPH){for(unsigned i=0;i<2u*e->tab_count;i++)byte(s,s->base[e->tabs_offset+i]);}
    else {
        for(uint32_t i=0;i<e->payload_length;i++)byte(s,s->base[e->payload_offset+i]);
        for(unsigned i=0;i<e->desc_length;i++)byte(s,s->base[e->desc_offset+i]);
    }
    return 0;
}
int main(int argc,char **argv)
{
    if(argc!=2)return 2;
    FILE *f=fopen(argv[1],"rb");if(!f)return 2;
    const size_t cap=4u*1024u*1024u+1;uint8_t *data=malloc(cap);
    if(!data){fclose(f);return 2;}
    size_t n=fread(data,1,cap,f);if(ferror(f)){fclose(f);free(data);return 2;}fclose(f);
    state s={data,UINT64_C(14695981039346656037),0};atlas_awd_info info;size_t offset=0;
    int rc=atlas_awd_walk(data,n,visit,&s,&info,&offset);
    printf("rc=%d offset=%zu events=%u paragraphs=%u items=%u images=%u text=%" PRIu32 " raster=%" PRIu32 " checksum=%016" PRIx64 "\n",
      rc,offset,s.count,(unsigned)info.paragraphs,(unsigned)info.items,(unsigned)info.images,info.text_bytes,info.image_bytes,s.hash);
    free(data);return 0;
}
