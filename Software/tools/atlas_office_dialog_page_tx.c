#include "atlas_aon1_fixture_pin.h"
#include "atlas_office_dialog_page_tx.h"
#include "atlas_native_office_selection.h"
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
#include <openssl/evp.h>

enum { CAP=0,STATUS=1,CMD=2,GO=3,ECHO=4,REPLY=5,ACK=6 };
enum { READY=1,BUSY=2,VALID=4,OK=8,FAULT=16,LIVE=32,ARMED=64 };
enum { BEGIN=1,WORD=2,READBACK=3,PUBLISH=4 };
#define ADP1 UINT32_C(0x31504441)
static const uint8_t exact_rom[32]={
 0x5d,0x9c,0x06,0x95,0x0d,0x29,0x25,0xf4,0xe0,0xc6,0x0c,0xf6,0x46,0x86,0xfc,0x40,
 0xec,0x04,0x76,0xf1,0xd5,0x58,0x93,0xaa,0x08,0x45,0x5a,0x0d,0x1a,0x2d,0xea,0x3d
};
static const uint8_t capture_fixture_rom[32]={
 0x88,0x7d,0x70,0xaf,0xbd,0x65,0x2f,0xa5,0x1c,0x36,0x3d,0xa0,0xd0,0xe4,0x3f,0x80,
 0xe9,0x38,0x8a,0x3b,0xd3,0x9d,0xff,0x85,0xf8,0x9c,0x84,0x74,0x34,0x7d,0x1f,0xfd
};
static const uint8_t hot_fixture_rom[32]={
 0x86,0x30,0xe6,0xb6,0xa7,0x36,0xb2,0xeb,0xeb,0x81,0xb6,0x67,0x57,0xe9,0x4b,0xda,
 0x46,0x07,0xb0,0x84,0x3d,0x39,0x90,0x5b,0x4a,0xaf,0x36,0x1d,0xaa,0x27,0xbe,0x02
};
struct atlas_office_page_tx {
    atlas_office_page_tx_io io;
    const uint8_t *pin;
    uint64_t boot,generation;
    uint32_t nonce,last_serial,last_ticket;
    unsigned limit;
    bool dead,busy;
};
static bool ctx_valid(const atlas_office_page_context *x)
{
    return x->boot&&x->generation&&x->serial&&x->ticket&&x->owner&&x->profile>=1&&x->profile<=3&&x->mode==2&&
        x->bank<=1&&x->save<=1&&x->rows<=4&&x->first<=252&&!(x->first&3u)&&x->first+x->rows<=256&&
        (x->rows||!x->first)&&x->live==1&&x->host_drained<=1&&x->cpu_drained<=1&&x->host_fresh<=1&&x->cpu_fresh<=1&&x->published<=1;
}
static bool observe(const atlas_office_page_tx_io *io,const uint8_t *pin,atlas_office_page_context *x)
{
    memset(x,0,sizeof *x);return io->observe(io->context,pin,x)==0&&ctx_valid(x);
}
static bool same(const atlas_office_page_context *a,const atlas_office_page_context *b)
{
    return a->boot==b->boot&&a->generation==b->generation&&a->serial==b->serial&&a->ticket==b->ticket&&a->owner==b->owner&&
        a->keyseq==b->keyseq&&a->first==b->first&&a->profile==b->profile&&a->mode==b->mode&&a->bank==b->bank&&
        a->save==b->save&&a->rows==b->rows&&a->live==b->live&&!memcmp(a->page_sha256,b->page_sha256,32);
}
static uint16_t word(const uint8_t *b,unsigned i){return (uint16_t)(b[2*i]|((uint16_t)b[2*i+1]<<8));}
static bool valid_page(const uint8_t *p,const atlas_office_page_context *x)
{
    uint8_t sha[32];unsigned len=0;
    if(EVP_Digest(p,ATLAS_OFFICE_DIALOG_BYTES,sha,&len,EVP_sha256(),NULL)!=1||len!=32||memcmp(sha,x->page_sha256,32))return false;
    unsigned total=word(p,10),first=x->first,rows=x->rows;
    if(word(p,0)!=0x5044||word(p,1)!=1||word(p,2)!=(uint16_t)x->serial||word(p,3)!=(uint16_t)(x->serial>>16)||
       word(p,4)!=x->owner||word(p,5)!=x->profile||word(p,6)!=x->mode||word(p,7)!=x->bank||word(p,8)!=x->save||
       word(p,9)!=x->keyseq||word(p,11)!=first||word(p,12)!=rows||total>256||
       (rows?(total<=first||rows!=(total-first<4?total-first:4)):total!=0)||word(p,33)<2||word(p,33)>32767||word(p,34))return false;
    uint16_t sum=0;for(unsigned i=0;i<ATLAS_OFFICE_DIALOG_WORDS;i++)sum=(uint16_t)(sum+word(p,i));if(sum)return false;
    for(unsigned row=0;row<4;row++){
        char name[17]={0};unsigned n=0;bool ended=false;
        for(unsigned j=0;j<17;j++){
            uint16_t ch=word(p,36+17*row+j);
            if(!ch){ended=true;continue;}
            if(row>=rows||ended||j==16||!((ch>='A'&&ch<='Z')||(ch>='0'&&ch<='9')||(j&&(ch=='.'||ch=='_'||ch=='-'))))return false;
            name[n++]=(char)ch;
        }
        if(row<rows&&(!ended||n<5||memcmp(name+n-4,x->profile==1?".ASH":".ADB",4)))return false;
    }
    return true;
}
static bool rd(atlas_office_page_tx *c,unsigned i,uint32_t *v){return c->io.read32(c->io.context,i,v)==0;}
static bool wr(atlas_office_page_tx *c,unsigned i,uint32_t v){return c->io.write32(c->io.context,i,v)==0;}
static bool command(atlas_office_page_tx *c,unsigned op,unsigned index,uint16_t data,uint16_t *result)
{
    uint32_t status,echo,a,b;
    if(c->nonce==UINT32_MAX||!rd(c,STATUS,&status)||status!=(READY|LIVE))return false;
    uint32_t nonce=++c->nonce,cmd=(uint32_t)data<<16|index<<8|op;
    if(!wr(c,CMD,cmd)||!rd(c,STATUS,&status)||status!=(ARMED|LIVE)||!wr(c,GO,nonce))return false;
    bool complete=false;
    for(unsigned i=0;i<c->limit;i++){
        if(!rd(c,STATUS,&status))return false;
        if(status==(VALID|OK|LIVE)){complete=true;break;}
        if(status!=(BUSY|LIVE))return false;
    }
    if(!complete||!rd(c,ECHO,&echo)||echo!=nonce||!rd(c,REPLY,&a)||!rd(c,REPLY,&b)||a!=b||
       (a&0xffffu)!=(index<<8|op)||!rd(c,ECHO,&echo)||echo!=nonce||!rd(c,STATUS,&status)||status!=(VALID|OK|LIVE))return false;
    if(!wr(c,ACK,nonce)||!rd(c,STATUS,&status)||status!=(READY|LIVE))return false;
    *result=(uint16_t)(a>>16);return true;
}
static atlas_office_page_tx *create(const atlas_office_page_tx_io *io,unsigned limit,const uint8_t *pin)
{
    if(!io||!io->read32||!io->write32||!io->observe||!limit||limit>1000000)return NULL;
    atlas_office_page_context a,b;uint32_t cap,status;
    if(!observe(io,pin,&a)||!a.host_drained||!a.cpu_drained||!a.host_fresh||!a.cpu_fresh||a.published||
       io->read32(io->context,CAP,&cap)||cap!=ADP1||io->read32(io->context,STATUS,&status)||status!=(READY|LIVE)||
       !observe(io,pin,&b)||!same(&a,&b)||!b.host_drained||!b.cpu_drained||!b.host_fresh||!b.cpu_fresh||b.published)return NULL;
    atlas_office_page_tx *c=calloc(1,sizeof *c);if(!c)return NULL;
    c->io=*io;c->pin=pin;c->boot=a.boot;c->generation=a.generation;c->limit=limit;return c;
}
atlas_office_page_tx *atlas_office_dialog_page_tx_create(const atlas_office_page_tx_io *io,unsigned limit)
{return create(io,limit,exact_rom);}
atlas_office_page_tx *atlas_office_dialog_page_tx_create_capture_fixture(const atlas_office_page_tx_io *io,unsigned limit)
{return create(io,limit,capture_fixture_rom);}
atlas_office_page_tx *atlas_office_dialog_page_tx_create_hot_fixture(const atlas_office_page_tx_io *io,unsigned limit)
{return create(io,limit,hot_fixture_rom);}
atlas_office_page_tx *atlas_office_dialog_page_tx_create_aon1_fixture(const atlas_office_page_tx_io *io,unsigned limit)
{return create(io,limit,atlas_aon1_fixture_pin);}
int atlas_office_dialog_page_tx_send(atlas_office_page_tx *c,const void *bytes,size_t size)
{
    if(!c||c->dead||c->busy)return ATLAS_PAGE_ERROR;
    if(!bytes||size!=ATLAS_OFFICE_DIALOG_BYTES)return ATLAS_PAGE_INVALID;
    uint8_t immutable[ATLAS_OFFICE_DIALOG_BYTES];memcpy(immutable,bytes,sizeof immutable);
    const uint8_t *p=immutable;atlas_office_page_context before,mid,after;uint32_t cap;uint16_t result;
    c->busy=true;
    if(!observe(&c->io,c->pin,&before)||before.boot!=c->boot||before.generation!=c->generation)goto fail;
    if(!before.host_drained||!before.cpu_drained||before.published){c->busy=false;return ATLAS_PAGE_BUSY;}
    if((!c->last_serial&&(!before.host_fresh||!before.cpu_fresh))||
       (c->last_serial&&(before.host_fresh||before.cpu_fresh))||
       before.serial<=c->last_serial||before.ticket<=c->last_ticket||c->nonce>UINT32_MAX-210u)goto fail;
    if(!valid_page(p,&before)){c->busy=false;return ATLAS_PAGE_INVALID;}
    if(!rd(c,CAP,&cap)||cap!=ADP1||!command(c,BEGIN,0,0,&result)||result)goto fail;
    for(unsigned i=0;i<ATLAS_OFFICE_DIALOG_WORDS;i++)if(!command(c,WORD,i,word(p,i),&result)||result)goto fail;
    for(unsigned i=0;i<ATLAS_OFFICE_DIALOG_WORDS;i++)if(!command(c,READBACK,i,0,&result)||result!=word(p,i))goto fail;
    // No publish before all actual readback words match the exact page
    // and the independently supplied current context still matches.
    if(!observe(&c->io,c->pin,&mid)||!same(&before,&mid)||mid.published||mid.host_drained||mid.cpu_drained||mid.host_fresh||mid.cpu_fresh||
       !command(c,PUBLISH,0,0,&result)||result||!observe(&c->io,c->pin,&after)||!same(&before,&after)||!after.published||
       after.host_drained||after.cpu_drained||after.host_fresh||after.cpu_fresh)goto fail;
    c->last_serial=before.serial;c->last_ticket=before.ticket;c->busy=false;return ATLAS_PAGE_PUBLISHED;
fail:
    c->dead=true;c->busy=false;return ATLAS_PAGE_ERROR;
}
void atlas_office_dialog_page_tx_destroy(atlas_office_page_tx *c){if(c){memset(c,0,sizeof *c);free(c);}}
