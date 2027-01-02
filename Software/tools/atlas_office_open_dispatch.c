#include "atlas_aon1_fixture_pin.h"
#include "atlas_office_open_dispatch.h"
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
#include <openssl/crypto.h>
/* Exact ADPH1 source fixture only, not released target authorization. */
static const uint8_t pin[32]={0x86,0x30,0xe6,0xb6,0xa7,0x36,0xb2,0xeb,0xeb,0x81,0xb6,0x67,0x57,0xe9,0x4b,0xda,0x46,0x07,0xb0,0x84,0x3d,0x39,0x90,0x5b,0x4a,0xaf,0x36,0x1d,0xaa,0x27,0xbe,0x02};
struct atlas_office_open_dispatch {
    atlas_office_dialog_choice *choice;
    atlas_office_open_route *route;
    atlas_office_open_dispatch_io io;
    const uint8_t *fixture_pin;
    atlas_office_selection_plan plan;
    uint32_t serial_high,ticket_high;
    bool pending,dead,busy;
};
static bool same_notice(const atlas_office_intent_notice *a,const atlas_office_intent_notice *b)
{
    return a->boot==b->boot&&a->generation==b->generation&&a->serial==b->serial&&a->owner==b->owner&&
      a->key_sequence==b->key_sequence&&a->profile==b->profile&&a->mode==b->mode&&a->bank==b->bank&&a->save==b->save;
}
static bool same_receipt(const atlas_fwr_receipt *a,const atlas_fwr_receipt *b)
{
    return a->generation==b->generation&&a->sectors==b->sectors&&
      !memcmp(a->image_name,b->image_name,sizeof a->image_name)&&!CRYPTO_memcmp(a->digest,b->digest,32);
}
static bool same_ingress(const atlas_fwr_ingress *a,const atlas_fwr_ingress *b)
{return a->boot==b->boot&&a->lease==b->lease&&a->owner==b->owner;}
static bool matches(const atlas_office_open_dispatch *d,const atlas_office_open_dispatch_context *x)
{
    const atlas_office_intent_notice *n=&d->plan.notice;
    return same_notice(n,&x->notice)&&x->ticket==d->ticket_high&&same_receipt(&d->plan.receipt,&x->receipt)&&
      x->ingress.boot==n->boot&&x->ingress.owner==n->owner&&x->ingress.lease&&x->epoch&&
      x->version&&x->session&&x->session<=32767&&x->freeze&&x->freeze<=32767&&
      x->clean==1&&x->result_closed==1&&x->rearmed==1&&!x->notice_pending&&x->grant_live==1;
}
static bool same(const atlas_office_open_dispatch_context *a,const atlas_office_open_dispatch_context *b)
{
    return same_notice(&a->notice,&b->notice)&&a->ticket==b->ticket&&same_receipt(&a->receipt,&b->receipt)&&
      same_ingress(&a->ingress,&b->ingress)&&a->epoch==b->epoch&&a->version==b->version&&a->session==b->session&&a->freeze==b->freeze&&
      a->clean==b->clean&&a->result_closed==b->result_closed&&a->rearmed==b->rearmed&&a->notice_pending==b->notice_pending&&a->grant_live==b->grant_live;
}
static void clear(atlas_office_open_dispatch *d){d->pending=false;OPENSSL_cleanse(&d->plan,sizeof d->plan);}
static uint16_t fence(atlas_office_open_dispatch *d,uint16_t code)
{
    clear(d);d->dead=true;d->io.revoke(d->io.context);d->busy=false;return code;
}
static atlas_office_open_dispatch *create(atlas_office_dialog_choice *choice,atlas_office_open_route *route,const atlas_office_open_dispatch_io *io,const uint8_t *fixture_pin)
{
    if(!choice||!route||!io||!io->observe||!io->revoke)return NULL;
    atlas_office_open_dispatch *d=calloc(1,sizeof *d);if(!d)return NULL;
    d->choice=choice;d->route=route;d->io=*io;d->fixture_pin=fixture_pin;return d;
}
atlas_office_open_dispatch *atlas_office_open_dispatch_create(atlas_office_dialog_choice *choice,atlas_office_open_route *route,const atlas_office_open_dispatch_io *io)
{return create(choice,route,io,pin);}
atlas_office_open_dispatch *atlas_office_open_dispatch_create_aon1_fixture(atlas_office_dialog_choice *choice,atlas_office_open_route *route,const atlas_office_open_dispatch_io *io)
{return create(choice,route,io,atlas_aon1_fixture_pin);}
uint16_t atlas_office_open_dispatch_resolve(atlas_office_open_dispatch *d,uint32_t serial,uint32_t ticket)
{
    if(!d||d->dead||d->busy||!serial||!ticket||serial<=d->serial_high||ticket<=d->ticket_high)return FWR_STALE_GRANT;
    if(d->pending)return FWR_BUSY;
    d->busy=true;atlas_office_selection_plan p={0};
    uint16_t rc=atlas_office_dialog_choice_resolve(d->choice,serial,ticket,&p);
    if(rc!=FWR_INCOMPLETE){d->serial_high=serial;d->ticket_high=ticket;}
    if(rc==FWR_OK){
        if(!p.notice.boot||!p.notice.generation||!p.notice.owner||p.notice.serial!=serial||p.notice.profile<1||p.notice.profile>3||
          p.notice.mode!=2||p.notice.bank>1||p.notice.save||p.replace||!p.name[0]||p.name[16])rc=FWR_STALE_GRANT;
        else {d->plan=p;d->pending=true;}
    }
    OPENSSL_cleanse(&p,sizeof p);d->busy=false;return rc;
}
static uint16_t launch(atlas_office_open_dispatch *d,uint32_t serial,uint32_t ticket,uint64_t *job_id,
    atlas_office_open_dispatch_context *offer,bool export_offer)
{
    if(offer)memset(offer,0,sizeof *offer);
    if(!job_id)return FWR_INPUT;
    *job_id=0;
    if(export_offer&&(!offer||!d||d->fixture_pin!=atlas_aon1_fixture_pin))return FWR_INPUT;
    if(!d||d->dead||d->busy||!d->pending||serial!=d->serial_high||ticket!=d->ticket_high)return FWR_STALE_GRANT;
    d->busy=true;atlas_office_open_dispatch_context a={0},b={0};
    int rc=d->io.observe(d->io.context,d->fixture_pin,&a);
    if(rc==0){d->busy=false;return FWR_INCOMPLETE;}
    if(rc!=1||!matches(d,&a)||d->io.observe(d->io.context,d->fixture_pin,&b)!=1||!matches(d,&b)||!same(&a,&b)||
      !atlas_office_open_route_matches(d->route,d->plan.notice.profile,d->fixture_pin,&a.ingress,&a.receipt,a.epoch))return fence(d,FWR_STALE_GRANT);
    // AON1 native version, session and freeze are the same bounded
    // native generation. No other value can enter a selected offer.
    if(export_offer&&(a.version>32767||a.version!=a.session||a.version!=a.freeze))return fence(d,FWR_STALE_GRANT);
    uint64_t id=((uint64_t)serial<<32)|ticket;
    // Consume before the one job-selection call. If it fails, never
    // replay it, and revoke via the independent owner.
    char name[17];memcpy(name,d->plan.name,sizeof name);clear(d);
    uint16_t result=atlas_office_open_job_select(d->route,id,&a.ingress,&a.receipt,a.epoch,a.version,a.session,a.freeze,name);
    OPENSSL_cleanse(name,sizeof name);
    if(result!=FWR_OK)return fence(d,result);
    // Export only the exact twice-observed, successfully selected job
    // proof, in the same operation. No later caller can reassemble or
    // offer a different job identity through this interface.
    if(export_offer)*offer=a;
    *job_id=id;d->busy=false;return FWR_OK;
}
uint16_t atlas_office_open_dispatch_launch(atlas_office_open_dispatch *d,uint32_t serial,uint32_t ticket,uint64_t *job_id)
{return launch(d,serial,ticket,job_id,NULL,false);}
uint16_t atlas_office_open_dispatch_launch_offer_aon1_fixture(atlas_office_open_dispatch *d,uint32_t serial,uint32_t ticket,
    uint64_t *job_id,atlas_office_open_dispatch_context *offer)
{return launch(d,serial,ticket,job_id,offer,true);}
/* Explicit little-word bit packing; independent of host struct padding
 * or endian. Only fixed identity fields cross; no receipt bytes or names. */
static void pack_bits(uint32_t w[12],unsigned at,uint64_t value,unsigned n)
{
    for(unsigned i=0;i<n;i++)if((value>>i)&1u)w[(at+i)/32]|=UINT32_C(1)<<((at+i)%32);
}
static bool oread(const atlas_office_open_offer_io *io,unsigned reg,uint32_t *v)
{return io->read32(io->context,reg,v)==0;}
static bool owrite(const atlas_office_open_offer_io *io,unsigned reg,uint32_t v)
{return io->write32(io->context,reg,v)==0;}
uint16_t atlas_office_open_dispatch_launch_window_aon1_fixture(atlas_office_open_dispatch *d,uint32_t serial,uint32_t ticket,
    const atlas_office_open_offer_io *io,unsigned limit,uint64_t *job_id)
{
    if(!job_id)return FWR_INPUT;
    *job_id=0;
    if(!d||d->fixture_pin!=atlas_aon1_fixture_pin||!io||!io->read32||!io->write32||!limit||limit>1000000)return FWR_INPUT;
    if(d->dead||d->busy||!d->pending||serial!=d->serial_high||ticket!=d->ticket_high)return FWR_STALE_GRANT;
    uint32_t v=0;d->busy=true;
    if(!oread(io,0,&v)||v!=UINT32_C(0x31474f41)||!oread(io,1,&v)||v!=1)return fence(d,FWR_STALE_GRANT);
    d->busy=false;
    uint64_t id=0;atlas_office_open_dispatch_context a={0};
    uint16_t rc=launch(d,serial,ticket,&id,&a,true);
    if(rc!=FWR_OK)return rc;
    d->busy=true;uint32_t words[12]={0};const atlas_office_intent_notice *n=&a.notice;
    pack_bits(words,0,a.version,32);pack_bits(words,32,a.epoch,32);
    pack_bits(words,64,a.ingress.lease,64);pack_bits(words,128,a.ticket,32);
    pack_bits(words,160,n->serial,32);pack_bits(words,192,n->save,1);
    pack_bits(words,193,n->bank,1);pack_bits(words,194,n->mode,8);
    pack_bits(words,202,n->profile,8);pack_bits(words,210,n->owner,16);
    pack_bits(words,226,n->generation,64);pack_bits(words,290,n->boot,64);
    bool good=true;
    for(unsigned i=0;i<12&&good;i++)good=owrite(io,i+2,words[i]);
    OPENSSL_cleanse(words,sizeof words);OPENSSL_cleanse(&a,sizeof a);
    if(!good||!oread(io,1,&v)||v!=32||!owrite(io,14,ticket))return fence(d,FWR_STALE_GRANT);
    bool accepted=false;
    for(unsigned i=0;i<limit;i++){
        if(!oread(io,1,&v))return fence(d,FWR_STALE_GRANT);
        if(v==12){accepted=true;break;}
        if(v!=2)return fence(d,FWR_STALE_GRANT);
    }
    if(!accepted||!oread(io,14,&v)||v!=ticket||!oread(io,1,&v)||v!=12||
       !oread(io,14,&v)||v!=ticket||!owrite(io,15,ticket))return fence(d,FWR_STALE_GRANT);
    bool drained=false;
    for(unsigned i=0;i<limit;i++){
        if(!oread(io,1,&v))return fence(d,FWR_STALE_GRANT);
        if(v==1){drained=true;break;}if(v!=0)return fence(d,FWR_STALE_GRANT);
    }
    if(!drained)return fence(d,FWR_STALE_GRANT);
    *job_id=id;d->busy=false;return FWR_OK;
}
void atlas_office_open_dispatch_destroy(atlas_office_open_dispatch *d){if(d){clear(d);free(d);}}
