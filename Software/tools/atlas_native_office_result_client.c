#include "atlas_aon1_fixture_pin.h"
#include "atlas_native_office_result_client.h"
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
enum {CAP=0,STATUS=1,GO=2,ECHO=3,DATA=4,ACK=12};
enum {READY=1,BUSY=2,VALID=4,OK=8,FAULT=16,LIVE=32};
#define AOR1 UINT32_C(0x31524f41)
static const uint8_t pin[32]={
 0x86,0x30,0xe6,0xb6,0xa7,0x36,0xb2,0xeb,0xeb,0x81,0xb6,0x67,0x57,0xe9,0x4b,0xda,
 0x46,0x07,0xb0,0x84,0x3d,0x39,0x90,0x5b,0x4a,0xaf,0x36,0x1d,0xaa,0x27,0xbe,0x02
};
struct atlas_office_result_client{
    atlas_office_result_io io;
    const uint8_t *fixture_pin;
    uint64_t boot,generation;
    uint32_t nonce,last_serial,last_ticket;
    atlas_office_dialog_result last;
    atlas_office_result_context bound;
    unsigned limit;
    bool dead,busy,has_result;
};
static bool ctx(const atlas_office_result_io *io,const uint8_t *fixture_pin,atlas_office_result_context *x)
{
    memset(x,0,sizeof *x);
    return !io->observe(io->context,fixture_pin,x)&&x->boot&&x->generation&&x->serial&&x->ticket&&x->owner&&
      x->profile>=1&&x->profile<=3&&x->mode==2&&x->bank<=1&&x->save<=1&&x->live==1&&
      x->host_drained<=1&&x->cpu_drained<=1&&x->host_fresh<=1&&x->cpu_fresh<=1;
}
static bool same_ctx(const atlas_office_result_context *a,const atlas_office_result_context *b)
{
    return a->boot==b->boot&&a->generation==b->generation&&a->serial==b->serial&&a->ticket==b->ticket&&
      a->owner==b->owner&&a->profile==b->profile&&a->mode==b->mode&&a->bank==b->bank&&a->save==b->save&&a->live==b->live;
}
static bool same_result(const atlas_office_dialog_result *a,const atlas_office_dialog_result *b)
{
    return a->serial==b->serial&&a->ticket==b->ticket&&a->owner==b->owner&&a->index==b->index&&
      a->profile==b->profile&&a->mode==b->mode&&a->bank==b->bank&&a->save==b->save&&a->canceled==b->canceled;
}
static uint64_t bits(const uint32_t w[8],unsigned at,unsigned n)
{
    uint64_t v=0;for(unsigned i=0;i<n;i++)v|=(uint64_t)((w[(at+i)/32]>>((at+i)%32))&1u)<<i;return v;
}
static bool decode(const uint32_t w[8],const atlas_office_result_context *x,atlas_office_dialog_result *r)
{
    if(w[7]>>12)return false;
    r->index=(uint16_t)bits(w,0,9);r->canceled=(uint8_t)bits(w,9,1);
    r->ticket=(uint32_t)bits(w,10,32);r->serial=(uint32_t)bits(w,42,32);
    r->save=(uint8_t)bits(w,74,1);r->bank=(uint8_t)bits(w,75,1);
    r->mode=(uint8_t)bits(w,76,8);r->profile=(uint8_t)bits(w,84,8);r->owner=(uint16_t)bits(w,92,16);
    return bits(w,108,64)==x->generation&&bits(w,172,64)==x->boot&&r->serial==x->serial&&r->ticket==x->ticket&&
      r->owner==x->owner&&r->profile==x->profile&&r->mode==x->mode&&r->bank==x->bank&&r->save==x->save&&
      (r->canceled?r->index==511:r->index<=255);
}
static bool rd(atlas_office_result_client *c,unsigned i,uint32_t *v){return !c->io.read32(c->io.context,i,v);}
static bool wr(atlas_office_result_client *c,unsigned i,uint32_t v){return !c->io.write32(c->io.context,i,v);}
static bool wait_status(atlas_office_result_client *c,bool reply,uint32_t *status)
{
    for(unsigned i=0;i<c->limit;i++){
        uint32_t v;if(!rd(c,STATUS,&v))return false;
        if(reply?(v==(VALID|LIVE)||v==(VALID|OK|LIVE)):v==(READY|LIVE)){*status=v;return true;}
        if(v!=(BUSY|LIVE)&&(!reply?v!=LIVE:false))return false;
    }
    return false;
}
static atlas_office_result_client *create(const atlas_office_result_io *io,unsigned limit,const uint8_t *fixture_pin)
{
    if(!io||!io->read32||!io->write32||!io->observe||!limit||limit>1000000)return NULL;
    atlas_office_result_context a,b;uint32_t cap,status;
    if(!ctx(io,fixture_pin,&a)||!a.host_drained||!a.cpu_drained||!a.host_fresh||!a.cpu_fresh||
      io->read32(io->context,CAP,&cap)||cap!=AOR1||io->read32(io->context,STATUS,&status)||status!=(READY|LIVE)||
      !ctx(io,fixture_pin,&b)||!same_ctx(&a,&b)||!b.host_drained||!b.cpu_drained||!b.host_fresh||!b.cpu_fresh)return NULL;
    atlas_office_result_client *c=calloc(1,sizeof *c);if(!c)return NULL;
    c->io=*io;c->fixture_pin=fixture_pin;c->boot=a.boot;c->generation=a.generation;c->limit=limit;return c;
}
atlas_office_result_client *atlas_office_result_client_create_hot_fixture(const atlas_office_result_io *io,unsigned limit)
{return create(io,limit,pin);}
atlas_office_result_client *atlas_office_result_client_create_aon1_fixture(const atlas_office_result_io *io,unsigned limit)
{return create(io,limit,atlas_aon1_fixture_pin);}
int atlas_office_result_client_query(atlas_office_result_client *c,uint32_t serial,uint32_t ticket,atlas_office_dialog_result *out)
{
    if(!out)return -1;
    memset(out,0,sizeof *out);if(!c||c->dead||c->busy)return -1;
    c->busy=true;atlas_office_result_context before,after;atlas_office_dialog_result result={0};
    uint32_t cap,status,echo,a[8]={0},b[8]={0};
    bool repeated=serial==c->last_serial&&ticket==c->last_ticket;
    if(!serial||!ticket||(!repeated&&(serial<=c->last_serial||ticket<=c->last_ticket))||c->nonce==UINT32_MAX||
      !ctx(&c->io,c->fixture_pin,&before)||before.boot!=c->boot||before.generation!=c->generation||before.serial!=serial||before.ticket!=ticket||
      (repeated&&!same_ctx(&before,&c->bound))||!before.host_drained||!before.cpu_drained||!rd(c,CAP,&cap)||cap!=AOR1||!rd(c,STATUS,&status)||status!=(READY|LIVE))goto fail;
    // Spend the requested identity even if the CPU returns no result.
    // Same exact identity may be re-observed, but neither field can
    // move backward, and none of its other bound fields may change.
    if(!repeated){c->last_serial=serial;c->last_ticket=ticket;c->bound=before;c->has_result=false;memset(&c->last,0,sizeof c->last);}
    uint32_t nonce=++c->nonce;
    if(!wr(c,GO,nonce)||!wait_status(c,true,&status)||!rd(c,ECHO,&echo)||echo!=nonce)goto fail;
    bool observed=status==(VALID|OK|LIVE);
    for(unsigned i=0;i<8;i++)if(!rd(c,DATA+i,&a[i]))goto fail;
    for(unsigned i=0;i<8;i++)if(!rd(c,DATA+i,&b[i]))goto fail;
    if(memcmp(a,b,sizeof a)||!rd(c,ECHO,&echo)||echo!=nonce||!rd(c,STATUS,&status)||status!=(VALID|LIVE|(observed?OK:0)))goto fail;
    if(observed){
        if(!decode(a,&before,&result)||(c->has_result&&!same_result(&result,&c->last)))goto fail;
    }else for(unsigned i=0;i<8;i++)if(a[i])goto fail;
    if(!wr(c,ACK,nonce)||!wait_status(c,false,&status)||!ctx(&c->io,c->fixture_pin,&after)||!same_ctx(&before,&after)||
      !after.host_drained||!after.cpu_drained||after.host_fresh||after.cpu_fresh)goto fail;
    if(observed){c->has_result=true;c->last=result;*out=result;}
    c->busy=false;return observed?1:0;
fail:
    c->dead=true;c->busy=false;return -1;
}
void atlas_office_result_client_destroy(atlas_office_result_client *c){if(c){memset(c,0,sizeof *c);free(c);}}
