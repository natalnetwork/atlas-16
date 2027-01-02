#include "atlas_aon1_fixture_pin.h"
#include "atlas_native_office_intent_client.h"
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

enum { CAP=0,STATUS=1,GO=2,SERIAL=3,ECHO=4,DATA=5,ACK=12 };
enum { READY=1,BUSY=2,VALID=4,OK=8,FAULT=16,LIVE=32,ARMED=64 };
#define AOI1 UINT32_C(0x31494f41)
static const uint8_t exact_rom[32]={
    0x5d,0x4f,0x43,0x53,0x35,0x71,0x06,0x3b,0xae,0xf3,0xb4,0x5b,0x68,0x66,0xa1,0xe6,
    0x66,0x5c,0x46,0x30,0x0f,0x7a,0x21,0xbe,0x6f,0x93,0x14,0xae,0x8a,0xd6,0xa0,0x9b
};
static const uint8_t hot_fixture_rom[32]={
 0x86,0x30,0xe6,0xb6,0xa7,0x36,0xb2,0xeb,0xeb,0x81,0xb6,0x67,0x57,0xe9,0x4b,0xda,
 0x46,0x07,0xb0,0x84,0x3d,0x39,0x90,0x5b,0x4a,0xaf,0x36,0x1d,0xaa,0x27,0xbe,0x02
};
struct atlas_office_intent_client {
    atlas_office_intent_io io;
    const uint8_t *pin;
    uint64_t boot,generation;
    uint32_t nonce,last_serial;
    atlas_office_intent_notice last;
    unsigned limit;
    bool dead,busy;
};
static bool ctx_valid(const atlas_office_intent_context *x)
{
    return x->boot&&x->generation&&x->owner&&x->profile>=1&&x->profile<=3&&
        (x->mode==1||x->mode==2)&&x->bank<=1&&x->live==1&&
        x->host_drained<=1&&x->cpu_drained<=1&&x->host_fresh<=1&&x->cpu_fresh<=1;
}
static bool context(const atlas_office_intent_io *io,const uint8_t *pin,atlas_office_intent_context *x)
{
    memset(x,0,sizeof *x);
    return io->observe(io->context,pin,x)==0&&ctx_valid(x);
}
static bool same_context(const atlas_office_intent_context *a,const atlas_office_intent_context *b)
{
    return a->boot==b->boot&&a->generation==b->generation&&a->owner==b->owner&&
        a->profile==b->profile&&a->mode==b->mode&&a->bank==b->bank&&a->live==b->live;
}
static bool same_notice(const atlas_office_intent_notice *a,const atlas_office_intent_notice *b)
{
    return a->boot==b->boot&&a->generation==b->generation&&a->serial==b->serial&&a->owner==b->owner&&
        a->key_sequence==b->key_sequence&&a->profile==b->profile&&a->mode==b->mode&&
        a->bank==b->bank&&a->save==b->save;
}
static bool rd(atlas_office_intent_client *c,unsigned i,uint32_t *v){return c->io.read32(c->io.context,i,v)==0;}
static bool wr(atlas_office_intent_client *c,unsigned i,uint32_t v){return c->io.write32(c->io.context,i,v)==0;}
static uint64_t bits(const uint32_t w[7],unsigned at,unsigned n)
{
    uint64_t v=0;for(unsigned i=0;i<n;i++)v|=(uint64_t)((w[(at+i)/32]>>((at+i)%32))&1u)<<i;return v;
}
static bool decode(const uint32_t w[7],const atlas_office_intent_context *x,uint32_t expected,atlas_office_intent_notice *n)
{
    if(w[6]>>18)return false; /* 14 reserved high bits */
    n->save=(uint8_t)bits(w,0,1);n->key_sequence=(uint16_t)bits(w,1,16);
    n->serial=(uint32_t)bits(w,17,32);n->bank=(uint8_t)bits(w,49,1);
    n->mode=(uint8_t)bits(w,50,8);n->profile=(uint8_t)bits(w,58,8);
    n->owner=(uint16_t)bits(w,66,16);n->generation=bits(w,82,64);n->boot=bits(w,146,64);
    return n->serial&&(!expected||n->serial==expected)&&n->boot==x->boot&&n->generation==x->generation&&
        n->owner==x->owner&&n->profile==x->profile&&n->mode==x->mode&&n->bank==x->bank;
}
static bool wait_status(atlas_office_intent_client *c,bool reply,uint32_t *status)
{
    for(unsigned i=0;i<c->limit;i++){
        uint32_t v;if(!rd(c,STATUS,&v))return false;
        if(reply?(v==(VALID|LIVE)||v==(VALID|OK|LIVE)):v==(READY|LIVE)){*status=v;return true;}
        if(v!=(BUSY|LIVE)&&(!reply?v!=LIVE:v!=(ARMED|LIVE)))return false;
    }
    return false;
}
static atlas_office_intent_client *create(const atlas_office_intent_io *io,unsigned limit,const uint8_t *pin)
{
    if(!io||!io->read32||!io->write32||!io->observe||!limit||limit>1000000)return NULL;
    atlas_office_intent_context a,b;uint32_t cap,status;
    if(!context(io,pin,&a)||!a.host_drained||!a.cpu_drained||!a.host_fresh||!a.cpu_fresh||
       io->read32(io->context,CAP,&cap)||cap!=AOI1||io->read32(io->context,STATUS,&status)||status!=(READY|LIVE)||
       !context(io,pin,&b)||!same_context(&a,&b)||!b.host_drained||!b.cpu_drained||!b.host_fresh||!b.cpu_fresh)return NULL;
    atlas_office_intent_client *c=calloc(1,sizeof *c);if(!c)return NULL;
    c->io=*io;c->pin=pin;c->boot=a.boot;c->generation=a.generation;c->limit=limit;return c;
}
atlas_office_intent_client *atlas_office_intent_client_create(const atlas_office_intent_io *io,unsigned limit)
{return create(io,limit,exact_rom);}
atlas_office_intent_client *atlas_office_intent_client_create_hot_fixture(const atlas_office_intent_io *io,unsigned limit)
{return create(io,limit,hot_fixture_rom);}
atlas_office_intent_client *atlas_office_intent_client_create_aon1_fixture(const atlas_office_intent_io *io,unsigned limit)
{return create(io,limit,atlas_aon1_fixture_pin);}
int atlas_office_intent_client_query(atlas_office_intent_client *c,uint32_t expected,atlas_office_intent_notice *out)
{
    if(!out)return ATLAS_INTENT_ERROR;
    memset(out,0,sizeof *out);
    if(!c||c->dead||c->busy)return ATLAS_INTENT_ERROR;
    c->busy=true;
    atlas_office_intent_context before,after;
    atlas_office_intent_notice n={0};
    uint32_t cap,status,echo,a[7]={0},b[7]={0};
    if(c->nonce==UINT32_MAX||!context(&c->io,c->pin,&before)||before.boot!=c->boot||before.generation!=c->generation||
       !before.host_drained||!before.cpu_drained||
       !rd(c,CAP,&cap)||cap!=AOI1||!rd(c,STATUS,&status)||status!=(READY|LIVE))goto fail;
    // One serial staging and one nonce GO. Never retry ambiguous bus IO.
    uint32_t nonce=++c->nonce;
    if(!wr(c,SERIAL,expected)||!rd(c,STATUS,&status)||status!=(ARMED|LIVE)||
       !wr(c,GO,nonce)||!wait_status(c,true,&status)||!rd(c,ECHO,&echo)||echo!=nonce)goto fail;
    bool observed=status==(VALID|OK|LIVE);
    for(unsigned i=0;i<7;i++)if(!rd(c,DATA+i,&a[i]))goto fail;
    for(unsigned i=0;i<7;i++)if(!rd(c,DATA+i,&b[i]))goto fail;
    if(memcmp(a,b,sizeof a)||!rd(c,ECHO,&echo)||echo!=nonce||
       !rd(c,STATUS,&status)||status!=(VALID|LIVE|(observed?OK:0)))goto fail;
    if(observed){
        if(!decode(a,&before,expected,&n)||n.serial<c->last_serial||
           (n.serial==c->last_serial&&!same_notice(&n,&c->last)))goto fail;
    }else for(unsigned i=0;i<7;i++)if(a[i])goto fail;
    if(!wr(c,ACK,nonce)||!wait_status(c,false,&status)||!context(&c->io,c->pin,&after)||
       !same_context(&before,&after)||!after.host_drained||!after.cpu_drained||
       after.host_fresh||after.cpu_fresh)goto fail;
    if(observed){c->last_serial=n.serial;c->last=n;*out=n;}
    c->busy=false;return observed?ATLAS_INTENT_OBSERVED:ATLAS_INTENT_NONE;
fail:
    c->dead=true;c->busy=false;return ATLAS_INTENT_ERROR;
}
void atlas_office_intent_client_destroy(atlas_office_intent_client *c){if(c){memset(c,0,sizeof *c);free(c);}}
