/* Portable x86/ARM AOW2 provider decoder test. Mock ordered bus and
 * independently supplied transport status only, never a board map. */
#include "atlas_native_office_witness_client.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
typedef struct { uint32_t data[12],nonce;unsigned profile,scope,ready,reads,writes;atlas_fwr_ingress g;atlas_fwr_receipt r; } fixture;
static int read32(void *x,unsigned a,uint32_t *v){
 fixture *f=x;f->reads++;
 if(a==0)*v=UINT32_C(0x32574f41);
 else if(a==1)*v=f->ready?33:44;
 else if(a==3)*v=f->nonce;
 else if(a>=4&&a<=15)*v=f->data[a-4];
 else return -1;
 return 0;
}
static int write32(void *x,unsigned a,uint32_t v){fixture *f=x;f->writes++;if(a==2&&f->ready&&v==f->nonce+1){f->nonce=v;f->ready=0;return 0;}if(a==16&&!f->ready&&v==f->nonce){f->ready=1;return 0;}return -1;}
static int code_live(void *x,const uint8_t rom[32],uint8_t p,uint32_t e){
 static const uint8_t pin[32]={0xab,0xb0,0xe8,0x64,0x76,0x1b,0x57,0xbd,0x3c,0x5a,0xb8,0x2f,0x65,0xb7,0x41,0x6a,0xda,0x54,0xa1,0x5f,0xe7,0xb7,0x84,0x61,0x53,0x81,0x0e,0x1a,0x31,0xf2,0x06,0xe3};
 fixture *f=x;return p==f->profile&&e==7&&!memcmp(rom,pin,32);
}
static int live(void *x,const atlas_fwr_ingress *g,const atlas_fwr_receipt *r){fixture *f=x;return g->boot==f->g.boot&&g->lease==f->g.lease&&g->owner==f->g.owner&&r->generation==f->r.generation&&r->sectors==f->r.sectors&&!memcmp(r->image_name,f->r.image_name,sizeof r->image_name)&&!memcmp(r->digest,f->r.digest,32);}
static int step(void *x,unsigned op,const atlas_fwr_ingress *g,uint32_t id,uint16_t word,atlas_sup_status *s){fixture *f=x;(void)g;(void)id;(void)word;if(op!=SUP_SNAPSHOT)return -1;
 memset(s,0,sizeof *s);s->tag=f->g;s->armed=1;s->id=103;s->phase=f->scope<=2?SUP_CLAIMED:SUP_IDLE;if(s->phase==SUP_CLAIMED)s->cpu_words=s->host_words=282;return 0;}
int main(void){
 uint8_t in[50];unsigned count=0;
 while(fread(in,1,sizeof in,stdin)==sizeof in){fixture f={0};f.ready=1;f.profile=in[0];f.scope=in[1];f.g=(atlas_fwr_ingress){1,2,8};f.r.generation=1;f.r.sectors=2;
  memcpy(f.r.image_name,"GEN-0000000000000001-0123456789abcdef0123456789abcdef.IMG",58);
  for(unsigned i=0;i<12;i++)for(unsigned j=0;j<4;j++)f.data[i]|=(uint32_t)in[2+4*i+j]<<(8*j);
  atlas_office_witness_io io={&f,read32,write32,code_live};atlas_sup_transport t={&f,step,live};
  atlas_office_witness_client *c=atlas_office_witness_client_create(&io,&t,&f.g,&f.r,7,(uint8_t)f.profile,16);assert(c);atlas_office_wire_provider p;assert(atlas_office_witness_client_provider(c,&p)==0);
  atlas_office_wire_observed x,before;memset(&x,0x5a,sizeof x);memcpy(&before,&x,sizeof x);
  if(!p.observe(p.context,&x))printf("OK %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u\n",x.scope,x.profile,x.mode,x.bank,x.version,x.offset,x.total,x.count,x.session,x.freeze_epoch,x.transport_epoch,x.marker,x.frozen,x.exclusive,x.scrubbed);
  else {assert(!memcmp(&x,&before,sizeof x));unsigned rd=f.reads,wr=f.writes;assert(p.observe(p.context,&x)!=0&&f.reads==rd&&f.writes==wr);puts("DENY");}
  atlas_office_witness_client_destroy(c);count++;
 }
 assert(feof(stdin)&&count);return 0;
}
