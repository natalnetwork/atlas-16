/* Portable ordered full-word register adapter for source-only AFSM.
 * Device mapping, bus ordering/barriers and physical ownership belong
 * to the trusted caller, not to this protocol implementation. */
#include "atlas_file_hps_link.h"
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
enum { CAP=0,STATUS=1,NEXT=2,MASK=3,STAGE=8,GO=16,ACK=17,STOP=18,CLR=19,REPLY=20 };
enum { ACCESS=1,READY=2,VISIBLE=4,ERROR=8,STOP_REQ=16,STOP_SEEN=32,DRAINED=64,PENDING=128,OUTSTANDING=256 };
#define AFSM UINT32_C(0x4146534d)
#define GO_KEY UINT32_C(0x474f2121)
#define CLR_KEY UINT32_C(0x434c5221)
struct atlas_file_hps_link { atlas_file_hps_io io;unsigned limit; };
static bool rd(atlas_file_hps_link *l,unsigned a,uint32_t *v){*v=0;return l->io.read32(l->io.context,a,v)==0;}
static bool wr(atlas_file_hps_link *l,unsigned a,uint32_t v){return l->io.write32(l->io.context,a,v)==0;}
static bool status(atlas_file_hps_link *l,uint32_t *v)
{
 if(!rd(l,STATUS,v)||(*v&~UINT32_C(0x1ff))||!(*v&ACCESS))return false;
 if((*v&VISIBLE)&&(!(*v&OUTSTANDING)||(*v&(PENDING|READY))))return false;
 if((*v&READY)&&(*v&(PENDING|OUTSTANDING|ERROR)))return false;
 if((*v&DRAINED)&&((*v&(STOP_REQ|STOP_SEEN))!=(STOP_REQ|STOP_SEEN)||(*v&(PENDING|OUTSTANDING|VISIBLE))))return false;
 return true;
}
static bool wait_status(atlas_file_hps_link *l,uint32_t mask,uint32_t want,uint32_t *z)
{
 for(unsigned i=0;i<l->limit;i++){
  if(!status(l,z)||(*z&ERROR))return false;
  if((*z&mask)==want)return true;
 }
 return false;
}
static bool capability(atlas_file_hps_link *l)
{
 uint32_t v;return rd(l,CAP,&v)&&v==AFSM;
}
static bool stop_and_drain(atlas_file_hps_link *l)
{
 /* This is not a storage retry. Stop is an independent level and must
  * be asserted even after an uncertain command. Drop/ACK any actual
  * outstanding *bridge status* only, never replay the file operation.
  * A fresh process can drain an old bridge without knowing its token. */
 if(!wr(l,STOP,1))return false;
 for(unsigned i=0;i<l->limit;i++){
  uint32_t z;
  if(!status(l,&z)||!(z&STOP_REQ))return false;
  if(z&VISIBLE){
   uint32_t a,b;
   if(!rd(l,REPLY,&a)||!rd(l,REPLY,&b)||a!=b||!a||!wr(l,ACK,a))return false;
  }else if(z&DRAINED){
   if(!wr(l,CLR,CLR_KEY))return false;
   uint32_t m=0;
   return status(l,&z)&&(z&(DRAINED|STOP_REQ|STOP_SEEN|ERROR))==(DRAINED|STOP_REQ|STOP_SEEN)&&rd(l,MASK,&m)&&!m;
  }
 }
 return false;
}
static bool transaction(atlas_file_hps_link *l,unsigned action,const atlas_fwr_ingress *g,
                        uint32_t id,uint16_t word,atlas_sup_status *r)
{
 uint32_t z,seq,n,mask;
 if(!wait_status(l,READY,READY,&z)||!rd(l,NEXT,&seq)||!seq)return false;
 /* Exact staging every time. SNAP has no identity parameters; returned
  * identity comes from the device, never from our staged input. */
 uint64_t boot=g?g->boot:0,lease=g?g->lease:0;
 uint32_t fields[]={action|((uint32_t)word<<16),(uint32_t)boot,(uint32_t)(boot>>32),
                   (uint32_t)lease,(uint32_t)(lease>>32),g?g->owner:0,id,seq};
 for(unsigned i=0;i<8;i++)if(!wr(l,STAGE+i,fields[i]))return false;
 if(!rd(l,MASK,&mask)||mask!=255||!wr(l,GO,GO_KEY))return false;
 if(!rd(l,NEXT,&n)||n!=seq+UINT32_C(1)||!wait_status(l,VISIBLE,VISIBLE,&z))return false;
 uint32_t a[8],b[8];
 for(unsigned i=0;i<8;i++)if(!rd(l,REPLY+i,&a[i]))return false;
 for(unsigned i=0;i<8;i++)if(!rd(l,REPLY+i,&b[i]))return false;
 if(memcmp(a,b,sizeof a)||a[0]!=seq||a[7]>>26||!status(l,&z)||!(z&VISIBLE)||(z&ERROR))return false;
 r->tag.boot=(uint64_t)a[1]|((uint64_t)a[2]<<32);r->tag.lease=(uint64_t)a[3]|((uint64_t)a[4]<<32);
 r->id=a[5];r->tag.owner=(uint16_t)a[6];r->word=(uint16_t)(a[6]>>16);
 r->phase=(uint8_t)(a[7]&7);r->armed=(uint8_t)((a[7]>>3)&1);r->request=(uint8_t)((a[7]>>4)&1);
 r->read_valid=(uint8_t)((a[7]>>5)&1);r->rejected=(uint8_t)((a[7]>>6)&1);
 r->quiescent=(uint8_t)((a[7]>>7)&1);r->cpu_words=(uint16_t)((a[7]>>8)&511);r->host_words=(uint16_t)((a[7]>>17)&511);
 if(!wr(l,ACK,seq)||!wait_status(l,READY,READY,&z))return false;
 /* CPU-side quiet sample is not enough on its own: both domains
  * must have completed this exact snapshot's transfer and ACK. */
 if(r->quiescent){
  if(!wait_status(l,DRAINED,DRAINED,&z))return false;
 }
 return true;
}
static int step(void *ctx,unsigned act,const atlas_fwr_ingress *g,uint32_t id,uint16_t word,atlas_sup_status *r)
{
 atlas_file_hps_link *l=ctx;if(!l||!r||act>SUP_REVOKE)return -1;
 memset(r,0,sizeof *r);
 if(!capability(l))return -1;
 uint32_t z;
 if(act==SUP_REVOKE){
  if(!stop_and_drain(l)||!transaction(l,SUP_SNAPSHOT,NULL,0,0,r)||!r->quiescent)return -1;
  return 0;
 }
 if(act==SUP_ARM){
  if(!g||id||word||!status(l,&z)||(z&(DRAINED|STOP_REQ|STOP_SEEN|ERROR))!=(DRAINED|STOP_REQ|STOP_SEEN)||
     !wr(l,STOP,0)||!wait_status(l,STOP_REQ|STOP_SEEN|READY,READY,&z))return -1;
 }
 if(act==SUP_SNAPSHOT)return transaction(l,act,NULL,0,0,r)?0:-1;
 if(!g)return -1;
 return transaction(l,act,g,id,word,r)?0:-1;
}
static int live(void *ctx,const atlas_fwr_ingress *g,const atlas_fwr_receipt *w)
{
 atlas_file_hps_link *l=ctx;return l&&g&&w?l->io.live(l->io.context,g,w):0;
}
atlas_file_hps_link *atlas_file_hps_link_create(const atlas_file_hps_io *io,unsigned limit)
{
 if(!io||!io->read32||!io->write32||!io->live||!limit||limit>1000000u)return NULL;
 atlas_file_hps_link *l=calloc(1,sizeof *l);if(!l)return NULL;
 l->io=*io;l->limit=limit;return l;
}
void atlas_file_hps_link_destroy(atlas_file_hps_link *l)
{
 if(l){memset(l,0,sizeof *l);free(l);}
}
int atlas_file_hps_link_transport(atlas_file_hps_link *l,atlas_sup_transport *t)
{
 if(!l||!t)return -1;
 *t=(atlas_sup_transport){.context=l,.step=step,.live=live};return 0;
}
