#include "atlas_native_doc_witness_client.h"
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
#include <openssl/crypto.h>

enum { CAP=0,STATUS=1,GO=2,ECHO=3,DATA=4,ACK=15 };
enum { READY=1,BUSY=2,VALID=4,OK=8,FAULT=16,LIVE=32 };
#define ADW1 UINT32_C(0x31574441)
// Each build trusts exactly one clock-specific native image; never a runtime override.
#ifndef ATLAS_SYSTEM_CLOCK_HZ
#define ATLAS_SYSTEM_CLOCK_HZ 50000000
#endif
#ifndef ATLAS_NATIVE_HID_BOOT
#define ATLAS_NATIVE_HID_BOOT 0
#endif
#if ATLAS_NATIVE_HID_BOOT == 1 && ATLAS_SYSTEM_CLOCK_HZ == 45000000
static const uint8_t exact_rom[32]={0x51,0x98,0xf5,0x7d,0xb7,0x30,0xdf,0x8a,0x70,0x0f,0x79,0xb8,0xfb,0x3e,0xda,0x2d,0xea,0xc3,0x1c,0x92,0xf6,0x11,0x4f,0xda,0x6e,0x54,0x6e,0x4d,0xbe,0xb0,0x2a,0x5a};
#elif ATLAS_NATIVE_HID_BOOT != 0
#error Unsupported physical HID boot profile
#elif ATLAS_SYSTEM_CLOCK_HZ == 50000000
static const uint8_t exact_rom[32]={0xe9,0xc0,0x52,0x3f,0x13,0x19,0x5f,0xad,0xae,0xb8,0x11,0xe7,0x3c,0x2e,0x0c,0x5f,0x1c,0xb1,0x95,0xc0,0xaa,0x36,0x04,0xe0,0xef,0xf0,0xee,0xed,0x50,0x6c,0xf1,0xf7};
#elif ATLAS_SYSTEM_CLOCK_HZ == 45000000
static const uint8_t exact_rom[32]={0x32,0xf2,0x9b,0xd5,0x5b,0x1c,0xd0,0x37,0xc9,0xb1,0x42,0x48,0xfd,0x06,0x66,0x5f,0x5a,0xc6,0x13,0xc0,0x52,0x35,0x0c,0xff,0xa9,0x32,0x9d,0x64,0xf8,0xc2,0xd4,0xf9};
#else
#error Unsupported Atlas16 system clock profile
#endif
static const uint8_t exact_writer[32]={0xb9,0xeb,0x57,0x98,0x33,0x3e,0x36,0x05,0xaa,0x77,0x58,0x66,0xe5,0x46,0xec,0x76,0xa5,0xbc,0x91,0xcd,0xb3,0xed,0x0b,0xb5,0x44,0x8c,0xec,0x80,0x1a,0xf7,0xab,0x35};
struct atlas_doc_witness_client {
    atlas_doc_witness_io io;
    atlas_sup_transport transport;
    atlas_fwr_ingress ingress;
    atlas_fwr_receipt receipt;
    uint32_t nonce;
    unsigned limit;
    bool dead,busy,managed;
    atlas_doc_witness_lifetime_io lifetime;
    uint64_t reset_generation;
};
static bool same(const atlas_fwr_ingress *a,const atlas_fwr_ingress *b)
{
    return a->boot==b->boot&&a->lease==b->lease&&a->owner==b->owner;
}
static bool proof(const atlas_doc_witness_lifetime_io *io,atlas_doc_witness_lifetime *s)
{
    memset(s,0,sizeof *s);
    return io&&io->observe&&io->observe(io->context,s)==0&&s->reset_generation&&
        s->host_drained<=1&&s->cpu_drained<=1&&s->withdrawn<=1&&s->fresh_reset<=1;
}
static bool proof_same(const atlas_doc_witness_lifetime *a,const atlas_doc_witness_lifetime *b)
{
    return a->reset_generation==b->reset_generation&&a->host_drained==b->host_drained&&
        a->cpu_drained==b->cpu_drained&&a->withdrawn==b->withdrawn&&a->fresh_reset==b->fresh_reset;
}
static bool life_active(atlas_doc_witness_client *c)
{
    if(!c->managed)return true;
    atlas_doc_witness_lifetime s;
    return proof(&c->lifetime,&s)&&s.reset_generation==c->reset_generation&&!s.withdrawn&&!s.fresh_reset;
}
static bool live(atlas_doc_witness_client *c)
{
    return c->transport.live(c->transport.context,&c->ingress,&c->receipt)==1&&
        c->io.code_live(c->io.context,exact_rom,exact_writer)==1&&life_active(c);
}
static bool rd(atlas_doc_witness_client *c,unsigned register_word,uint32_t *value)
{
    return c->io.read32(c->io.context,register_word,value)==0;
}
static bool wr(atlas_doc_witness_client *c,unsigned register_word,uint32_t value)
{
    return c->io.write32(c->io.context,register_word,value)==0;
}
/* Only a full independently captured native request, or the exact
 * consumed IDLE receipt, is observable by this private C provider.
 * No guess from the guest header or the witness query fields. */
static bool snapshot(atlas_doc_witness_client *c,atlas_sup_status *s)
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
static uint64_t bits(const uint32_t w[11],unsigned first,unsigned n)
{
    uint64_t v=0;
    for(unsigned i=0;i<n;i++)v|=(uint64_t)((w[(first+i)/32]>>((first+i)%32))&1u)<<i;
    return v;
}
static bool decode(const atlas_doc_witness_client *c,const atlas_sup_status *s,
                   const uint32_t w[11],atlas_doc_wire_observed *o)
{
    if(w[10]>>26)return false;
    atlas_native_doc_record *r=&o->record;
    uint32_t state=(uint32_t)bits(w,0,3),delivery=(uint32_t)bits(w,3,32),id=(uint32_t)bits(w,170,32);
    r->length=(uint16_t)bits(w,35,16);r->bank=(uint16_t)bits(w,51,16);
    r->mode=(uint16_t)bits(w,67,16);r->owner=(uint16_t)bits(w,83,16);
    r->scrubbed=(uint16_t)bits(w,99,1);r->exclusive=(uint16_t)bits(w,100,1);
    r->frozen=(uint16_t)bits(w,101,1);r->marker=(uint16_t)bits(w,102,1);
    r->active_bank=(uint16_t)bits(w,103,16);r->active_mode=(uint16_t)bits(w,119,16);
    o->scope=(uint8_t)bits(w,135,3);r->version=(uint32_t)bits(w,138,32);
    r->ingress.owner=(uint16_t)bits(w,202,16);r->ingress.lease=bits(w,218,64);r->ingress.boot=bits(w,282,64);
    if(!same(&r->ingress,&c->ingress)||id!=s->id||state!=s->phase||!r->version||
       r->active_mode<1||r->active_mode>2||r->active_bank>1)return false;
    if(o->scope==DOC_WIRE_CAPTURE){
        if(state!=SUP_CLAIMED||!r->marker||!r->frozen||!r->exclusive||r->scrubbed||
           r->owner!=r->ingress.owner||r->mode!=r->active_mode||r->bank!=r->active_bank||
           r->length>1024||delivery)return false;
    }else{
        if(r->marker||r->frozen||!r->scrubbed||r->owner||r->mode||r->bank||r->length)return false;
        switch(o->scope){
        case DOC_WIRE_RELEASE:if(state!=SUP_CLAIMED||!r->exclusive||delivery)return false;break;
        case DOC_WIRE_DELIVERED:if(state!=SUP_IDLE||r->exclusive||delivery!=id)return false;break;
        case DOC_WIRE_DRAINING:if(state!=SUP_IDLE||delivery)return false;break;
        default:return false;
        }
    }
    r->receipt=c->receipt;memcpy(r->writer_digest,exact_writer,sizeof r->writer_digest);
    return true;
}
static bool wait_ready(atlas_doc_witness_client *c)
{
    for(unsigned i=0;i<c->limit;i++){
        uint32_t v;if(!rd(c,STATUS,&v))return false;
        if(v==(READY|LIVE))return true;
        if(v!=(BUSY|LIVE))return false;
    }
    return false;
}
static bool wait_result(atlas_doc_witness_client *c,uint32_t *value)
{
    for(unsigned i=0;i<c->limit;i++){
        uint32_t v;if(!rd(c,STATUS,&v))return false;
        if(v==(VALID|OK|LIVE)||v==(VALID|LIVE)){*value=v;return true;}
        if(v!=(BUSY|LIVE))return false;
    }
    return false;
}
static int observe(void *context,atlas_doc_wire_observed *out)
{
    atlas_doc_witness_client *c=context;
    if(!c||!out||c->busy||c->dead)return -1;
    c->busy=true;
    atlas_sup_status before,after;
    atlas_doc_wire_observed sample;memset(&sample,0,sizeof sample);
    uint32_t cap,status,echo,again,a[11]={0},b[11]={0};
    if(c->nonce==UINT32_MAX||!live(c)||!snapshot(c,&before)||
       !rd(c,CAP,&cap)||cap!=ADW1||!rd(c,STATUS,&status)||status!=(READY|LIVE))goto fail;
    const uint32_t nonce=++c->nonce;
    // Exactly one GO. No read, write or storage action is replayed after
    // an uncertain bus result. Only a verified exact response may ACK.
    if(!wr(c,GO,nonce)||!wait_result(c,&status)||!rd(c,ECHO,&echo)||echo!=nonce)goto fail;
    if(status!=(VALID|OK|LIVE)){
        // A known denied response can be drained, but it is never data.
        if(!wr(c,ACK,nonce)||!wait_ready(c))goto fail;
        goto fail;
    }
    for(unsigned i=0;i<11;i++)if(!rd(c,DATA+i,&a[i]))goto fail;
    for(unsigned i=0;i<11;i++)if(!rd(c,DATA+i,&b[i]))goto fail;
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
atlas_doc_witness_client *atlas_doc_witness_client_create(const atlas_doc_witness_io *io,
    const atlas_sup_transport *t,const atlas_fwr_ingress *g,const atlas_fwr_receipt *r,unsigned limit)
{
    if(!io||!io->read32||!io->write32||!io->code_live||!t||!t->step||!t->live||!g||!r||
       !g->boot||!g->lease||!g->owner||!limit||limit>1000000)return NULL;
    atlas_doc_capture *validation=NULL;
    if(atlas_doc_capture_open(g,r,&validation)!=FWR_OK)return NULL;
    atlas_doc_capture_close(validation);
    atlas_doc_witness_client *c=calloc(1,sizeof *c);
    if(!c)return NULL;
    c->io=*io;c->transport=*t;c->ingress=*g;c->receipt=*r;c->limit=limit;
    return c;
}
atlas_doc_witness_client *atlas_doc_witness_client_create_managed(const atlas_doc_witness_io *io,
    const atlas_sup_transport *t,const atlas_doc_witness_lifetime_io *lifetime,
    const atlas_fwr_ingress *g,const atlas_fwr_receipt *r,unsigned limit)
{
    if(!lifetime||!lifetime->observe)return NULL;
    /* Validate immutable inputs before any external witness access. */
    atlas_doc_witness_client *c=atlas_doc_witness_client_create(io,t,g,r,limit);
    if(!c)return NULL;
    atlas_doc_witness_lifetime a,b;
    if(!proof(lifetime,&a)||!a.fresh_reset||!a.withdrawn||!a.host_drained||!a.cpu_drained||
       t->live(t->context,g,r)!=0||!proof(lifetime,&b)||!proof_same(&a,&b)){
        atlas_doc_witness_client_destroy(c);return NULL;
    }
    c->managed=true;c->lifetime=*lifetime;c->reset_generation=a.reset_generation;
    return c;
}
int atlas_doc_witness_client_rebind(atlas_doc_witness_client *c,const atlas_fwr_ingress *g,const atlas_fwr_receipt *r)
{
    if(!c||!c->managed||c->busy||c->dead||!g||!r||g->boot!=c->ingress.boot||!g->owner||g->lease<=c->ingress.lease||c->nonce==UINT32_MAX)return -1;
    atlas_doc_capture *validation=NULL;
    if(atlas_doc_capture_open(g,r,&validation)!=FWR_OK)return -1;
    atlas_doc_capture_close(validation);
    atlas_doc_witness_lifetime a,b;
    if(!proof(&c->lifetime,&a)||a.reset_generation!=c->reset_generation)goto fault;
    if(a.fresh_reset&&c->nonce)goto fault;
    if(!a.withdrawn||!a.host_drained||!a.cpu_drained||
       c->transport.live(c->transport.context,&c->ingress,&c->receipt)!=0||
       c->transport.live(c->transport.context,g,r)!=0)return -1;
    if(!proof(&c->lifetime,&b)||!proof_same(&a,&b))goto fault;
    c->ingress=*g;c->receipt=*r;return 0; /* NEVER reset nonce */
fault:
    c->dead=true;return -1;
}
void atlas_doc_witness_client_writer_digest(uint8_t out[32])
{if(out)memcpy(out,exact_writer,32);}
int atlas_doc_witness_client_provider(atlas_doc_witness_client *c,atlas_doc_wire_provider *p)
{
    if(!c||!p||c->dead||c->busy)return -1;
    p->context=c;p->observe=observe;return 0;
}
void atlas_doc_witness_client_destroy(atlas_doc_witness_client *c)
{
    if(c){OPENSSL_cleanse(c,sizeof *c);free(c);}
}
