/* Typed C client test: independent in-process ATB2 fixture; not FPGA RTL. */
#include "../Software/tools/atlas_atb2_loader.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <openssl/evp.h>
enum {L=1,O=2,V=4,H=16,B=32,R=64,A=128};
enum fault {GOOD,BAD_CAP,STAGE_FAIL,LOST_GO,BAD_REPLY,LOST_ACK,FINAL_WRONG,FORGED_HASH,LOST_RUN,HEARTBEAT_FAIL,STUCK_ACK};
struct bus {
 uint32_t r[37],stage,phase,go,ack,pulses,revokes,reads,writes,command,addr,epoch,seq,written,verified;
 uint32_t expected[8],digest[8],reply[3];
 uint16_t store[ATLAS_ATB2_WORDS];
 enum fault fault;bool active,reply_live,run_seen;
};
static uint32_t fl(const struct bus *b)
{
 return (b->active?L:0)|(b->reply_live?O|V:0)|(b->phase==5?0:H|B)|
 (b->phase>=4?R:0)|(b->phase>=1&&b->phase<=3?A:0)|(b->phase<<9)|((b->phase>=4?8:0)<<13);
}
static int read32(void *ctx,unsigned w,uint32_t *out)
{
 struct bus *b=ctx;b->reads++;
 if(w==0)*out=b->fault==BAD_CAP?0x41544231u:0x41544232u;
 else if(w==1)*out=fl(b);
 else if(w==2)*out=0x41544f32u;
 else if(w==3)*out=b->epoch;
 else if(w==4)*out=b->seq;
 else if(w==5)*out=b->written;
 else if(w>=6&&w<=13)*out=b->digest[w-6];
 else if(w==14)*out=b->stage;
 else if(w==15)*out=b->verified;
 else if(w>=30&&w<=32&&b->reply_live)*out=b->reply[w-30];
 else assert(0);
 return 0;
}
static int write32(void *ctx,unsigned w,uint32_t value)
{
 struct bus *b=ctx;b->writes++;assert(b->active);assert(w<=36);
 if(w==28){
  assert(value==0x474f2121u&&b->stage==0x1fff&&!b->reply_live);
  b->go++;b->command=b->r[16]&15;b->addr=b->r[19];uint32_t prev=b->seq;
  assert(b->r[17]==b->epoch&&b->r[18]==b->seq);
  if(b->command==1){b->epoch++;b->seq=0;b->phase=0;b->written=b->verified=0;memset(b->digest,0,32);}
  else {b->seq++;
   if(b->command==2){assert(b->phase==0&&b->r[16]==0x82);memcpy(b->expected,b->r+20,32);b->phase=1;}
   else if(b->command==3){assert(b->phase==1&&b->written==b->addr);b->store[b->written++]=(uint16_t)b->r[36];if(b->written==ATLAS_ATB2_WORDS)b->phase=2;}
   else if(b->command==4){assert(b->phase==2&&b->verified==b->addr);b->verified++;
      if(b->verified==ATLAS_ATB2_WORDS){b->phase=3;memcpy(b->digest,b->expected,32);if(b->fault==FORGED_HASH)b->digest[7]^=1;}}
   else if(b->command==5){assert(b->phase==3);b->phase=4;}
   else if(b->command==6){assert(b->phase==4);b->run_seen=true;}
   else assert(0);
  }
  b->reply[0]=b->epoch;b->reply[1]=prev;
  b->reply[2]=b->command==4?(uint32_t)b->store[b->addr]<<16:0;
  if(b->fault==BAD_REPLY)b->reply[0]^=1;
  if(b->fault==FINAL_WRONG&&b->command==4&&b->addr==ATLAS_ATB2_WORDS-1)b->reply[2]^=1<<16;
  b->reply_live=true;
  if(b->fault==LOST_GO||(b->fault==LOST_RUN&&b->command==6))return -1;
 }else if(w==35){
   assert(value==0x41434b21u&&b->reply_live&&b->r[33]==b->reply[0]&&b->r[34]==b->reply[1]);
   b->ack++;
   if(b->fault!=STUCK_ACK){b->stage=0;b->reply_live=false;if(b->command==6)b->phase=5;}
   if(b->fault==LOST_ACK)return -1;
 }else {
   b->r[w]=value;
   if(w>=16&&w<=27)b->stage|=1u<<(w-16);
   else if(w==36)b->stage|=1u<<12;
   else assert(w==33||w==34);
   if(b->fault==STAGE_FAIL&&w==36)return -1;
 }
 return 0;
}
static int heartbeat(void *ctx){struct bus *b=ctx;b->pulses++;return b->fault==HEARTBEAT_FAIL?-1:0;}
static void revoke(void *ctx){struct bus *b=ctx;b->revokes++;b->active=false;}
int main(void)
{
 uint8_t *image=malloc(ATLAS_ATB2_WORDS*2u),pin[32];struct bus *b=malloc(sizeof *b);
 assert(image&&b);for(unsigned i=0;i<ATLAS_ATB2_WORDS*2u;i++)image[i]=(uint8_t)(i*11u+(i>>13));
 unsigned len=0;assert(EVP_Digest(image,ATLAS_ATB2_WORDS*2u,pin,&len,EVP_sha256(),NULL)==1&&len==32);
 atlas_atb2_io io={b,read32,write32,heartbeat,revoke};atlas_atb2_receipt out;
 unsigned checks=0;
 memset(b,0,sizeof *b);b->active=true;pin[0]^=1;
 assert(atlas_atb2_load(&io,image,2u*ATLAS_ATB2_WORDS,pin,true,&out)==ATB2_BAD_INPUT&&b->writes==0&&b->reads==0&&b->pulses==0);checks++;
 pin[0]^=1;
 for(unsigned run=0;run<=1;run++){
  memset(b,0,sizeof *b);b->active=true;
  assert(atlas_atb2_load(&io,image,2u*ATLAS_ATB2_WORDS,pin,run,&out)==ATB2_OK);checks++;
  assert(b->go==180227+run&&b->ack==b->go&&b->revokes==0&&b->run_seen==!!run&&b->pulses>1000&&out.words==ATLAS_ATB2_WORDS&&out.running==!!run&&out.next_sequence==180226+run&&!memcmp(out.digest,pin,32));checks++;
  for(unsigned i=0;i<ATLAS_ATB2_WORDS;i++)assert(b->store[i]==(uint16_t)(image[2*i]|(uint16_t)image[2*i+1]<<8));
  printf("PASS full %u-command fixture run=%u, %u heartbeat calls, %u reads, %u writes\n",b->go,run,b->pulses,b->reads,b->writes);
 }
 for(enum fault f=BAD_CAP;f<=STUCK_ACK;f++){
  memset(b,0,sizeof *b);b->active=true;b->fault=f;
  assert(atlas_atb2_load(&io,image,2u*ATLAS_ATB2_WORDS,pin,true,&out)==ATB2_REVOKE_REQUESTED&&b->revokes==1&&!b->active&&!out.words&&!out.running);checks++;
  if(f==BAD_CAP||f==STAGE_FAIL||f==HEARTBEAT_FAIL)assert(!b->go);
  if(f==BAD_REPLY||f==LOST_GO)assert(b->go==1&&b->ack==0);
  if(f==LOST_ACK||f==STUCK_ACK)assert(b->go==1&&b->ack==1);
  if(f==FINAL_WRONG)assert(b->go==180226&&b->ack==180225&&!b->run_seen);
  if(f==FORGED_HASH)assert(b->go==180226&&b->ack==b->go&&!b->run_seen);
  if(f==LOST_RUN)assert(b->go==180228&&b->ack==180227&&b->run_seen);
  checks++;printf("REJECT fixture fault %u, go=%u ack=%u\n",f,b->go,b->ack);
 }
 free(image);free(b);printf("PASS %u C ATB2 loader checks; no physical access\n",checks);return 0;
}
