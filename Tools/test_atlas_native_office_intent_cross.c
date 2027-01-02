/* Independent byte-vector AOI1 C client on x86 and Cortex-A9. */
#include "atlas_native_office_intent_client.h"
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>
#include <string.h>
typedef struct { uint32_t data[7],nonce,expected;unsigned state,reads,writes;int denied;atlas_office_intent_context x; } fixture;
static int read32(void *v,unsigned a,uint32_t *o){
 fixture *f=v;f->reads++;
 if(a==0)*o=UINT32_C(0x31494f41);
 else if(a==1)*o=f->state==0?33:f->state==1?96:f->denied?36:44;
 else if(a==4)*o=f->nonce;
 else if(a>=5&&a<=11)*o=f->data[a-5];else return -1;
 return 0;
}
static int write32(void *v,unsigned a,uint32_t n){
 fixture *f=v;f->writes++;
 if(a==3&&f->state==0&&n==f->expected){f->state=1;return 0;}
 if(a==2&&f->state==1&&n==f->nonce+1){f->state=2;f->nonce=n;return 0;}
 if(a==12&&f->state==2&&n==f->nonce){f->state=0;return 0;}return -1;
}
static int observe(void *v,const uint8_t rom[32],atlas_office_intent_context *o){
 static const uint8_t pin[]={0x5d,0x4f,0x43,0x53,0x35,0x71,0x06,0x3b,0xae,0xf3,0xb4,0x5b,0x68,0x66,0xa1,0xe6,0x66,0x5c,0x46,0x30,0x0f,0x7a,0x21,0xbe,0x6f,0x93,0x14,0xae,0x8a,0xd6,0xa0,0x9b};
 fixture *f=v;assert(!memcmp(rom,pin,32));*o=f->x;o->host_drained=o->cpu_drained=f->state==0;o->host_fresh=o->cpu_fresh=f->nonce==0;return 0;
}
int main(void){
 uint8_t in[36];unsigned count=0;
 while(fread(in,1,sizeof in,stdin)==sizeof in){
  fixture f={0};f.x.boot=UINT64_C(0x1122334455667788);f.x.generation=UINT64_C(0xdeadbeef01234567);f.x.owner=0x7788;
  f.x.profile=in[0];f.x.mode=in[1];f.x.bank=in[2];f.x.live=1;f.denied=in[3];
  for(unsigned j=0;j<4;j++)f.expected|=(uint32_t)in[4+j]<<(8*j);
  for(unsigned i=0;i<7;i++)for(unsigned j=0;j<4;j++)f.data[i]|=(uint32_t)in[8+4*i+j]<<(8*j);
  atlas_office_intent_io io={&f,read32,write32,observe};
  atlas_office_intent_client *c=atlas_office_intent_client_create(&io,16);assert(c);atlas_office_intent_notice n;
  int r=atlas_office_intent_client_query(c,f.expected,&n);
  if(r==ATLAS_INTENT_OBSERVED)printf("OK %" PRIu64 " %" PRIu64 " %" PRIu32 " %u %u %u %u %u %u\n",n.boot,n.generation,n.serial,n.owner,n.key_sequence,n.profile,n.mode,n.bank,n.save);
  else if(r==ATLAS_INTENT_NONE)puts("NONE");
  else {unsigned rd=f.reads,wr=f.writes;assert(atlas_office_intent_client_query(c,f.expected,&n)==-1&&f.reads==rd&&f.writes==wr);puts("DENY");}
  atlas_office_intent_client_destroy(c);count++;
 }
 assert(feof(stdin)&&count);return 0;
}
