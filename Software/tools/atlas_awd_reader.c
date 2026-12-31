/* MIT — bounded AWD1 structural reader. No allocation, no raster decode,
 * no persistence, no MMIO. All file records are little-endian bytes. */
#include "atlas_awd_reader.h"
#include <stdbool.h>
#include <string.h>

#define AWD_MAX_DOC (4u*1024u*1024u)
#define AWD_MAX_IMAGE (2u*1024u*1024u)
#define AWD_MAX_TEXT 65535u
typedef struct {const uint8_t *data;size_t length,pos;int error;} cursor;
static const uint8_t *take(cursor *r,size_t n)
{
    if(r->error)return NULL;
    if(n>r->length-r->pos){r->error=AWD_TRUNCATED;return NULL;}
    const uint8_t *p=r->data+r->pos;r->pos+=n;return p;
}
static uint16_t le16(const uint8_t *p){return (uint16_t)((uint16_t)p[1]<<8|p[0]);}
static uint32_t le32(const uint8_t *p){return (uint32_t)p[3]<<24|(uint32_t)p[2]<<16|(uint32_t)p[1]<<8|p[0];}
static uint16_t be16(const uint8_t *p){return (uint16_t)((uint16_t)p[0]<<8|p[1]);}
static uint32_t be32(const uint8_t *p){return (uint32_t)p[0]<<24|(uint32_t)p[1]<<16|(uint32_t)p[2]<<8|p[3];}
static bool allowed(unsigned u)
{
    /* Frozen WRT2 Latin/accent/punctuation subset. No controls except
     * tab and LF, no CJK/RTL, private use, bidi control or surrogate. */
    static const uint16_t ranges[][2]={
        {9,10},{32,126},{160,172},{174,591},{768,879},
        {8192,8202},{8208,8233},{8239,8287},{8352,8384},{8592,8703},{9632,9727}
    };
    for(unsigned i=0;i<sizeof ranges/sizeof ranges[0];i++){
        if(u<ranges[i][0])return false;
        if(u<=ranges[i][1])return true;
    }
    return false;
}
static bool text_ok(const uint8_t *p,size_t n)
{
    size_t i=0;
    while(i<n){
        unsigned u=p[i++];
        if(u>=0x80){
            unsigned count,min;
            if(u>=0xc2&&u<=0xdf){u&=0x1f;count=1;min=0x80;}
            else if(u>=0xe0&&u<=0xef){u&=0xf;count=2;min=0x800;}
            else return false;
            if(count>n-i)return false;
            while(count--){unsigned b=p[i++];if((b&0xc0)!=0x80)return false;u=u<<6|(b&0x3f);}
            if(u<min)return false;
        }
        if(!allowed(u))return false;
    }
    return true;
}
static bool dims(uint32_t w,uint32_t h,uint16_t *pw,uint16_t *ph)
{
    if(!w||!h||w>2048||h>2048)return false;
    *pw=(uint16_t)w;*ph=(uint16_t)h;return true;
}
static uint32_t crc32_png(const uint8_t *p,size_t n)
{
    static const uint32_t nibble[16]={
        0x00000000u,0x1db71064u,0x3b6e20c8u,0x26d930acu,
        0x76dc4190u,0x6b6b51f4u,0x4db26158u,0x5005713cu,
        0xedb88320u,0xf00f9344u,0xd6d6a3e8u,0xcb61b38cu,
        0x9b64c2b0u,0x86d3d2d4u,0xa00ae278u,0xbdbdf21cu
    };
    uint32_t crc=0xffffffffu;
    while(n--){crc^=*p++;crc=(crc>>4)^nibble[crc&15u];crc=(crc>>4)^nibble[crc&15u];}
    return ~crc;
}
static bool png(const uint8_t *p,size_t n,uint16_t *pw,uint16_t *ph,bool full)
{
    static const uint8_t signature[]={137,80,78,71,13,10,26,10};
    if(n<45||memcmp(p,signature,8))return false;
    size_t pos=8;unsigned count=0,color=0;bool header=false,palette=false,idat=false,idat_closed=false;
    while(pos<n){
        if(++count>4096||n-pos<12)return false;
        uint32_t len=be32(p+pos);if(len>n-pos-12)return false;
        const uint8_t *typ=p+pos+4,*d=typ+4;
        if(crc32_png(typ,(size_t)len+4)!=be32(d+len))return false;
        if(!header){
            if(memcmp(typ,"IHDR",4)||len!=13||!dims(be32(d),be32(d+4),pw,ph))return false;
            unsigned depth=d[8];color=d[9];
            bool valid=(color==0&&(depth==1||depth==2||depth==4||depth==8||depth==16))||
                       (color==2&&(depth==8||depth==16))||(color==3&&(depth==1||depth==2||depth==4||depth==8))||
                       ((color==4||color==6)&&(depth==8||depth==16));
            if(!valid||d[10]||d[11]||d[12]>1)return false;
            if(!full)return true; /* validated immutable buffer: metadata only on visitor pass */
            header=true;
        }else if(!memcmp(typ,"IHDR",4))return false;
        else if(!memcmp(typ,"PLTE",4)){
            if(palette||idat||color==0||color==4||!len||len>768||len%3)return false;
            palette=true;
        }else if(!memcmp(typ,"IDAT",4)){
            if(idat_closed||(color==3&&!palette))return false;
            idat=true;
        }else if(!memcmp(typ,"IEND",4)){
            return idat&&!len&&pos+12==n;
        }else {
            /* Unknown critical chunks are not representable. Ancillary
             * bytes are not interpreted. APNG animation explicitly
             * unsupported even though its chunks are ancillary. */
            if(!(typ[0]&32)||!memcmp(typ,"acTL",4)||!memcmp(typ,"fcTL",4)||!memcmp(typ,"fdAT",4))return false;
            for(unsigned k=0;k<4;k++)if(!((typ[k]>='A'&&typ[k]<='Z')||(typ[k]>='a'&&typ[k]<='z')))return false;
            if(typ[2]&32)return false;
            if(idat)idat_closed=true;
        }
        pos+=(size_t)len+12;
    }
    return false;
}
static bool jpeg(const uint8_t *p,size_t n,uint16_t *pw,uint16_t *ph,bool full)
{
    if(n<16||p[0]!=0xff||p[1]!=0xd8)return false;
    size_t pos=2;bool frame=false,scan=false,entropy=false;
    unsigned markers=0;
    while(pos<n){
        if(entropy){
            while(pos<n&&p[pos]!=0xff)pos++;
            if(pos>=n)return false;
            size_t mark=pos++;while(pos<n&&p[pos]==0xff)pos++;
            if(pos>=n)return false;
            unsigned b=p[pos];
            if(b==0||(b>=0xd0&&b<=0xd7)){pos++;continue;}
            pos=mark;entropy=false;
        }
        if(++markers>4096||p[pos++]!=0xff)return false;
        while(pos<n&&p[pos]==0xff)pos++;
        if(pos>=n)return false;
        unsigned m=p[pos++];
        if(m==0xd9)return frame&&scan&&pos==n;
        if(m==0xd8||m==0||(m>=0xd0&&m<=0xd7)||m==1||n-pos<2)return false;
        unsigned len=be16(p+pos);
        if(len<2||len>n-pos)return false;
        const uint8_t *d=p+pos+2;unsigned size=len-2;
        if(m==0xc0||m==0xc1||m==0xc2){
            if(frame||size<6||d[0]!=8||!dims(be16(d+3),be16(d+1),pw,ph))return false;
            unsigned components=d[5];if((components!=1&&components!=3&&components!=4)||size!=6+3*components)return false;
            if(!full)return true; /* full entropy structure checked on first pass */
            frame=true;
        }else if(m==0xda){
            if(!frame||size<4||!d[0]||size!=4+2u*d[0])return false;
            scan=true;entropy=true;
        }else if(m>=0xc0&&m<=0xcf&&m!=0xc4)return false; /* unsupported coding modes */
        pos+=len;
    }
    return false;
}
static int scan(const void *buffer,size_t length,atlas_awd_visit visit,void *context,atlas_awd_info *info,size_t *where)
{
    cursor r={(const uint8_t *)buffer,length,0,AWD_OK};atlas_awd_info result={0};
    const uint8_t *h=take(&r,16);
    if(!h)goto bad;
    if(memcmp(h,"AWD1",4)||le16(h+4)!=1){r.error=AWD_HEADER;goto bad;}
    for(unsigned i=0;i<4;i++){result.margins[i]=le16(h+6+2*i);if(result.margins[i]<500||result.margins[i]>5000){r.error=AWD_BOUNDS;goto bad;}}
    unsigned pagew=21000u-result.margins[0]-result.margins[1],pageh=29700u-result.margins[2]-result.margins[3];
    result.paragraphs=le16(h+14);if(!result.paragraphs||result.paragraphs>256){r.error=AWD_BOUNDS;goto bad;}
    for(unsigned pi=0;pi<result.paragraphs;pi++){
        const uint8_t *p=take(&r,4);if(!p)goto bad;
        unsigned align=p[0],tc=p[1],ic=le16(p+2);
        if(align>3||tc>16||ic>2048u-result.items){r.error=AWD_BOUNDS;goto bad;}
        atlas_awd_event ev={0};ev.kind=AWD_PARAGRAPH;ev.paragraph_index=(uint16_t)pi;ev.item_index=UINT16_MAX;
        ev.alignment=(uint8_t)align;ev.tab_count=(uint8_t)tc;ev.item_count=(uint16_t)ic;ev.tabs_offset=(uint32_t)r.pos;
        const uint8_t *tabs=take(&r,tc*2u);if(!tabs)goto bad;
        unsigned previous=0;
        for(unsigned j=0;j<tc;j++){
            unsigned t=le16(tabs+2*j);if(t<=previous||t>=pagew){r.error=AWD_BOUNDS;goto bad;}previous=t;
        }
        if(visit&&visit(context,&ev)){r.error=AWD_STOP;goto bad;}
        result.items=(uint16_t)(result.items+ic);bool prev_text=false;unsigned prev_font=0,prev_size=0,prev_flags=0;
        for(unsigned ii=0;ii<ic;ii++){
            const uint8_t *kind=take(&r,1);if(!kind)goto bad;
            memset(&ev,0,sizeof ev);ev.kind=kind[0];ev.paragraph_index=(uint16_t)pi;ev.item_index=(uint16_t)ii;
            if(*kind==AWD_RUN){
                p=take(&r,5);if(!p)goto bad;
                unsigned font=p[0],size=p[1],flags=p[2],len=le16(p+3);
                if(font>=3||size<12||size>144||flags>=8||!len||len>AWD_MAX_TEXT-result.text_bytes){r.error=AWD_BOUNDS;goto bad;}
                if(prev_text&&font==prev_font&&size==prev_size&&flags==prev_flags){r.error=AWD_CANONICAL;goto bad;}
                ev.font=(uint8_t)font;ev.half_points=(uint8_t)size;ev.flags=(uint8_t)flags;
                ev.payload_offset=(uint32_t)r.pos;ev.payload_length=len;
                p=take(&r,len);if(!p)goto bad;if(!text_ok(p,len)){r.error=AWD_TEXT;goto bad;}
                result.text_bytes+=len;prev_text=true;prev_font=font;prev_size=size;prev_flags=flags;
            }else if(*kind==AWD_PICTURE){
                p=take(&r,11);if(!p)goto bad;
                unsigned mime=p[0],w=le16(p+1),height=le16(p+3),desc=le16(p+5);uint32_t len=le32(p+7);
                if(mime>=2||!w||w>pagew||!height||height>pageh||desc>512||!len||len>AWD_MAX_IMAGE||result.images>=16||
                   len>AWD_MAX_DOC-result.image_bytes){r.error=AWD_BOUNDS;goto bad;}
                ev.mime=(uint8_t)mime;ev.width=(uint16_t)w;ev.height=(uint16_t)height;ev.desc_length=(uint16_t)desc;ev.desc_offset=(uint32_t)r.pos;
                p=take(&r,desc);if(!p)goto bad;if(!text_ok(p,desc)){r.error=AWD_TEXT;goto bad;}
                ev.payload_offset=(uint32_t)r.pos;ev.payload_length=len;p=take(&r,len);if(!p)goto bad;
                if(!(mime?png(p,len,&ev.pixel_width,&ev.pixel_height,visit==NULL):jpeg(p,len,&ev.pixel_width,&ev.pixel_height,visit==NULL))){r.error=AWD_IMAGE;goto bad;}
                result.images++;result.image_bytes+=len;prev_text=false;
            }else {r.error=AWD_HEADER;goto bad;}
            if(visit&&visit(context,&ev)){r.error=AWD_STOP;goto bad;}
        }
    }
    if(r.pos!=length){r.error=AWD_CANONICAL;goto bad;}
    *info=result;if(where)*where=length;return AWD_OK;
bad:
    if(where)*where=r.pos;
    return r.error?r.error:AWD_HEADER;
}
int atlas_awd_validate(const void *data,size_t length,atlas_awd_info *info,size_t *where)
{
    if(where)*where=0;
    if(!info)return AWD_ARGUMENT;
    memset(info,0,sizeof *info);
    if(!data||length>AWD_MAX_DOC)return AWD_ARGUMENT;
    return scan(data,length,NULL,NULL,info,where);
}
int atlas_awd_walk(const void *data,size_t length,atlas_awd_visit visit,void *context,atlas_awd_info *info,size_t *where)
{
    if(!visit){if(info)memset(info,0,sizeof *info);if(where)*where=0;return AWD_ARGUMENT;}
    int rc=atlas_awd_validate(data,length,info,where);
    if(rc)return rc;
    atlas_awd_info again={0};
    rc=scan(data,length,visit,context,&again,where);
    if(rc!=AWD_OK&&rc!=AWD_STOP)memset(info,0,sizeof *info);
    return rc;
}
