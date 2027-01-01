#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <openssl/evp.h>
#include "../Software/driver/atlas_boot_sector_resource.h"
static unsigned checks;
#define CHECK(x) do{++checks;if(!(x)){fprintf(stderr,"FAIL %u: %s\n",__LINE__,#x);exit(1);}}while(0)
static int sha(void *c,const __u8*p,size_t n,__u8 out[32]){(void)c;unsigned k=0;return EVP_Digest(p,n,out,&k,EVP_sha256(),NULL)==1&&k==32?0:-1;}
static void le(__u8*p,__u32 v){for(unsigned i=0;i<4;i++)p[i]=(__u8)(v>>(i*8));}
static void source(__u8 q[160],__u8 qs[32],__u8 s[144],__u8 ss[32],struct atlas_kio_resource r[5],struct atlas_kio_resource *sector){
 memset(q,0,160);memset(s,0,144);memcpy(q,"QMR3\003\005\005\0",8);le(q+8,0xff200000);le(q+12,0x200000);
 unsigned off[]={0x40000,0x40880,0x40400,0x40800,0x40900},span[]={256,128,1024,128,128};
 for(unsigned i=0;i<5;i++){le(q+16+i*16,i+1);le(q+20+i*16,off[i]);le(q+24+i*16,0xff200000+off[i]);le(q+28+i*16,span[i]);r[i]=(struct atlas_kio_resource){i+1,0xff200000+off[i],span[i]};}
 memset(q+96,0x11,32);memset(q+128,0x22,32);CHECK(sha(NULL,q,160,qs)==0);
 memcpy(s,"QSR1\001\006\005\0",8);le(s+8,0xff200000);le(s+12,0x200000);le(s+16,0x9040);le(s+20,0xff209040);le(s+24,64);le(s+28,0x7ff);le(s+32,0x63f);le(s+36,0x1f0);
 memcpy(s+48,qs,32);memcpy(s+80,q+96,32);memcpy(s+112,q+128,32);CHECK(sha(NULL,s,144,ss)==0);*sector=(struct atlas_kio_resource){6,0xff209040,64};
}
static int valid(__u8*q,__u8*qs,__u8*s,__u8*ss,struct atlas_kio_resource*r,struct atlas_kio_resource*sector){return atlas_boot_sector_resource_validate(q,160,qs,r,5,s,144,ss,sector,sha,NULL);}
int main(void){
 __u8 q[160],qs[32],s[144],ss[32];struct atlas_kio_resource r[5],sector;
 source(q,qs,s,ss,r,&sector);CHECK(valid(q,qs,s,ss,r,&sector)==0);
 static const __u8 expected_sha[32]={0xf6,0xf7,0xc0,0x31,0x03,0x8f,0x71,0x9a,0xe4,0x95,0x92,0x6c,0x1c,0x3b,0x77,0xe3,0x72,0x72,0xa9,0xaf,0xaf,0x2f,0xae,0xb9,0x97,0xa9,0x92,0xb6,0xeb,0x45,0x26,0xff};CHECK(memcmp(ss,expected_sha,32)==0);
 /* Even an independently rehashed wrong structure is not an allowed resource. */
 unsigned offsets[]={0,4,5,6,7,8,12,16,20,24,28,32,36,40,44,48,80,112,143};
 for(unsigned i=0;i<sizeof offsets/sizeof offsets[0];i++){source(q,qs,s,ss,r,&sector);s[offsets[i]]^=1;CHECK(sha(NULL,s,144,ss)==0);CHECK(valid(q,qs,s,ss,r,&sector)!=0);}
 source(q,qs,s,ss,r,&sector);ss[0]^=1;CHECK(valid(q,qs,s,ss,r,&sector)!=0);
 source(q,qs,s,ss,r,&sector);memset(ss,0,32);CHECK(valid(q,qs,s,ss,r,&sector)!=0);
 source(q,qs,s,ss,r,&sector);CHECK(atlas_boot_sector_resource_validate(q,160,qs,r,5,s,143,ss,&sector,sha,NULL)!=0);
 source(q,qs,s,ss,r,&sector);sector.port=5;CHECK(valid(q,qs,s,ss,r,&sector)!=0);
 source(q,qs,s,ss,r,&sector);sector.base-=64;CHECK(valid(q,qs,s,ss,r,&sector)!=0);
 source(q,qs,s,ss,r,&sector);sector.span=128;CHECK(valid(q,qs,s,ss,r,&sector)!=0);
 source(q,qs,s,ss,r,&sector);r[0].base+=64;CHECK(valid(q,qs,s,ss,r,&sector)!=0);
 source(q,qs,s,ss,r,&sector);memcpy(q,"QMR2\002\005\004\0",8);CHECK(sha(NULL,q,160,qs)==0);memcpy(s+48,qs,32);CHECK(sha(NULL,s,144,ss)==0);CHECK(valid(q,qs,s,ss,r,&sector)!=0);
 source(q,qs,s,ss,r,&sector);q[96]^=1;CHECK(sha(NULL,q,160,qs)==0);memcpy(s+48,qs,32);CHECK(sha(NULL,s,144,ss)==0);CHECK(valid(q,qs,s,ss,r,&sector)!=0);
 source(q,qs,s,ss,r,&sector);CHECK(atlas_boot_sector_resource_validate(q,160,qs,r,4,s,144,ss,&sector,sha,NULL)!=0);
 printf("PASS restricted companion resource validation %u checks, no physical access\n",checks);return 0;
}
