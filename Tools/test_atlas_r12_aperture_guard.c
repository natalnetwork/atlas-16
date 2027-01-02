#include <assert.h>
#include <stdio.h>
#include "atlas_r12_aperture_guard.h"
int main(void)
{
 unsigned tests=0;
 struct {__u64 start,size;int ok;} x[]={
  {0,1,1},{0,0x40000000,1},{0x30000000,0x8000000,1},
  {0xbffff000,4096,1},{0xbfffffff,1,1},{0xbfffffff,2,0},
  {0xc0000000,1,0},{0xc0000000,0x3c000000,0},{0xfbffffff,1,0},
  {0xfc000000,4096,1},{0xff006000,4096,1},{0xff1fffff,1,1},{0xff1fffff,2,0},
  {0xff200000,1,0},{0xff3fffff,1,0},{0xff400000,4096,1},
  {0xffd05000,4096,1},{0xffffffff,1,1},{0xffffffff,2,0},
  {0x100000000ULL,1,0},{~0ULL,2,0},{0,~0ULL,0},{0,0,0}
 };
 for(unsigned i=0;i<sizeof(x)/sizeof(x[0]);i++){assert(atlas_r12_span_allowed(x[i].start,x[i].size)==x[i].ok);tests++;}
 for(unsigned i=0;i<4096;i++){
  assert(atlas_r12_span_allowed(0xc0000000ULL-i-1, i+1));
  assert(!atlas_r12_span_allowed(0xc0000000ULL-i-1, i+2));
  assert(atlas_r12_span_allowed(0xff200000ULL-i-1, i+1));
  assert(!atlas_r12_span_allowed(0xff200000ULL-i-1, i+2));
  tests+=4;
 }
 assert(atlas_r12_pfn_allowed(0xff1ff,4095,1));tests++;
 assert(!atlas_r12_pfn_allowed(0xff1ff,4095,2));tests++;
 assert(!atlas_r12_pfn_allowed(0xff200,0,1));tests++;
 assert(!atlas_r12_pfn_allowed(0x100000,0,1));tests++;
 assert(!atlas_r12_pfn_allowed(~0ULL,0,1));tests++;
 assert(!atlas_r12_pfn_allowed(1ULL<<52,0,1));tests++;
 assert(!atlas_r12_pfn_allowed(0,4096,1));tests++;
 assert(!atlas_r12_pfn_allowed(0,0,0));tests++;
 printf("PASS %u R12 aperture span cases\n",tests);
}
