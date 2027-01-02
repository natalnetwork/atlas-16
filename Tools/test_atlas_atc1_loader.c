/* Independent in-process typed Classic transport fixture; no physical IO. */
#include "../Software/tools/atlas_atc1_loader.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <openssl/evp.h>
enum fault {GOOD,BAD_CAP,BAD_MODE,BAD_LEASE,BAD_PIN,UNSTABLE,
 LOST_SUBMIT,BAD_REPLY,UNSTABLE_REPLY,LOST_ACK,BAD_READBACK,BAD_HASH,EARLY_RUN,LOST_RUN,STUCK_ACK,HEARTBEAT_FAIL,LOSS_MID,UNKNOWN_FLAGS};
struct bus {
 atlas_atc1_snapshot s;
 atlas_atc1_response response;
 uint16_t store[ATLAS_ATC1_WORDS];
 unsigned submits,acks,observes,pulses,revokes,last_op;
 bool pending,running;
 enum fault fault;
};
static uint32_t base_flags(void){return ATC1_LEASE|ATC1_CLASSIC;}
static void refresh(struct bus *b)
{
 uint32_t f=base_flags()|(b->pending?ATC1_RSP_VALID:ATC1_REQ_READY);
 if(!b->running)f|=ATC1_HOLD|ATC1_BLOCKED;
 if(b->s.phase>=ATC1_WRITING&&b->s.phase<=ATC1_HASHED)f|=ATC1_LOAD_ACTIVE;
 if(b->s.phase==ATC1_COMMITTED||b->s.phase==ATC1_RUNNING)f|=ATC1_IMAGE_READY;
 if(b->s.phase>=ATC1_HASHED&&b->s.phase<=ATC1_RUNNING)f|=ATC1_VERIFIED_PIN;
 b->s.flags=f;
}
static int observe(void *ctx,atlas_atc1_snapshot *s)
{
 struct bus *b=ctx;b->observes++;refresh(b);*s=b->s;
 if(b->fault==BAD_CAP)s->capability=0x41544f32;
 if(b->fault==BAD_MODE)s->flags&=~ATC1_CLASSIC;
 if(b->fault==BAD_LEASE)s->lease_id++;
 if(b->fault==BAD_PIN)s->trusted_digest[31]^=1;
 if(b->fault==UNSTABLE&&(b->observes&1))s->sequence++;
 if(b->fault==BAD_HASH&&s->phase==ATC1_HASHED)s->verified_digest[0]^=1;
 if(b->fault==EARLY_RUN&&b->last_op==ATC1_RUN&&b->pending)s->flags&=~(ATC1_HOLD|ATC1_BLOCKED);
 if(b->fault==LOSS_MID&&b->submits>15)s->lease_id++;
 if(b->fault==UNKNOWN_FLAGS)s->flags|=1u<<31;
 return 0;
}
static int heartbeat(void *ctx){struct bus *b=ctx;b->pulses++;return b->fault==HEARTBEAT_FAIL?-1:0;}
static void revoke(void *ctx){struct bus *b=ctx;b->revokes++;b->pending=false;b->running=false;}
static int submit(void *ctx,const atlas_atc1_request *r,atlas_atc1_response *out)
{
 struct bus *b=ctx;assert(!b->pending&&r->epoch==b->s.epoch&&r->sequence==b->s.sequence&&!b->running);
 b->submits++;b->last_op=r->opcode;b->pending=true;
 uint8_t zero[32]={0};
 if(r->opcode!=ATC1_BEGIN)assert(!r->pages&&!memcmp(r->digest,zero,32));
 if(r->opcode==ATC1_HALT){
  assert(!r->word&&!r->address);b->s.epoch++;b->s.sequence=0;b->s.phase=ATC1_EMPTY;b->s.pages=0;
  memset(b->s.verified_digest,0,32);
 }else{
  b->s.sequence++;
  switch(r->opcode){
   case ATC1_BEGIN: assert(r->pages==1&&!r->word&&!r->address&&b->s.phase==ATC1_EMPTY&&!memcmp(r->digest,b->s.trusted_digest,32));
    b->s.written=b->s.verified=0;b->s.phase=ATC1_WRITING;break;
   case ATC1_WRITE_WORD: assert(b->s.phase==ATC1_WRITING&&r->address==b->s.written);
    assert(r->word<0x8000||r->word>=0xe000);b->store[b->s.written++]=r->word;
    if(b->s.written==ATLAS_ATC1_WORDS)b->s.phase=ATC1_VERIFYING;
    break;
   case ATC1_CHECK_WORD:assert(b->s.phase==ATC1_VERIFYING&&r->address==b->s.verified);
    assert(r->word==b->store[b->s.verified]);b->s.verified++;
    if(b->s.verified==ATLAS_ATC1_WORDS){
      uint8_t raw[2*ATLAS_ATC1_WORDS];for(unsigned i=0;i<ATLAS_ATC1_WORDS;i++){
       raw[2*i]=b->store[i]&255;raw[2*i+1]=b->store[i]>>8;}
      unsigned len=0;assert(EVP_Digest(raw,sizeof raw,b->s.verified_digest,&len,EVP_sha256(),NULL)==1&&len==32);
      b->s.phase=ATC1_HASHED;
    }
    break;
   case ATC1_COMMIT:assert(b->s.phase==ATC1_HASHED&&!r->word&&!r->address);b->s.phase=ATC1_COMMITTED;b->s.pages=1;break;
   case ATC1_RUN:assert(b->s.phase==ATC1_COMMITTED&&!r->word&&!r->address);break;
   default:assert(0);
  }
 }
 b->response=(atlas_atc1_response){b->s.epoch,r->sequence,0,
   r->opcode==ATC1_CHECK_WORD?b->store[r->address]:0};
 if(b->fault==BAD_REPLY)b->response.epoch++;
 if(b->fault==BAD_READBACK&&r->opcode==ATC1_CHECK_WORD&&r->address==ATLAS_ATC1_WORDS-1)b->response.word^=1;
 *out=b->response;
 if(b->fault==LOST_SUBMIT||(b->fault==LOST_RUN&&r->opcode==ATC1_RUN))return -1;
 return 0;
}
static int read_reply(void *ctx,atlas_atc1_response *r){struct bus *b=ctx;assert(b->pending);*r=b->response;if(b->fault==UNSTABLE_REPLY)r->word^=1;return 0;}
static int acknowledge(void *ctx,const atlas_atc1_response *r)
{
 struct bus *b=ctx;assert(b->pending&&r->epoch==b->response.epoch&&r->sequence==b->response.sequence&&r->code==b->response.code&&r->word==b->response.word);
 b->acks++;
 if(b->fault!=STUCK_ACK){b->pending=false;if(b->last_op==ATC1_RUN){b->running=true;b->s.phase=ATC1_RUNNING;}}
 return b->fault==LOST_ACK?-1:0;
}
static void reset(struct bus *b,const uint8_t pin[32],enum fault f)
{
 memset(b,0,sizeof *b);b->s.capability=ATLAS_ATC1_CAPABILITY;b->s.lease_id=16;
 memcpy(b->s.trusted_digest,pin,32);b->fault=f;
}
int main(int argc,char **argv)
{
 struct bus *b=malloc(sizeof *b);uint8_t *image=malloc(2*ATLAS_ATC1_WORDS);
 assert(b&&image);
 for(unsigned i=0;i<ATLAS_ATC1_WORDS;i++){
  uint16_t w=i%2?(uint16_t)(0xe000|(i&0x1fff)):(uint16_t)(i&0x7fff);
  image[2*i]=w&255;image[2*i+1]=w>>8;
 }
 if(argc==2){
  FILE *f=fopen(argv[1],"rb");assert(f);assert(fread(image,1,2*ATLAS_ATC1_WORDS,f)==2*ATLAS_ATC1_WORDS&&fgetc(f)==EOF);fclose(f);
 }else assert(argc==1);
 uint8_t pin[32],bad[32];unsigned len=0;
 assert(EVP_Digest(image,2*ATLAS_ATC1_WORDS,pin,&len,EVP_sha256(),NULL)==1&&len==32);
 atlas_atc1_io io={b,observe,submit,read_reply,acknowledge,heartbeat,revoke};atlas_atc1_receipt out;
 reset(b,pin,GOOD);memcpy(bad,pin,32);bad[0]^=1;
 assert(atlas_atc1_load(&io,16,image,2*ATLAS_ATC1_WORDS,bad,true,&out)==ATC1_BAD_INPUT&&!b->observes&&!b->pulses&&!b->submits&&!b->revokes);
 uint8_t save=image[1];image[1]=0x80;
 assert(EVP_Digest(image,2*ATLAS_ATC1_WORDS,bad,&len,EVP_sha256(),NULL)==1&&len==32);
 assert(atlas_atc1_load(&io,16,image,2*ATLAS_ATC1_WORDS,bad,true,&out)==ATC1_BAD_INPUT&&!b->observes&&!b->pulses&&!b->submits&&!b->revokes);
 image[1]=save;
 assert(atlas_atc1_load(&io,0,image,2*ATLAS_ATC1_WORDS,pin,true,&out)==ATC1_BAD_INPUT);
 assert(atlas_atc1_load(&io,16,image,2*ATLAS_ATC1_WORDS-1,pin,true,&out)==ATC1_BAD_INPUT);
 assert(atlas_atc1_load(&io,16,image,2*ATLAS_ATC1_WORDS,pin,true,NULL)==ATC1_BAD_INPUT);
 memset(bad,0,32);assert(atlas_atc1_load(&io,16,image,2*ATLAS_ATC1_WORDS,bad,true,&out)==ATC1_BAD_INPUT);
 assert(!b->observes&&!b->submits&&!b->acks&&!b->pulses&&!b->revokes);
 reset(b,pin,GOOD);b->s.epoch=UINT32_MAX;
 assert(atlas_atc1_load(&io,16,image,2*ATLAS_ATC1_WORDS,pin,true,&out)==ATC1_REVOKE_REQUESTED&&!b->submits&&b->revokes==1);
 reset(b,pin,GOOD);b->s.phase=ATC1_RUNNING;b->s.pages=1;b->running=true;
 assert(atlas_atc1_load(&io,16,image,2*ATLAS_ATC1_WORDS,pin,true,&out)==ATC1_REVOKE_REQUESTED&&!b->submits&&b->revokes==1);
 reset(b,pin,GOOD);b->s.phase=ATC1_FAILED;b->s.epoch=17;b->s.written=15;b->s.verified=9;
 assert(atlas_atc1_load(&io,16,image,2*ATLAS_ATC1_WORDS,pin,false,&out)==ATC1_OK&&out.epoch==18&&b->s.written==ATLAS_ATC1_WORDS&&b->s.verified==ATLAS_ATC1_WORDS&&!b->revokes);

 for(unsigned run=0;run<=1;run++){
  reset(b,pin,GOOD);
  assert(atlas_atc1_load(&io,16,image,2*ATLAS_ATC1_WORDS,pin,run,&out)==ATC1_OK);
  assert(b->submits==65539+run&&b->acks==b->submits&&!b->revokes&&b->running==!!run&&out.running==!!run&&out.words==ATLAS_ATC1_WORDS&&out.epoch==1&&out.sequence==65538+run&&out.lease_id==16&&!memcmp(out.digest,pin,32));
  printf("PASS Classic %u-command typed contract run=%u, %u observations\n",b->submits,run,b->observes);
 }
 for(enum fault f=BAD_CAP;f<=UNKNOWN_FLAGS;f++){
  reset(b,pin,f);
  assert(atlas_atc1_load(&io,16,image,2*ATLAS_ATC1_WORDS,pin,true,&out)==ATC1_REVOKE_REQUESTED&&b->revokes==1&&!out.words&&!out.running);
  if(f<=UNSTABLE||f==HEARTBEAT_FAIL||f==UNKNOWN_FLAGS)assert(!b->submits);
  if(f==LOST_SUBMIT||f==BAD_REPLY||f==UNSTABLE_REPLY)assert(b->submits==1&&!b->acks);
  if(f==LOST_ACK||f==STUCK_ACK)assert(b->submits==1&&b->acks==1);
  if(f==BAD_READBACK||f==BAD_HASH)assert(b->submits==65538&&b->acks==65537);
  if(f==EARLY_RUN||f==LOST_RUN)assert(b->submits==65540&&b->acks==65539);
  printf("REJECT Classic fixture fault %u, submits=%u, acks=%u\n",f,b->submits,b->acks);
 }
 free(image);free(b);puts("PASS typed Classic lease loader; no physical access");return 0;
}
