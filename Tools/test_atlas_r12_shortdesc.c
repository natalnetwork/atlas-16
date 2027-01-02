#include <assert.h>
#include <stdio.h>
#include "atlas_r12_shortdesc.h"
int main(void)
{
 __u64 base,size;unsigned tests=0;
 for(unsigned n=0;n<4096;n++){
  __u32 d=(n<<20)|2u;
  int want=!(n>=0xc00&&n<0xfc0)&&!(n>=0xff2&&n<0xff4);
  int r=atlas_r12_l1_desc(d,&base,&size);
  assert(r==(want?ATLAS_R12_DESC_MAP:ATLAS_R12_DESC_BAD));
  if(want)assert(base==((__u64)n<<20)&&size==0x100000);
  tests++;
 }
 for(unsigned n=0;n<0x100000;n+=7){
  __u32 d=(n<<12)|2u;
  int want=!(n>=0xc0000&&n<0xfc000)&&!(n>=0xff200&&n<0xff400);
  int r=atlas_r12_l2_desc(d,&base,&size);
  assert(r==(want?ATLAS_R12_DESC_MAP:ATLAS_R12_DESC_BAD));if(want)assert(base==((__u64)n<<12)&&size==4096);tests++;
  r=atlas_r12_l2_desc(d|1u,&base,&size);
  assert(r==(want?ATLAS_R12_DESC_MAP:ATLAS_R12_DESC_BAD));if(want)assert(base==((__u64)n<<12)&&size==4096);tests++;
 }
 assert(atlas_r12_l1_desc(0,&base,&size)==ATLAS_R12_DESC_FAULT);tests++;
 assert(atlas_r12_l1_desc(3,&base,&size)==ATLAS_R12_DESC_MAP&&base==0&&size==0x100000);tests++;
 assert(atlas_r12_l1_desc(0x00040002,&base,&size)==ATLAS_R12_DESC_BAD);tests++;
 assert(atlas_r12_l1_desc(0x00001401,&base,&size)==ATLAS_R12_DESC_TABLE&&base==0x1400&&size==1024);tests++;
 assert(atlas_r12_l1_desc(0xff006001,&base,&size)==ATLAS_R12_DESC_TABLE&&base==0xff006000);tests++;
 assert(atlas_r12_l1_desc(0xff200001,&base,&size)==ATLAS_R12_DESC_BAD);tests++;
 assert(atlas_r12_l2_desc(0,&base,&size)==ATLAS_R12_DESC_FAULT);tests++;
 assert(atlas_r12_l2_desc(0xff1f0001,&base,&size)==ATLAS_R12_DESC_MAP&&base==0xff1f0000u&&size==65536);tests++;
 assert(atlas_r12_l2_desc(0xff200001,&base,&size)==ATLAS_R12_DESC_BAD);tests++;
 assert(atlas_r12_l2_desc(0xc0000001,&base,&size)==ATLAS_R12_DESC_BAD);tests++;
 printf("PASS %u ARM short-descriptor cases\n",tests);
}
