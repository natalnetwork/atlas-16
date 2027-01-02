#include "atlas_native_office_witness_client.h"
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
#include <openssl/crypto.h>

enum { CAP=0,STATUS=1,GO=2,ECHO=3,DATA=4,ACK=16 };
enum { READY=1,BUSY=2,VALID=4,OK=8,FAULT=16,LIVE=32 };
#define AOW2 UINT32_C(0x32574f41)
/* Exact source-only linked protected GUI image, not a target build. */
static const uint8_t exact_rom[32]={0xab,0xb0,0xe8,0x64,0x76,0x1b,0x57,0xbd,0x3c,0x5a,0xb8,0x2f,0x65,0xb7,0x41,0x6a,0xda,0x54,0xa1,0x5f,0xe7,0xb7,0x84,0x61,0x53,0x81,0x0e,0x1a,0x31,0xf2,0x06,0xe3};
struct atlas_office_witness_client {
    atlas_office_witness_io io;
    atlas_sup_transport transport;
    atlas_fwr_ingress ingress;
    atlas_fwr_receipt receipt;
    uint32_t nonce,epoch;
    uint8_t profile;
    unsigned limit;
    bool dead,busy,managed;
    atlas_office_witness_lifetime_io lifetime;
    uint64_t reset_generation;
};
static bool same(const atlas_fwr_ingress *a,const atlas_fwr_ingress *b)
{
    return a->boot==b->boot&&a->lease==b->lease&&a->owner==b->owner;
}
static uint16_t total_for(uint8_t profile)
{
    switch(profile){case 1:return 4348;case 2:return 4374;case 3:return 4394;default:return 0;}
}
static bool proof(const atlas_office_witness_lifetime_io *io,atlas_office_witness_lifetime *s)
{
    memset(s,0,sizeof *s);
    return io&&io->observe&&io->observe(io->context,s)==0&&s->reset_generation&&
        s->host_drained<=1&&s->cpu_drained<=1&&s->withdrawn<=1&&s->fresh_reset<=1;
}
static bool proof_same(const atlas_office_witness_lifetime *a,const atlas_office_witness_lifetime *b)
{
    return a->reset_generation==b->reset_generation&&a->host_drained==b->host_drained&&
        a->cpu_drained==b->cpu_drained&&a->withdrawn==b->withdrawn&&a->fresh_reset==b->fresh_reset;
}
static bool life_active(atlas_office_witness_client *c)
{
    if(!c->managed)return true;
    atlas_office_witness_lifetime s;
    return proof(&c->lifetime,&s)&&s.reset_generation==c->reset_generation&&!s.withdrawn&&!s.fresh_reset;
}
static bool live(atlas_office_witness_client *c)
{
    return c->transport.live(c->transport.context,&c->ingress,&c->receipt)==1&&
        c->io.code_live(c->io.context,exact_rom,c->profile,c->epoch)==1&&life_active(c);
}
static bool rd(atlas_office_witness_client *c,unsigned register_word,uint32_t *value)
{
    return c->io.read32(c->io.context,register_word,value)==0;
}
static bool wr(atlas_office_witness_client *c,unsigned register_word,uint32_t value)
{
    return c->io.write32(c->io.context,register_word,value)==0;
}
/* Only a full independently captured native request, or the exact
 * consumed IDLE receipt, is observable by this private C provider.
 * No guess from the guest header or the witness query fields. */
static bool snapshot(atlas_office_witness_client *c,atlas_sup_status *s)
{
    memset(s,0,sizeof *s);
    if(c->transport.step(c->transport.context,SUP_SNAPSHOT,&c->ingress,0,0,s)||
       !same(&s->tag,&c->ingress)||!s->id||s->armed!=1||s->request||
       s->read_valid||s->rejected||s->quiescent||s->word)return false;
    return (s->phase==SUP_CLAIMED&&s->cpu_words==282&&s->host_words==282)||
           (s->phase==SUP_IDLE&&!s->cpu_words&&!s->host_words);
}
static bool same_status(const atlas_sup_status *a,const atlas_sup_status *b)
{
    return same(&a->tag,&b->tag)&&a->id==b->id&&a->phase==b->phase&&
        a->cpu_words==b->cpu_words&&a->host_words==b->host_words;
}
/* Architectural bit numbering, independent of host struct layout.
 * No reinterpret cast, unaligned read, or shift by the type width. */
static uint64_t bits(const uint32_t w[12],unsigned first,unsigned n)
{
    uint64_t v=0;
    for(unsigned i=0;i<n;i++)v|=(uint64_t)((w[(first+i)/32]>>((first+i)%32))&1u)<<i;
    return v;
}
static bool decode(const atlas_office_witness_client *c,const atlas_sup_status *s,
                   const uint32_t w[12],atlas_office_wire_observed *o)
{
    if(w[11]>>26)return false; /* six reserved high bits */
    uint32_t state=(uint32_t)bits(w,0,3),delivery=(uint32_t)bits(w,3,32),id=(uint32_t)bits(w,202,32);
    o->scrubbed=(uint8_t)bits(w,35,1);o->exclusive=(uint8_t)bits(w,36,1);
    o->frozen=(uint8_t)bits(w,37,1);o->marker=(uint8_t)bits(w,38,1);
    o->count=(uint16_t)bits(w,39,16);o->offset=(uint32_t)bits(w,55,16);o->total=(uint16_t)bits(w,71,16);
    o->freeze_epoch=(uint16_t)bits(w,87,16);o->session=(uint16_t)bits(w,103,16);
    o->profile=(uint8_t)bits(w,119,8);uint8_t flags=(uint8_t)bits(w,127,8);
    if(flags!=1&&flags!=2&&flags!=5&&flags!=6)return false;
    o->mode=flags&3u;o->bank=flags>>2;o->scope=(uint8_t)bits(w,135,3);o->version=(uint32_t)bits(w,138,32);
    o->transport_epoch=(uint32_t)bits(w,170,32);o->ingress.owner=(uint16_t)bits(w,234,16);
    o->ingress.lease=bits(w,250,64);o->ingress.boot=bits(w,314,64);
    if(!same(&o->ingress,&c->ingress)||id!=s->id||state!=s->phase||o->transport_epoch!=c->epoch||
       !o->version||!o->session||o->session>32767||!o->freeze_epoch||o->freeze_epoch>32767||
       o->profile!=c->profile||o->total!=total_for(c->profile))return false;
    if(o->scope==AOW_CAPTURE){
        if(state!=SUP_CLAIMED||!o->marker||!o->frozen||!o->exclusive||o->scrubbed||delivery||
           o->offset>=o->total||(o->offset%512u)||!o->count||o->count>512||
           o->offset+o->count>o->total||(o->count!=512&&o->offset+o->count!=o->total))return false;
    }else{
        if(o->marker||o->frozen||!o->scrubbed||o->offset!=o->total||o->count)return false;
        switch(o->scope){
        case AOW_RELEASE:if(state!=SUP_CLAIMED||!o->exclusive||delivery)return false;break;
        case AOW_DELIVERED:if(state!=SUP_IDLE||o->exclusive||delivery!=id)return false;break;
        case AOW_DRAINING:if(state!=SUP_IDLE||delivery)return false;break;
        default:return false;
        }
    }
    o->receipt=c->receipt;memcpy(o->rom,exact_rom,sizeof o->rom);return true;
}
static bool wait_ready(atlas_office_witness_client *c)
{
    for(unsigned i=0;i<c->limit;i++){
        uint32_t v;if(!rd(c,STATUS,&v))return false;
        if(v==(READY|LIVE))return true;
        if(v!=(BUSY|LIVE))return false;
    }
    return false;
}
static bool wait_result(atlas_office_witness_client *c,uint32_t *value)
{
    for(unsigned i=0;i<c->limit;i++){
        uint32_t v;if(!rd(c,STATUS,&v))return false;
        if(v==(VALID|OK|LIVE)||v==(VALID|LIVE)){*value=v;return true;}
        if(v!=(BUSY|LIVE))return false;
    }
    return false;
}
static int observe(void *context,atlas_office_wire_observed *out)
{
    atlas_office_witness_client *c=context;
    if(!c||!out||c->busy||c->dead)return -1;
    c->busy=true;
    atlas_sup_status before,after;
    atlas_office_wire_observed sample;memset(&sample,0,sizeof sample);
    uint32_t cap,status,echo,again,a[12]={0},b[12]={0};
    if(c->nonce==UINT32_MAX||!live(c)||!snapshot(c,&before)||
       !rd(c,CAP,&cap)||cap!=AOW2||!rd(c,STATUS,&status)||status!=(READY|LIVE))goto fail;
    const uint32_t nonce=++c->nonce;
    // Exactly one GO. No read, write or storage action is replayed after
    // an uncertain bus result. Only a verified exact response may ACK.
    if(!wr(c,GO,nonce)||!wait_result(c,&status)||!rd(c,ECHO,&echo)||echo!=nonce)goto fail;
    if(status!=(VALID|OK|LIVE)){
        // A known denied response can be drained, but it is never data.
        if(!wr(c,ACK,nonce)||!wait_ready(c))goto fail;
        goto fail;
    }
    for(unsigned i=0;i<12;i++)if(!rd(c,DATA+i,&a[i]))goto fail;
    for(unsigned i=0;i<12;i++)if(!rd(c,DATA+i,&b[i]))goto fail;
    if(memcmp(a,b,sizeof a)||!rd(c,ECHO,&again)||again!=nonce||
       !rd(c,STATUS,&status)||status!=(VALID|OK|LIVE)||!decode(c,&before,a,&sample))goto fail;
    if(!wr(c,ACK,nonce)||!wait_ready(c)||!snapshot(c,&after)||!same_status(&before,&after)||!live(c))goto fail;
    *out=sample;c->busy=false;OPENSSL_cleanse(a,sizeof a);OPENSSL_cleanse(b,sizeof b);OPENSSL_cleanse(&sample,sizeof sample);return 0;
fail:
    // A caller cannot retry, mint a new nonce, or recover old metadata.
    // Supervisor independently fences the transport; coordinated reset
    // is required to dispose of any unacknowledged witness result.
    c->dead=true;c->busy=false;OPENSSL_cleanse(a,sizeof a);OPENSSL_cleanse(b,sizeof b);OPENSSL_cleanse(&sample,sizeof sample);return -1;
}
atlas_office_witness_client *atlas_office_witness_client_create(const atlas_office_witness_io *io,
    const atlas_sup_transport *t,const atlas_fwr_ingress *g,const atlas_fwr_receipt *r,uint32_t epoch,uint8_t profile,unsigned limit)
{
    if(!io||!io->read32||!io->write32||!io->code_live||!t||!t->step||!t->live||!g||!r||
       !g->boot||!g->lease||!g->owner||!epoch||!total_for(profile)||!limit||limit>1000000)return NULL;
    atlas_doc_capture *validation=NULL;uint16_t status=atlas_doc_capture_open(g,r,&validation);
    if(status!=FWR_OK)return NULL;
    atlas_doc_capture_close(validation);
    atlas_office_witness_client *c=calloc(1,sizeof *c);if(!c)return NULL;
    c->io=*io;c->transport=*t;c->ingress=*g;c->receipt=*r;c->epoch=epoch;c->profile=profile;c->limit=limit;
    return c;
}
atlas_office_witness_client *atlas_office_witness_client_create_managed(const atlas_office_witness_io *io,
    const atlas_sup_transport *t,const atlas_office_witness_lifetime_io *life,
    const atlas_fwr_ingress *g,const atlas_fwr_receipt *r,uint32_t epoch,uint8_t profile,unsigned limit)
{
    if(!life||!life->observe)return NULL;
    atlas_office_witness_client *c=atlas_office_witness_client_create(io,t,g,r,epoch,profile,limit);
    if(!c)return NULL;
    atlas_office_witness_lifetime a,b;
    if(!proof(life,&a)||!a.fresh_reset||!a.withdrawn||!a.host_drained||!a.cpu_drained||
       t->live(t->context,g,r)!=0||!proof(life,&b)||!proof_same(&a,&b)){
        atlas_office_witness_client_destroy(c);return NULL;
    }
    c->managed=true;c->lifetime=*life;c->reset_generation=a.reset_generation;return c;
}
int atlas_office_witness_client_rebind(atlas_office_witness_client *c,const atlas_fwr_ingress *g,const atlas_fwr_receipt *r,uint32_t epoch)
{
    if(!c||!c->managed||c->busy||c->dead||!g||!r||g->boot!=c->ingress.boot||!g->owner||
       g->lease<=c->ingress.lease||epoch<=c->epoch||c->nonce==UINT32_MAX)return -1;
    atlas_doc_capture *validation=NULL;
    if(atlas_doc_capture_open(g,r,&validation)!=FWR_OK)return -1;
    atlas_doc_capture_close(validation);
    atlas_office_witness_lifetime a,b;
    if(!proof(&c->lifetime,&a)||a.reset_generation!=c->reset_generation)goto fault;
    if(a.fresh_reset&&c->nonce)goto fault;
    if(!a.withdrawn||!a.host_drained||!a.cpu_drained||
       c->transport.live(c->transport.context,&c->ingress,&c->receipt)!=0||
       c->transport.live(c->transport.context,g,r)!=0)return -1;
    if(!proof(&c->lifetime,&b)||!proof_same(&a,&b))goto fault;
    c->ingress=*g;c->receipt=*r;c->epoch=epoch;return 0;
fault:
    c->dead=true;return -1;
}
int atlas_office_witness_client_provider(atlas_office_witness_client *c,atlas_office_wire_provider *p)
{
    if(!c||!p||c->dead||c->busy)return -1;
    *p=(atlas_office_wire_provider){.context=c,.observe=observe};return 0;
}
void atlas_office_witness_client_destroy(atlas_office_witness_client *c)
{
    if(c){OPENSSL_cleanse(c,sizeof *c);free(c);}
}
