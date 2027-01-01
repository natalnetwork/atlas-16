#define _POSIX_C_SOURCE 200809L
#include "atlas_atb2_loader.h"
#include <openssl/evp.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
enum {HALT=1,BEGIN=2,WRITE_WORD=3,CHECK_WORD=4,COMMIT=5,RUN=6};
enum {EMPTY,WRITING,VERIFYING,HASHED,COMMITTED,RUNNING,FAILED};
enum {LEASE=1,OPEN=2,VISIBLE=4,BUS_ERROR=8,HOLD=16,BLOCKED=32,READY=64,LOAD=128,PENDING_SHA=256,STORE_FAULT=1<<17,PENDING=1<<18};
typedef struct {uint32_t flags,epoch,seq,stage;} identity;
typedef struct {identity id;uint32_t written,verified,digest[8];} snapshot;
typedef struct {const atlas_atb2_io *io;uint32_t epoch,seq;uint64_t last_pulse;unsigned since_pulse;} client;
static int monotonic_ms(uint64_t *ms)
{
 struct timespec t;
 if(clock_gettime(CLOCK_MONOTONIC,&t))return -1;
 *ms=(uint64_t)t.tv_sec*1000u+(uint64_t)t.tv_nsec/1000000u;return 0;
}
static int pulse(client *c)
{
 uint64_t now;if(monotonic_ms(&now))return -1;
 if(!c->since_pulse||c->since_pulse>=128||now-c->last_pulse>=200){
  if(c->io->heartbeat(c->io->context))return -1;
  c->last_pulse=now;c->since_pulse=1;
 }else c->since_pulse++;
 return 0;
}
static int rd(client *c,unsigned w,uint32_t *v){return c->io->read32(c->io->context,w,v);}
static int wr(client *c,unsigned w,uint32_t v){return c->io->write32(c->io->context,w,v);}
static bool coherent(uint32_t f)
{
 return !(f>>19)&&((f>>9)&15)<=FAILED&&((f>>13)&15)<=8&&
 !(f&VISIBLE&&(!(f&OPEN)||(f&PENDING)))&&!(f&PENDING&&!(f&OPEN))&&
 !(!(f&LEASE)&&(f&(OPEN|VISIBLE|PENDING)));
}
static bool idle(uint32_t f){return (f&LEASE)&&!(f&(OPEN|VISIBLE|PENDING|BUS_ERROR|STORE_FAULT|PENDING_SHA));}
static int ident(client *c,identity *s)
{
 uint32_t cap,proto;
 if(rd(c,0,&cap)||rd(c,2,&proto)||rd(c,1,&s->flags)||rd(c,3,&s->epoch)||rd(c,4,&s->seq)||rd(c,14,&s->stage))return -1;
 return cap==0x41544232u&&proto==0x41544f32u&&coherent(s->flags)?0:-1;
}
static bool eqid(const identity *a,const identity *b)
{return a->flags==b->flags&&a->epoch==b->epoch&&a->seq==b->seq&&a->stage==b->stage;}
static uint32_t beword(const uint8_t *p){return (uint32_t)p[0]<<24|(uint32_t)p[1]<<16|(uint32_t)p[2]<<8|p[3];}
static int counts(client *c,snapshot *s)
{
 if(rd(c,5,&s->written)||rd(c,15,&s->verified))return -1;
 for(unsigned i=0;i<8;i++)if(rd(c,6+i,&s->digest[i]))return -1;
 return s->written<=ATLAS_ATB2_WORDS&&s->verified<=s->written?0:-1;
}
static int observe(client *c,snapshot *s)
{
 for(unsigned i=0;i<3;i++){
  identity mid,after;snapshot other;
  if(ident(c,&s->id)||!idle(s->id.flags)||s->id.stage||counts(c,s)||
   ident(c,&mid)||counts(c,&other)||ident(c,&after))return -1;
  if(eqid(&s->id,&mid)&&eqid(&mid,&after)&&s->written==other.written&&
   s->verified==other.verified&&!memcmp(s->digest,other.digest,sizeof s->digest))return 0;
 }
 return -1;
}
static int expect(client *c,unsigned phase,unsigned pages,unsigned written,unsigned verified,const uint8_t *digest,bool ready,bool held)
{
 snapshot s;if(pulse(c)||observe(c,&s))return -1;
 uint32_t f=s.id.flags;
 bool loading=(phase==WRITING||phase==VERIFYING||phase==HASHED);
 if(s.id.epoch!=c->epoch||s.id.seq!=c->seq||((f>>9)&15)!=phase||((f>>13)&15)!=pages||
  !!(f&HOLD)!=held||!!(f&BLOCKED)!=held||!!(f&READY)!=ready||!!(f&LOAD)!=loading||
  s.written!=written||s.verified!=verified)return -1;
 for(unsigned i=0;i<8;i++)if(s.digest[i]!=(digest?beword(digest+i*4):0))return -1;
 return 0;
}
static int reply(client *c,uint32_t *r)
{return rd(c,30,&r[0])||rd(c,31,&r[1])||rd(c,32,&r[2])?-1:0;}
static int command(client *c,unsigned op,unsigned pages,unsigned addr,uint16_t word,const uint8_t *digest,uint16_t *observed)
{
 identity first,staged,before,after,acked;uint32_t f,r[3],again[3];
 if(pulse(c)||ident(c,&first)||!idle(first.flags)||first.stage||first.epoch!=c->epoch||first.seq!=c->seq||
  (op==HALT?c->epoch==UINT32_MAX:c->seq==UINT32_MAX))return -1;
 if(wr(c,16,op|(pages<<4))||wr(c,17,c->epoch)||wr(c,18,c->seq)||wr(c,19,addr))return -1;
 for(unsigned i=0;i<8;i++)if(wr(c,20+i,digest?beword(digest+4*i):0))return -1;
 if(wr(c,36,word)||ident(c,&staged)||staged.stage!=0x1fff)return -1;
 staged.stage=0;if(!eqid(&first,&staged)||wr(c,28,0x474f2121u))return -1;
 unsigned attempt;
 for(attempt=0;attempt<256;attempt++){
  if(rd(c,1,&f)||!coherent(f)||!(f&LEASE)||!(f&OPEN)||(f&(BUS_ERROR|STORE_FAULT)))return -1;
  if(f&VISIBLE){if(f&PENDING_SHA)return -1;break;}
  if(pulse(c))return -1;
 }
 if(attempt==256)return -1;
 uint32_t ep=c->epoch+(op==HALT),next=op==HALT?0:c->seq+1;
 if(ident(c,&before)||before.flags!=f||before.epoch!=ep||before.seq!=next||
  reply(c,r)||reply(c,again)||memcmp(r,again,sizeof r)||ident(c,&after)||!eqid(&before,&after))return -1;
 if(r[0]!=ep||r[1]!=c->seq||(r[2]&0xffffu)||(r[2]>>16)!=(op==CHECK_WORD?word:0))return -1;
 if(wr(c,33,ep)||wr(c,34,c->seq)||wr(c,35,0x41434b21u)||ident(c,&acked)||!idle(acked.flags)||
  acked.epoch!=ep||acked.seq!=next||acked.stage)return -1;
 if(op==RUN&&(((acked.flags>>9)&15)!=RUNNING||!(acked.flags&READY)||(acked.flags&(HOLD|BLOCKED))))return -1;
 c->epoch=ep;c->seq=next;if(observed)*observed=(uint16_t)(r[2]>>16);
 return 0;
}
enum atlas_atb2_result atlas_atb2_load(const atlas_atb2_io *io,const uint8_t *image,size_t size,
 const uint8_t expected[32],bool run,atlas_atb2_receipt *out)
{
 if(!out)return ATB2_BAD_INPUT;
 memset(out,0,sizeof *out);
 if(!io||!io->read32||!io->write32||!io->heartbeat||!io->revoke||!image||!expected||
   size!=2u*ATLAS_ATB2_WORDS)return ATB2_BAD_INPUT;
 uint8_t pin[32],hash[32];unsigned len=0;memcpy(pin,expected,32);
 uint8_t *copy=malloc(size);EVP_MD_CTX *ctx=EVP_MD_CTX_new();
 if(!copy||!ctx){free(copy);EVP_MD_CTX_free(ctx);return ATB2_BAD_INPUT;}
 memcpy(copy,image,size);
 if(EVP_Digest(copy,size,hash,&len,EVP_sha256(),NULL)!=1||len!=32||memcmp(hash,pin,32)||
   EVP_DigestInit_ex(ctx,EVP_sha256(),NULL)!=1){free(copy);EVP_MD_CTX_free(ctx);return ATB2_BAD_INPUT;}
 client c={.io=io};snapshot s;enum atlas_atb2_result result=ATB2_REVOKE_REQUESTED;
 if(pulse(&c)||observe(&c,&s))goto lost;
 c.epoch=s.id.epoch;c.seq=s.id.seq;
 if(command(&c,HALT,0,0,0,NULL,NULL)||expect(&c,EMPTY,0,0,0,NULL,false,true)||
  command(&c,BEGIN,8,0,0,pin,NULL)||expect(&c,WRITING,0,0,0,NULL,false,true))goto lost;
 for(unsigned i=0;i<ATLAS_ATB2_WORDS;i++){
  uint16_t w=(uint16_t)(copy[i*2]|(uint16_t)copy[i*2+1]<<8);
  if(command(&c,WRITE_WORD,0,i,w,NULL,NULL))goto lost;
 }
 if(expect(&c,VERIFYING,0,ATLAS_ATB2_WORDS,0,NULL,false,true))goto lost;
 for(unsigned i=0;i<ATLAS_ATB2_WORDS;i++){
  uint16_t w=(uint16_t)(copy[i*2]|(uint16_t)copy[i*2+1]<<8),o=0;
  if(command(&c,CHECK_WORD,0,i,w,NULL,&o))goto lost;
  uint8_t bytes[2]={(uint8_t)o,(uint8_t)(o>>8)};
  if(EVP_DigestUpdate(ctx,bytes,2)!=1)goto lost;
 }
 if(EVP_DigestFinal_ex(ctx,hash,&len)!=1||len!=32||memcmp(hash,pin,32)||
   expect(&c,HASHED,0,ATLAS_ATB2_WORDS,ATLAS_ATB2_WORDS,pin,false,true)||
   command(&c,COMMIT,0,0,0,NULL,NULL)||expect(&c,COMMITTED,8,ATLAS_ATB2_WORDS,ATLAS_ATB2_WORDS,pin,true,true))goto lost;
 if(run&&(command(&c,RUN,0,0,0,NULL,NULL)||
  expect(&c,RUNNING,8,ATLAS_ATB2_WORDS,ATLAS_ATB2_WORDS,pin,true,false)))goto lost;
 out->epoch=c.epoch;out->next_sequence=c.seq;out->words=ATLAS_ATB2_WORDS;
 memcpy(out->digest,pin,32);out->running=run;result=ATB2_OK;goto done;
 lost:io->revoke(io->context);
 done:EVP_MD_CTX_free(ctx);free(copy);return result;
}
