#include "atlas_aon1_fixture_pin.h"
#include "atlas_native_office_open_witness_client.h"
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
#include <openssl/crypto.h>

enum { CAP=0,STATUS=1,GO=2,ECHO=3,DATA=4,ACK=17 };
enum { READY=1,BUSY=2,VALID=4,OK=8,FAULT=16,LIVE=32 };
#define AOW3 UINT32_C(0x33574f41)
/* Exact source-only linked protected GUI image, not a target build. */
static const uint8_t exact_rom[32]={0x07,0xd5,0x51,0x94,0x23,0x27,0xdc,0x7a,0x99,0x8f,0x78,0xcb,0xc0,0xdf,0x73,0x73,0x3c,0x4e,0xaf,0x34,0x37,0x99,0xf1,0x30,0x27,0xc4,0x4e,0x70,0xc3,0xd4,0xb5,0x7a};
static const uint8_t hot_fixture_rom[32]={0x86,0x30,0xe6,0xb6,0xa7,0x36,0xb2,0xeb,0xeb,0x81,0xb6,0x67,0x57,0xe9,0x4b,0xda,0x46,0x07,0xb0,0x84,0x3d,0x39,0x90,0x5b,0x4a,0xaf,0x36,0x1d,0xaa,0x27,0xbe,0x02};
struct atlas_office_open_witness_client {
    const uint8_t *pin;
    atlas_office_open_witness_io io;
    atlas_sup_transport transport;
    atlas_fwr_ingress ingress;
    atlas_fwr_receipt receipt;
    uint32_t nonce,epoch;
    uint8_t profile;
    unsigned limit;
    bool dead,busy,managed;
    atlas_office_open_witness_lifetime_io lifetime;
    uint64_t reset_generation;
};
static bool same(const atlas_fwr_ingress *a,const atlas_fwr_ingress *b)
{
    return a->boot==b->boot&&a->lease==b->lease&&a->owner==b->owner;
}
static uint16_t total_for(uint8_t profile)
{
    switch(profile){case 1:return 260;case 2:return 286;case 3:return 298;default:return 0;}
}
static bool proof(const atlas_office_open_witness_lifetime_io *io,atlas_office_open_witness_lifetime *s)
{
    memset(s,0,sizeof *s);
    return io&&io->observe&&io->observe(io->context,s)==0&&s->reset_generation&&
        s->host_drained<=1&&s->cpu_drained<=1&&s->withdrawn<=1&&s->fresh_reset<=1;
}
static bool proof_same(const atlas_office_open_witness_lifetime *a,const atlas_office_open_witness_lifetime *b)
{
    return a->reset_generation==b->reset_generation&&a->host_drained==b->host_drained&&
        a->cpu_drained==b->cpu_drained&&a->withdrawn==b->withdrawn&&a->fresh_reset==b->fresh_reset;
}
static bool life_active(atlas_office_open_witness_client *c)
{
    if(!c->managed)return true;
    atlas_office_open_witness_lifetime s;
    return proof(&c->lifetime,&s)&&s.reset_generation==c->reset_generation&&!s.withdrawn&&!s.fresh_reset;
}
static bool live(atlas_office_open_witness_client *c)
{
    return c->transport.live(c->transport.context,&c->ingress,&c->receipt)==1&&
        c->io.code_live(c->io.context,c->pin,c->profile,c->epoch)==1&&life_active(c);
}
static bool rd(atlas_office_open_witness_client *c,unsigned register_word,uint32_t *value)
{
    return c->io.read32(c->io.context,register_word,value)==0;
}
static bool wr(atlas_office_open_witness_client *c,unsigned register_word,uint32_t value)
{
    return c->io.write32(c->io.context,register_word,value)==0;
}
/* Only a full independently captured native request, or the exact
 * consumed IDLE receipt, is observable by this private C provider.
 * No guess from the guest header or the witness query fields. */
static bool snapshot(atlas_office_open_witness_client *c,atlas_sup_status *s)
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
static uint64_t bits(const uint32_t w[13],unsigned first,unsigned n)
{
    uint64_t v=0;
    for(unsigned i=0;i<n;i++)v|=(uint64_t)((w[(first+i)/32]>>((first+i)%32))&1u)<<i;
    return v;
}
static bool decode(const atlas_office_open_witness_client *c,const atlas_sup_status *s,
                   const uint32_t w[13],atlas_office_open_observed *o)
{
    if(w[12]>>26)return false; /* six reserved high bits */
    o->candidate_crc=w[0];
    uint32_t state=(uint32_t)bits(w,32,3),delivery=(uint32_t)bits(w,35,32),id=(uint32_t)bits(w,234,32);
    o->scrubbed=(uint8_t)bits(w,67,1);o->exclusive=(uint8_t)bits(w,68,1);
    o->crc_verified=(uint8_t)bits(w,69,1);o->receiving=(uint8_t)bits(w,70,1);
    o->count=(uint16_t)bits(w,71,16);o->offset=(uint32_t)bits(w,87,16);o->total=(uint16_t)bits(w,103,16);
    o->freeze_epoch=(uint16_t)bits(w,119,16);o->session=(uint16_t)bits(w,135,16);
    o->profile=(uint8_t)bits(w,151,8);uint8_t flags=(uint8_t)bits(w,159,8);
    if((flags&0xf0u)||((flags&3u)!=1&&(flags&3u)!=2))return false;
    o->mode=flags&3u;o->old_bank=(flags>>2)&1u;o->current_bank=(flags>>3)&1u;o->scope=(uint8_t)bits(w,167,3);o->version=(uint32_t)bits(w,170,32);
    o->transport_epoch=(uint32_t)bits(w,202,32);o->ingress.owner=(uint16_t)bits(w,266,16);
    o->ingress.lease=bits(w,282,64);o->ingress.boot=bits(w,346,64);
    if(!same(&o->ingress,&c->ingress)||id!=s->id||state!=s->phase||o->transport_epoch!=c->epoch||
       !o->version||!o->session||o->session>32767||!o->freeze_epoch||o->freeze_epoch>32767||
       o->profile!=c->profile||o->total!=total_for(c->profile))return false;
    bool same_bank=o->old_bank==o->current_bank;
    if(o->scope==AOO_CHUNK){
        if(state!=SUP_CLAIMED||!same_bank||!o->receiving||o->crc_verified||!o->exclusive||o->scrubbed||o->candidate_crc||delivery||
           o->offset>=o->total||(o->offset%60u)||!o->count||o->count>60||(o->count&1u)||
           o->offset+o->count>o->total||(o->count!=60&&o->offset+o->count!=o->total))return false;
    }else{
        if(!o->crc_verified||o->offset!=o->total||o->count)return false;
        switch(o->scope){
        case AOO_COMMIT:if(state!=SUP_CLAIMED||!same_bank||!o->receiving||!o->exclusive||o->scrubbed||delivery)return false;break;
        case AOO_DELIVERED:if(state!=SUP_IDLE||same_bank||o->receiving||o->exclusive||!o->scrubbed||delivery!=id)return false;break;
        case AOO_DRAINING:if(state!=SUP_IDLE||!o->exclusive||delivery||(o->scrubbed&&(same_bank||o->receiving)))return false;break;
        default:return false;
        }
    }
    o->receipt=c->receipt;memcpy(o->rom,c->pin,sizeof o->rom);return true;
}
static bool wait_ready(atlas_office_open_witness_client *c)
{
    for(unsigned i=0;i<c->limit;i++){
        uint32_t v;if(!rd(c,STATUS,&v))return false;
        if(v==(READY|LIVE))return true;
        if(v!=(BUSY|LIVE))return false;
    }
    return false;
}
static bool wait_result(atlas_office_open_witness_client *c,uint32_t *value)
{
    for(unsigned i=0;i<c->limit;i++){
        uint32_t v;if(!rd(c,STATUS,&v))return false;
        if(v==(VALID|OK|LIVE)||v==(VALID|LIVE)){*value=v;return true;}
        if(v!=(BUSY|LIVE))return false;
    }
    return false;
}
static int observe(void *context,atlas_office_open_observed *out)
{
    atlas_office_open_witness_client *c=context;
    if(!c||!out||c->busy||c->dead)return -1;
    c->busy=true;
    atlas_sup_status before,after;
    atlas_office_open_observed sample;memset(&sample,0,sizeof sample);
    uint32_t cap,status,echo,again,a[13]={0},b[13]={0};
    if(c->nonce==UINT32_MAX||!live(c)||!snapshot(c,&before)||
       !rd(c,CAP,&cap)||cap!=AOW3||!rd(c,STATUS,&status)||status!=(READY|LIVE))goto fail;
    const uint32_t nonce=++c->nonce;
    // Exactly one GO. No read, write or storage action is replayed after
    // an uncertain bus result. Only a verified exact response may ACK.
    if(!wr(c,GO,nonce)||!wait_result(c,&status)||!rd(c,ECHO,&echo)||echo!=nonce)goto fail;
    if(status!=(VALID|OK|LIVE)){
        // A known denied response can be drained, but it is never data.
        if(!wr(c,ACK,nonce)||!wait_ready(c))goto fail;
        goto fail;
    }
    for(unsigned i=0;i<13;i++)if(!rd(c,DATA+i,&a[i]))goto fail;
    for(unsigned i=0;i<13;i++)if(!rd(c,DATA+i,&b[i]))goto fail;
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
static atlas_office_open_witness_client *create_pin(const atlas_office_open_witness_io *io,
    const atlas_sup_transport *t,const atlas_fwr_ingress *g,const atlas_fwr_receipt *r,uint32_t epoch,uint8_t profile,unsigned limit,const uint8_t *pin)
{
    if(!io||!io->read32||!io->write32||!io->code_live||!t||!t->step||!t->live||!g||!r||
       !g->boot||!g->lease||!g->owner||!epoch||!total_for(profile)||!limit||limit>1000000)return NULL;
    atlas_doc_capture *validation=NULL;uint16_t status=atlas_doc_capture_open(g,r,&validation);
    if(status!=FWR_OK)return NULL;
    atlas_doc_capture_close(validation);
    atlas_office_open_witness_client *c=calloc(1,sizeof *c);if(!c)return NULL;
    c->pin=pin;c->io=*io;c->transport=*t;c->ingress=*g;c->receipt=*r;c->epoch=epoch;c->profile=profile;c->limit=limit;
    return c;
}
atlas_office_open_witness_client *atlas_office_open_witness_client_create(const atlas_office_open_witness_io *io,
    const atlas_sup_transport *t,const atlas_fwr_ingress *g,const atlas_fwr_receipt *r,uint32_t epoch,uint8_t profile,unsigned limit)
{return create_pin(io,t,g,r,epoch,profile,limit,exact_rom);}
atlas_office_open_witness_client *atlas_office_open_witness_client_create_hot_fixture(const atlas_office_open_witness_io *io,
    const atlas_sup_transport *t,const atlas_fwr_ingress *g,const atlas_fwr_receipt *r,uint32_t epoch,uint8_t profile,unsigned limit)
{return create_pin(io,t,g,r,epoch,profile,limit,hot_fixture_rom);}
atlas_office_open_witness_client *atlas_office_open_witness_client_create_aon1_fixture(const atlas_office_open_witness_io *io,
    const atlas_sup_transport *t,const atlas_fwr_ingress *g,const atlas_fwr_receipt *r,uint32_t epoch,uint8_t profile,unsigned limit)
{return create_pin(io,t,g,r,epoch,profile,limit,atlas_aon1_fixture_pin);}
static atlas_office_open_witness_client *create_managed_pin(const atlas_office_open_witness_io *io,
    const atlas_sup_transport *t,const atlas_office_open_witness_lifetime_io *life,
    const atlas_fwr_ingress *g,const atlas_fwr_receipt *r,uint32_t epoch,uint8_t profile,unsigned limit,const uint8_t *pin)
{
    if(!life||!life->observe)return NULL;
    atlas_office_open_witness_client *c=create_pin(io,t,g,r,epoch,profile,limit,pin);
    if(!c)return NULL;
    atlas_office_open_witness_lifetime a,b;
    if(!proof(life,&a)||!a.fresh_reset||!a.withdrawn||!a.host_drained||!a.cpu_drained||
       t->live(t->context,g,r)!=0||!proof(life,&b)||!proof_same(&a,&b)){
        atlas_office_open_witness_client_destroy(c);return NULL;
    }
    c->managed=true;c->lifetime=*life;c->reset_generation=a.reset_generation;return c;
}
atlas_office_open_witness_client *atlas_office_open_witness_client_create_managed(const atlas_office_open_witness_io *io,
    const atlas_sup_transport *t,const atlas_office_open_witness_lifetime_io *life,
    const atlas_fwr_ingress *g,const atlas_fwr_receipt *r,uint32_t epoch,uint8_t profile,unsigned limit)
{return create_managed_pin(io,t,life,g,r,epoch,profile,limit,exact_rom);}
atlas_office_open_witness_client *atlas_office_open_witness_client_create_managed_hot_fixture(const atlas_office_open_witness_io *io,
    const atlas_sup_transport *t,const atlas_office_open_witness_lifetime_io *life,
    const atlas_fwr_ingress *g,const atlas_fwr_receipt *r,uint32_t epoch,uint8_t profile,unsigned limit)
{return create_managed_pin(io,t,life,g,r,epoch,profile,limit,hot_fixture_rom);}
atlas_office_open_witness_client *atlas_office_open_witness_client_create_managed_aon1_fixture(const atlas_office_open_witness_io *io,
    const atlas_sup_transport *t,const atlas_office_open_witness_lifetime_io *life,const atlas_fwr_ingress *g,const atlas_fwr_receipt *r,
    uint32_t epoch,uint8_t profile,unsigned limit)
{return create_managed_pin(io,t,life,g,r,epoch,profile,limit,atlas_aon1_fixture_pin);}
int atlas_office_open_witness_client_rebind(atlas_office_open_witness_client *c,const atlas_fwr_ingress *g,const atlas_fwr_receipt *r,uint32_t epoch)
{
    if(!c||!c->managed||c->busy||c->dead||!g||!r||g->boot!=c->ingress.boot||!g->owner||
       g->lease<=c->ingress.lease||epoch<=c->epoch||c->nonce==UINT32_MAX)return -1;
    atlas_doc_capture *validation=NULL;
    if(atlas_doc_capture_open(g,r,&validation)!=FWR_OK)return -1;
    atlas_doc_capture_close(validation);
    atlas_office_open_witness_lifetime a,b;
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
int atlas_office_open_witness_client_provider(atlas_office_open_witness_client *c,atlas_office_open_provider *p)
{
    if(!c||!p||c->dead||c->busy)return -1;
    *p=(atlas_office_open_provider){.context=c,.observe=observe};return 0;
}
void atlas_office_open_witness_client_destroy(atlas_office_open_witness_client *c)
{
    if(c){OPENSSL_cleanse(c,sizeof *c);free(c);}
}
