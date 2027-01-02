#define _POSIX_C_SOURCE 200809L
#include "atlas_atc1_loader.h"
#include <openssl/evp.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
typedef struct {uint32_t phase,pages,written,verified;} state;
typedef struct {
 const atlas_atc1_io *io;uint64_t lease_id,last_pulse;unsigned since_pulse;
 uint32_t epoch,sequence;uint8_t pin[32];state current;
} client;
static bool equal_snapshot(const atlas_atc1_snapshot *a,const atlas_atc1_snapshot *b)
{
 return a->capability==b->capability&&a->epoch==b->epoch&&a->sequence==b->sequence&&
 a->phase==b->phase&&a->pages==b->pages&&a->written==b->written&&a->verified==b->verified&&
 a->flags==b->flags&&a->lease_id==b->lease_id&&!memcmp(a->trusted_digest,b->trusted_digest,32)&&
 !memcmp(a->verified_digest,b->verified_digest,32);
}
static bool equal_reply(const atlas_atc1_response *a,const atlas_atc1_response *b)
{return a->epoch==b->epoch&&a->sequence==b->sequence&&a->code==b->code&&a->word==b->word;}
static int pulse(client *c)
{
 struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))return -1;
 uint64_t ms=(uint64_t)t.tv_sec*1000u+(uint64_t)t.tv_nsec/1000000u;
 if(!c->since_pulse||c->since_pulse>=128||ms-c->last_pulse>=200){
  if(c->io->heartbeat(c->io->context))return -1;
  c->last_pulse=ms;c->since_pulse=1;
 }else c->since_pulse++;
 return 0;
}
static int observe(client *c,atlas_atc1_snapshot *s)
{
 atlas_atc1_snapshot again={0};memset(s,0,sizeof *s);
 if(c->io->observe(c->io->context,s)||c->io->observe(c->io->context,&again)||!equal_snapshot(s,&again)||
    s->capability!=ATLAS_ATC1_CAPABILITY||s->lease_id!=c->lease_id||
    memcmp(s->trusted_digest,c->pin,32)||s->written>ATLAS_ATC1_WORDS||s->verified>s->written)return -1;
 return 0;
}
static uint32_t flags_for(state s,bool pending)
{
 uint32_t f=ATC1_LEASE|ATC1_CLASSIC|(pending?ATC1_RSP_VALID:ATC1_REQ_READY);
 if(s.phase!=ATC1_RUNNING)f|=ATC1_HOLD|ATC1_BLOCKED;
 if(s.phase>=ATC1_WRITING&&s.phase<=ATC1_HASHED)f|=ATC1_LOAD_ACTIVE;
 if(s.phase==ATC1_COMMITTED||s.phase==ATC1_RUNNING)f|=ATC1_IMAGE_READY;
 if(s.phase>=ATC1_HASHED&&s.phase<=ATC1_RUNNING)f|=ATC1_VERIFIED_PIN;
 return f;
}
static int match(client *c,const atlas_atc1_snapshot *s,state wanted,uint32_t epoch,uint32_t seq,bool pending)
{
 uint8_t zero[32]={0};const uint8_t *digest=(wanted.phase>=ATC1_HASHED&&wanted.phase<=ATC1_RUNNING)?c->pin:zero;
 return s->epoch==epoch&&s->sequence==seq&&s->phase==wanted.phase&&s->pages==wanted.pages&&
  s->written==wanted.written&&s->verified==wanted.verified&&s->flags==flags_for(wanted,pending)&&
  !memcmp(s->verified_digest,digest,32)?0:-1;
}
static int expect(client *c,state wanted,uint32_t epoch,uint32_t seq,bool pending)
{
 atlas_atc1_snapshot s;return pulse(c)||observe(c,&s)||match(c,&s,wanted,epoch,seq,pending)?-1:0;
}
static int command(client *c,uint32_t op,uint32_t address,uint16_t word,state pending,state after,uint16_t *observed)
{
 if((op==ATC1_HALT?c->epoch==UINT32_MAX:c->sequence==UINT32_MAX)||
    expect(c,c->current,c->epoch,c->sequence,false))return -1;
 atlas_atc1_request r={.opcode=op,.epoch=c->epoch,.sequence=c->sequence,.address=address,.word=word};
 if(op==ATC1_BEGIN){r.pages=1;memcpy(r.digest,c->pin,32);}
 uint32_t ep=c->epoch+(op==ATC1_HALT),next=op==ATC1_HALT?0:c->sequence+1;
 atlas_atc1_response out={0},again={0};
 if(c->io->submit(c->io->context,&r,&out)||
    out.epoch!=ep||out.sequence!=c->sequence||out.code!=0||out.word!=(op==ATC1_CHECK_WORD?word:0)||
    expect(c,pending,ep,next,true)||
    c->io->read_reply(c->io->context,&again)||!equal_reply(&out,&again)||
    expect(c,pending,ep,next,true)||
    c->io->acknowledge(c->io->context,&out)||
    expect(c,after,ep,next,false))return -1;
 c->epoch=ep;c->sequence=next;c->current=after;
 if(observed)*observed=out.word;
 return 0;
}
static uint16_t word_at(const uint8_t *copy,unsigned i){return (uint16_t)(copy[2*i]|(uint16_t)copy[2*i+1]<<8);}
enum atlas_atc1_result atlas_atc1_load(const atlas_atc1_io *io,uint64_t lease_id,
 const uint8_t *image,size_t size,const uint8_t expected[32],bool run,atlas_atc1_receipt *out)
{
 if(!out)return ATC1_BAD_INPUT;
 memset(out,0,sizeof *out);
 if(!io||!io->context||!io->observe||!io->submit||!io->read_reply||!io->acknowledge||
    !io->heartbeat||!io->revoke||!lease_id||!image||!expected||size!=2u*ATLAS_ATC1_WORDS)return ATC1_BAD_INPUT;
 client c={.io=io,.lease_id=lease_id};
 uint8_t zero[32]={0},hash[32];unsigned len=0;
 memcpy(c.pin,expected,32);if(!memcmp(c.pin,zero,32))return ATC1_BAD_INPUT;
 uint8_t *copy=malloc(size);EVP_MD_CTX *ctx=EVP_MD_CTX_new();
 if(!copy||!ctx){free(copy);EVP_MD_CTX_free(ctx);return ATC1_BAD_INPUT;}
 memcpy(copy,image,size);
 for(unsigned i=0;i<ATLAS_ATC1_WORDS;i++){
  uint16_t w=word_at(copy,i);if(w>=0x8000&&w<0xe000){free(copy);EVP_MD_CTX_free(ctx);return ATC1_BAD_INPUT;}
 }
 if(EVP_Digest(copy,size,hash,&len,EVP_sha256(),NULL)!=1||len!=32||memcmp(hash,c.pin,32)||
    EVP_DigestInit_ex(ctx,EVP_sha256(),NULL)!=1){free(copy);EVP_MD_CTX_free(ctx);return ATC1_BAD_INPUT;}
 atlas_atc1_snapshot s;enum atlas_atc1_result result=ATC1_REVOKE_REQUESTED;
 if(pulse(&c)||observe(&c,&s)||(s.phase!=ATC1_EMPTY&&s.phase!=ATC1_FAILED)||s.pages)goto lost;
 c.epoch=s.epoch;c.sequence=s.sequence;c.current=(state){s.phase,0,s.written,s.verified};
 if(match(&c,&s,c.current,c.epoch,c.sequence,false))goto lost;
 /* HALT/ABORT invalidates publication, not the old counters. The
  * subsequent BEGIN explicitly clears counts before any memory write. */
 state halted={ATC1_EMPTY,0,s.written,s.verified},loading={ATC1_WRITING,0,0,0};
 if(command(&c,ATC1_HALT,0,0,halted,halted,NULL)||
    command(&c,ATC1_BEGIN,0,0,loading,loading,NULL))goto lost;
 for(unsigned i=0;i<ATLAS_ATC1_WORDS;i++){
  state written={i+1==ATLAS_ATC1_WORDS?ATC1_VERIFYING:ATC1_WRITING,0,i+1,0};
  if(command(&c,ATC1_WRITE_WORD,i,word_at(copy,i),written,written,NULL))goto lost;
 }
 for(unsigned i=0;i<ATLAS_ATC1_WORDS;i++){
  state checked={i+1==ATLAS_ATC1_WORDS?ATC1_HASHED:ATC1_VERIFYING,0,ATLAS_ATC1_WORDS,i+1};
  uint16_t w=0;
  if(command(&c,ATC1_CHECK_WORD,i,word_at(copy,i),checked,checked,&w))goto lost;
  uint8_t bytes[2]={(uint8_t)w,(uint8_t)(w>>8)};
  if(EVP_DigestUpdate(ctx,bytes,2)!=1)goto lost;
 }
 state committed={ATC1_COMMITTED,1,ATLAS_ATC1_WORDS,ATLAS_ATC1_WORDS},
       running={ATC1_RUNNING,1,ATLAS_ATC1_WORDS,ATLAS_ATC1_WORDS};
 if(EVP_DigestFinal_ex(ctx,hash,&len)!=1||len!=32||memcmp(hash,c.pin,32)||
    command(&c,ATC1_COMMIT,0,0,committed,committed,NULL))goto lost;
 if(run&&command(&c,ATC1_RUN,0,0,committed,running,NULL))goto lost;
 out->lease_id=lease_id;out->epoch=c.epoch;out->sequence=c.sequence;out->words=ATLAS_ATC1_WORDS;
 memcpy(out->digest,c.pin,32);out->running=run;result=ATC1_OK;goto done;
 lost:io->revoke(io->context);
 done:EVP_MD_CTX_free(ctx);free(copy);return result;
}
