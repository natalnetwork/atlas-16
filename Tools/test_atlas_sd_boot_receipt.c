#include "atlas_sd_boot_receipt.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static const struct asbr_observation OBS={0,1,512,1,243597312,{0xaa585951,0x454d5521,0x01deadbe,0xef006218}};
static const uint8_t CID[]={0xaa,0x58,0x59,0x51,0x45,0x4d,0x55,0x21,0x01,0xde,0xad,0xbe,0xef,0x00,0x62,0x18};
static uint8_t nonce[16],kernel[32],dtb[32];
static int zero(const void *v,size_t n){const uint8_t *p=v;while(n--)if(*p++)return 0;return 1;}
static struct asbr_state complete(void){struct asbr_state s={0};for(unsigned i=0;i<4;i++)assert(asbr_observe(&s,i,&OBS));return s;}
int main(void){
 for(unsigned i=0;i<16;i++)nonce[i]=(uint8_t)(i+1);
 for(unsigned i=0;i<32;i++){kernel[i]=(uint8_t)(i+1);dtb[i]=(uint8_t)(64-i);}
 uint8_t wire[ASBR_WIRE_BYTES];struct asbr_state s=complete();struct asbr_card got;
 assert(asbr_make(&s,wire,sizeof wire,nonce,kernel,dtb,ASBR_REQUIRED));
 assert(asbr_validate(wire,sizeof wire,nonce,kernel,dtb,&got)&&got.sectors==OBS.sectors&&!memcmp(got.cid,CID,16));
 uint8_t original[sizeof wire];memcpy(original,wire,sizeof wire);
 assert(!asbr_make(&s,wire,sizeof wire,nonce,kernel,dtb,ASBR_REQUIRED)&&zero(wire,sizeof wire));
 for(unsigned i=0;i<4;i++){s=(struct asbr_state){0};for(unsigned j=0;j<i;j++)assert(asbr_observe(&s,j,&OBS));assert(!asbr_make(&s,wire,sizeof wire,nonce,kernel,dtb,ASBR_REQUIRED)&&zero(wire,sizeof wire));assert(!asbr_observe(&s,i,&OBS));}
 for(unsigned i=0;i<4;i++){s=(struct asbr_state){0};for(unsigned j=0;j<i;j++)assert(asbr_observe(&s,j,&OBS));
   struct asbr_observation bad=OBS;bad.cid[0]^=1;if(!i){bad.controller=1;}assert(!asbr_observe(&s,i,&bad));assert(!asbr_observe(&s,i,&OBS));}
 s=(struct asbr_state){0};assert(!asbr_observe(&s,1,&OBS)&&!asbr_observe(&s,0,&OBS));
 s=(struct asbr_state){0};assert(asbr_observe(&s,0,&OBS)&&!asbr_observe(&s,0,&OBS)&&!asbr_observe(&s,1,&OBS));
 for(unsigned i=0;i<4;i++){struct asbr_observation bad=OBS;s=(struct asbr_state){0};assert(asbr_observe(&s,0,&OBS));bad.cid[i]^=1;assert(!asbr_observe(&s,1,&bad));}
 s=(struct asbr_state){0};assert(asbr_observe(&s,0,&OBS));struct asbr_observation changed=OBS;changed.sectors+=2048;assert(!asbr_observe(&s,1,&changed));
 s=complete();assert(!asbr_make(&s,wire,sizeof wire,nonce,kernel,dtb,ASBR_REQUIRED^1)&&zero(wire,sizeof wire));assert(!asbr_make(&s,wire,sizeof wire,nonce,kernel,dtb,ASBR_REQUIRED));
 uint8_t zeros[32]={0};
 s=complete();assert(!asbr_make(&s,wire,sizeof wire,zeros,kernel,dtb,ASBR_REQUIRED)&&zero(wire,sizeof wire));
 s=complete();assert(!asbr_make(&s,wire,sizeof wire,nonce,zeros,dtb,ASBR_REQUIRED)&&zero(wire,sizeof wire));
 s=complete();assert(!asbr_make(&s,wire,sizeof wire,nonce,kernel,zeros,ASBR_REQUIRED)&&zero(wire,sizeof wire));
 unsigned rejected=0;for(unsigned i=0;i<sizeof wire;i++){
   if(i>=32&&i<56)continue;/* card observation payload (live binding needed) */
   memcpy(wire,original,sizeof wire);wire[i]^=1;memset(&got,0xff,sizeof got);
   assert(!asbr_validate(wire,sizeof wire,nonce,kernel,dtb,&got)&&zero(&got,sizeof got));rejected++;
 }
 for(unsigned n=0;n<sizeof wire;n++){memset(&got,0xff,sizeof got);assert(!asbr_validate(original,n,nonce,kernel,dtb,&got)&&zero(&got,sizeof got));rejected++;}
 memcpy(wire,original,sizeof wire);wire[32]^=1;
 assert(asbr_validate(wire,sizeof wire,nonce,kernel,dtb,&got)&&memcmp(got.cid,CID,16));/* not authentication */
 memcpy(wire,original,sizeof wire);memset(wire+32,0,16);assert(!asbr_validate(wire,sizeof wire,nonce,kernel,dtb,&got)&&zero(&got,sizeof got));
 memcpy(wire,original,sizeof wire);memset(wire+48,0,8);assert(!asbr_validate(wire,sizeof wire,nonce,kernel,dtb,&got)&&zero(&got,sizeof got));
 uint8_t wronghash[32];memcpy(wronghash,kernel,32);wronghash[0]^=1;assert(!asbr_validate(original,sizeof wire,nonce,wronghash,dtb,&got));
 memcpy(wronghash,dtb,32);wronghash[0]^=1;assert(!asbr_validate(original,sizeof wire,nonce,kernel,wronghash,&got));
 uint8_t wrong[16];memcpy(wrong,nonce,16);wrong[0]^=1;assert(!asbr_validate(original,sizeof wire,wrong,kernel,dtb,&got)&&zero(&got,sizeof got));
 printf("PASS SD boot receipt: four ordered observations, exact pins and challenge, %u altered structure/length refusals, source provenance still required\n",rejected);
 return 0;
}
