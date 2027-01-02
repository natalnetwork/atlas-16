/* Portable inverse wire fixture: no actual board or guest authority. */
#include "atlas_office_open_wire.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static int observe(void *p,atlas_office_open_observed *o){*o=*(atlas_office_open_observed *)p;return 0;}
static uint16_t u16(const uint8_t *p){return (uint16_t)(p[0]|((uint16_t)p[1]<<8));}
static uint32_t u32(const uint8_t *p){return (uint32_t)u16(p)|((uint32_t)u16(p+2)<<16);}
int main(void){
 const uint8_t rom[32]={0xab,0xb0,0xe8,0x64,0x76,0x1b,0x57,0xbd,0x3c,0x5a,0xb8,0x2f,0x65,0xb7,0x41,0x6a,0xda,0x54,0xa1,0x5f,0xe7,0xb7,0x84,0x61,0x53,0x81,0x0e,0x1a,0x31,0xf2,0x06,0xe3};
 atlas_fwr_ingress g={1,2,77};atlas_fwr_receipt r={0};r.generation=1;r.sectors=2;
 memcpy(r.image_name,"GEN-0000000000000001-0123456789abcdef0123456789abcdef.IMG",58);
 uint8_t h[7],image[4096],payload[62],in[564],reply[124];unsigned cases=0;
 while(fread(h,1,sizeof h,stdin)==sizeof h){
   atlas_office_open_observed o={0};o.ingress=g;o.receipt=r;memcpy(o.rom,rom,32);o.transport_epoch=3;o.version=7;
   o.session=5;o.freeze_epoch=6;o.profile=h[0];o.total=u16(h+1);size_t im=u16(h+3),pn=u16(h+5);
   assert(im<=sizeof image&&pn<=sizeof payload&&fread(image,1,im,stdin)==im&&fread(payload,1,pn,stdin)==pn);
   o.mode=2;o.old_bank=o.current_bank=1;o.scope=AOO_CHUNK;o.exclusive=o.receiving=1;
   atlas_office_open_provider p={&o,observe};atlas_office_open_wire *w=NULL;
   assert(atlas_office_open_wire_prepare(&g,&r,3,o.profile,rom,image,im,payload,pn,&p,&w)==FWR_OK);
   atlas_office_open_result z={0};assert(atlas_office_open_wire_take(w,&z)==FWR_INCOMPLETE);
   for(unsigned off=0;off<o.total;off+=60){
     unsigned n=o.total-off;if(n>60)n=60;o.offset=off;o.count=(uint16_t)n;
     assert(fread(in,1,sizeof in,stdin)==sizeof in);
     assert(atlas_office_open_wire_exchange(w,in,sizeof in,reply,sizeof reply)==0);
     assert(fwrite(reply,1,sizeof reply,stdout)==sizeof reply);
   }
   o.scope=AOO_COMMIT;o.offset=o.total;o.count=0;o.crc_verified=1;
   assert(fread(in,1,sizeof in,stdin)==sizeof in);o.candidate_crc=u32(in+40);
   assert(atlas_office_open_wire_exchange(w,in,sizeof in,reply,sizeof reply)==0);
   assert(fwrite(reply,1,sizeof reply,stdout)==sizeof reply);
   assert(atlas_office_open_wire_take(w,&z)==FWR_INCOMPLETE);
   o.scope=AOO_DRAINING;assert(atlas_office_open_wire_take(w,&z)==FWR_INCOMPLETE);
   o.scope=AOO_DELIVERED;o.current_bank=0;o.exclusive=o.receiving=0;o.scrubbed=1;
   assert(atlas_office_open_wire_take(w,&z)==FWR_OK&&z.version==7&&z.session==5&&z.freeze_epoch==6);
   assert(z.length==o.total&&z.candidate_crc==o.candidate_crc&&z.old_bank==1&&z.current_bank==0);
   assert(fputc(z.kind,stdout)!=EOF&&fputc(z.length&255,stdout)!=EOF&&fputc(z.length>>8,stdout)!=EOF);
   assert(atlas_office_open_wire_take(w,&z)==FWR_INCOMPLETE);
   memset(reply,0x5a,sizeof reply);assert(atlas_office_open_wire_exchange(w,in,sizeof in,reply,sizeof reply)!=0);
   for(size_t i=0;i<sizeof reply;i++)assert(reply[i]==0x5a);
   atlas_office_open_wire_close(w);cases++;
 }
 assert(feof(stdin)&&cases==3);return 0;
}
