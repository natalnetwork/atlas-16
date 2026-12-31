#include "atlas_file_hps_grant.h"
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
enum { CAP=0,STATUS=1,NEXT=2,MASK=3,STAGE=8,GO=16,ACK=17,STOP=18,CLR=19,REPLY=20 };
enum { ACCESS=1,READY=2,VISIBLE=4,ERROR=8,STOP_REQ=16,STOP_SEEN=32,DRAINED=64,
       PENDING=128,OUTSTANDING=256,ACTIVE=512,INHIBIT=1024 };
#define AFGE UINT32_C(0x41464745)
#define GO_KEY UINT32_C(0x474f2121)
#define CLR_KEY UINT32_C(0x434c5221)
struct atlas_file_hps_grant {
 atlas_file_hps_io io;
 unsigned limit;
 bool active;
 atlas_sup *supervisor;
 atlas_fwr_ingress ingress;
 atlas_fwr_receipt witness;
};
static bool rd(atlas_file_hps_grant *l,unsigned a,uint32_t *v){*v=0;return l->io.read32(l->io.context,a,v)==0;}
static bool wr(atlas_file_hps_grant *l,unsigned a,uint32_t v){return l->io.write32(l->io.context,a,v)==0;}
static bool capability(atlas_file_hps_grant *l){uint32_t v;return rd(l,CAP,&v)&&v==AFGE;}
static bool status(atlas_file_hps_grant *l,uint32_t *v)
{
 if(!rd(l,STATUS,v)||(*v&~UINT32_C(0x7ff))||!(*v&ACCESS))return false;
 if((*v&VISIBLE)&&(!(*v&OUTSTANDING)||(*v&(PENDING|READY|STOP_REQ|ERROR))))return false;
 if((*v&READY)&&(*v&(PENDING|OUTSTANDING|ERROR|STOP_REQ|STOP_SEEN|INHIBIT)))return false;
 if((*v&DRAINED)&&((*v&(STOP_REQ|STOP_SEEN))!=(STOP_REQ|STOP_SEEN)||(*v&(PENDING|OUTSTANDING|VISIBLE|ACTIVE|INHIBIT))))return false;
 return true;
}
static bool wait_status(atlas_file_hps_grant *l,uint32_t mask,uint32_t want,uint32_t *z)
{
 for(unsigned i=0;i<l->limit;i++){
  if(!status(l,z)||(*z&ERROR))return false;
  if((*z&mask)==want)return true;
 }
 return false;
}
static bool stop_and_drain(atlas_file_hps_grant *l)
{
 /* Stop is separate from the file transaction. A lost bus response
  * does not authorize replaying an offer. The device discards a late
  * mailbox reply itself, returning quiet only after the actual drain. */
 if(!capability(l)||!wr(l,STOP,1))return false;
 for(unsigned i=0;i<l->limit;i++){
  uint32_t z,m;
  if(!status(l,&z)||!(z&STOP_REQ)||z&VISIBLE)return false;
  if(z&DRAINED){
   if(!wr(l,CLR,CLR_KEY))return false;
   return status(l,&z)&&(z&(DRAINED|STOP_REQ|STOP_SEEN|ERROR|ACTIVE|INHIBIT))==(DRAINED|STOP_REQ|STOP_SEEN)&&rd(l,MASK,&m)&&!m;
  }
 }
 return false;
}
static bool live(const atlas_file_hps_grant *l)
{return l->io.live(l->io.context,&l->ingress,&l->witness)==1;}
static void forget(atlas_file_hps_grant *l)
{
 l->active=false;l->supervisor=NULL;memset(&l->ingress,0,sizeof l->ingress);memset(&l->witness,0,sizeof l->witness);
}
static int fence(atlas_file_hps_grant *l,atlas_sup *s)
{
 /* Fail closed: independently revoke the transport even if AFGE access
  * is lost. No backend retry. A retained journal may require recovery. */
 bool quiet=stop_and_drain(l);
 int r=atlas_sup_finish(s);forget(l);
 return quiet&&(r==SUP_NEEDS_RECOVERY||r==SUP_RESTART)?r:SUP_FAULT;
}
static bool install(atlas_file_hps_grant *l,uint32_t epoch)
{
 uint32_t z,seq,n,mask,a[8],b[8];
 if(!epoch||!live(l)||!wr(l,STOP,0)||!wait_status(l,READY|STOP_REQ|STOP_SEEN|INHIBIT|ACTIVE,READY,&z)||
    !rd(l,NEXT,&seq)||!seq)return false;
 uint64_t boot=l->ingress.boot,lease=l->ingress.lease;
 uint32_t fields[]={seq,(uint32_t)boot,(uint32_t)(boot>>32),(uint32_t)lease,(uint32_t)(lease>>32),l->ingress.owner,epoch};
 for(unsigned i=0;i<sizeof fields/sizeof fields[0];i++)if(!wr(l,STAGE+i,fields[i]))return false;
 if(!rd(l,MASK,&mask)||mask!=127||!live(l)||!wr(l,GO,GO_KEY))return false;
 if(!rd(l,NEXT,&n)||n!=seq+UINT32_C(1)||!wait_status(l,VISIBLE,VISIBLE,&z))return false;
 for(unsigned i=0;i<8;i++)if(!rd(l,REPLY+i,&a[i]))return false;
 for(unsigned i=0;i<8;i++)if(!rd(l,REPLY+i,&b[i]))return false;
 const uint32_t expected[]={seq,1,(uint32_t)boot,(uint32_t)(boot>>32),
   (uint32_t)lease,(uint32_t)(lease>>32),l->ingress.owner,epoch};
 if(memcmp(a,b,sizeof a)||memcmp(a,expected,sizeof a)||!status(l,&z)||!(z&VISIBLE)||(z&ERROR)||!live(l))return false;
 if(!wr(l,ACK,seq)||!wait_status(l,READY|ACTIVE|PENDING|OUTSTANDING|VISIBLE,READY|ACTIVE,&z))return false;
 return live(l);
}
atlas_file_hps_grant *atlas_file_hps_grant_create(const atlas_file_hps_io *io,unsigned limit)
{
 if(!io||!io->read32||!io->write32||!io->live||!limit||limit>1000000u)return NULL;
 atlas_file_hps_grant *l=calloc(1,sizeof *l);if(!l)return NULL;l->io=*io;l->limit=limit;return l;
}
void atlas_file_hps_grant_destroy(atlas_file_hps_grant *l)
{
 if(!l)return;
 /* Caller owns supervisor lifetime and must finish explicitly. Best
  * effort local withdrawal is not durable drain proof. */
 if(l->active)(void)stop_and_drain(l);
 memset(l,0,sizeof *l);free(l);
}
int atlas_file_hps_grant_bind(atlas_file_hps_grant *l,atlas_sup *s,
 const atlas_fwr_ingress *g,const atlas_fwr_receipt *w,uint64_t now,uint32_t *epoch,uint16_t *why)
{
 if(epoch)*epoch=0;
 if(why)*why=FWR_BAD_OWNER;
 if(!l||!s||!g||!w||!epoch||!why)return SUP_INVALID;
 if(l->active){*why=FWR_BUSY;return SUP_DENIED;}
 if(l->io.live(l->io.context,g,w)!=1)return SUP_DENIED;
 if(!stop_and_drain(l)){*why=FWR_UNCERTAIN;return fence(l,s);}
 uint32_t granted=0;
 int r=atlas_sup_bind(s,g,w,now,&granted,why);
 if(r!=SUP_OK)return r;
 l->ingress=*g;l->witness=*w;l->supervisor=s;
 if(!install(l,granted)){*why=FWR_UNCERTAIN;return fence(l,s);}
 l->active=true;*epoch=granted;return SUP_OK;
}
int atlas_file_hps_grant_pump(atlas_file_hps_grant *l,atlas_sup *s,uint64_t now)
{
 if(!l||!s)return SUP_INVALID;
 if(!l->active||l->supervisor!=s)return SUP_DENIED;
 uint32_t z;
 if(!live(l)||!status(l,&z)||(z&(ERROR|STOP_REQ|STOP_SEEN|ACTIVE|INHIBIT))!=ACTIVE)return fence(l,s);
 int r=atlas_sup_pump(s,now);
 if(r==SUP_OK||r==SUP_WAIT){
  if(!live(l)||!status(l,&z)||(z&(ERROR|STOP_REQ|STOP_SEEN|ACTIVE|INHIBIT))!=ACTIVE)return fence(l,s);
  return r;
 }
 (void)stop_and_drain(l);forget(l);return r;
}
int atlas_file_hps_grant_active(atlas_file_hps_grant *l)
{
 uint32_t z;
 return l&&l->active&&status(l,&z)&&z==(ACCESS|READY|ACTIVE);
}
int atlas_file_hps_grant_finish(atlas_file_hps_grant *l,atlas_sup *s)
{
 if(!l||!s)return SUP_INVALID;
 if(l->active&&l->supervisor!=s)return SUP_DENIED;
 /* Normal finish first independently verifies the transport has
  * consumed its last response, then revokes. This also hides the
  * echo through transport_live; explicitly stop/drain AFGE as well. */
 int r=atlas_sup_finish(s);
 bool quiet=stop_and_drain(l);forget(l);
 if(!quiet)return SUP_FAULT;
 return r;
}

int atlas_file_hps_grant_finish_job(atlas_file_hps_grant *l,atlas_sup *s)
{
 if(!l||!s)return SUP_INVALID;
 if(l->active&&l->supervisor!=s)return SUP_DENIED;
 /* The job owns the terminal outcome. Unlike generic file shutdown,
  * do not release its durable evidence before this separate gate. */
 bool quiet=stop_and_drain(l);forget(l);
 if(!quiet){(void)atlas_sup_withdraw(s);return SUP_FAULT;}
 return atlas_sup_finish(s);
}
