/* Independent canonical QMR1/resource validation fixtures (no device map). */
#include "atlas_hps_resource_map.h"
#include <openssl/sha.h>
#include <stdio.h>
#include <string.h>
static unsigned checks;
#define CHECK(x) do{++checks;if(!(x)){fprintf(stderr,"FAIL %s:%d: %s\n",__FILE__,__LINE__,#x);return 1;}}while(0)
static void le32(__u8 *p,__u32 v){for(unsigned i=0;i<4;i++)p[i]=(__u8)(v>>(i*8));}
static int hash(void *x,const __u8 *p,size_t n,__u8 out[32]){if(x)return -1;return SHA256(p,n,out)?0:-1;}
static const __u32 offsets[]={0x40000,0x40880,0x40400,0x40800,0x40900};
static const __u32 spans[]={256,128,1024,128,128};
static void fixture(__u8 q[160],struct atlas_kio_resource resources[5]){
 memset(q,0,160);memcpy(q,"QMR1\1\5\0\0",8);le32(q+8,0xff200000);le32(q+12,0x200000);
 for(unsigned i=0;i<5;i++){__u8 *p=q+16+16*i;le32(p,i+1);le32(p+4,offsets[i]);le32(p+8,0xff200000+offsets[i]);le32(p+12,spans[i]);
  resources[4-i]=(struct atlas_kio_resource){i+1,0xff200000u+offsets[i],spans[i]};}
 memset(q+96,0x42,32);memset(q+128,0x43,32);
}
static int validate(__u8 q[160],struct atlas_kio_resource *r,size_t n){__u8 pin[32];hash(NULL,q,160,pin);return atlas_kio_map_validate(q,160,pin,hash,NULL,r,n);}
int main(void){
 __u8 q[160],pin[32];struct atlas_kio_resource resources[6];fixture(q,resources);
 CHECK(!validate(q,resources,5));hash(NULL,q,160,pin);pin[0]^=1;
 CHECK(atlas_kio_map_validate(q,160,pin,hash,NULL,resources,5)!=0);
 hash(NULL,q,160,pin);CHECK(atlas_kio_map_validate(q,159,pin,hash,NULL,resources,5)!=0);
 CHECK(atlas_kio_map_validate(q,160,pin,hash,&checks,resources,5)!=0);
 CHECK(atlas_kio_map_validate(q,160,pin,NULL,NULL,resources,5)!=0);
 CHECK(validate(q,resources,4)!=0&&validate(q,resources,6)!=0);
 for(unsigned i=0;i<5;i++){
  fixture(q,resources);resources[i].base+=4;CHECK(validate(q,resources,5)!=0);
  fixture(q,resources);resources[i].span+=4;CHECK(validate(q,resources,5)!=0);
  fixture(q,resources);resources[i].port=0;CHECK(validate(q,resources,5)!=0);
  fixture(q,resources);resources[i].base=0x100000000ull+resources[i].base;CHECK(validate(q,resources,5)!=0);
  for(unsigned k=0;k<4;k++){fixture(q,resources);q[16+16*i+4*k]^=1;CHECK(validate(q,resources,5)!=0);}
 }
 fixture(q,resources);resources[0]=resources[1];CHECK(validate(q,resources,5)!=0);
 for(unsigned i=0;i<16;i++){fixture(q,resources);q[i]^=1;CHECK(validate(q,resources,5)!=0);}
 fixture(q,resources);memset(q+96,0,32);CHECK(validate(q,resources,5)!=0);
 fixture(q,resources);memset(q+128,0,32);CHECK(validate(q,resources,5)!=0);
 fixture(q,resources);le32(q+8,0xff000000);for(unsigned i=0;i<5;i++){le32(q+16+16*i+8,0xff000000+offsets[i]);resources[4-i].base=0xff000000+offsets[i];}
 CHECK(validate(q,resources,5)!=0);
 printf("PASS QMR1 resource binding %u checks, no actual device mapping\n",checks);return 0;
}
