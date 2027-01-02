#include "atlas_r10_final_reset.h"
#include <assert.h>
#include <stdio.h>
#define SD (UINT32_C(1)<<22)
struct model { struct atlas_r10_reset_sample v; unsigned r,q,w,fail_read,mut_read,which,fail_mmc,fail_write,alter_mmc,alter_reset; };
static unsigned groups;
static struct model fresh(void){struct model m={0};m.v.per=UINT32_C(0x1000001f);m.v.per2=255;m.v.bridge=7;return m;}
static int read_reset(void *p,struct atlas_r10_reset_sample *s){
 struct model *m=p;++m->r;if(m->r==m->fail_read)return -1;*s=m->v;
 if(m->r==m->mut_read){switch(m->which){case 0:s->per^=SD;break;case 1:s->per2^=1;break;case 2:s->bridge^=1;break;case 3:s->ports^=1;break;default:s->per^=UINT32_C(1)<<20;break;}}
 return 0;
}
static int quiesce(void *p){struct model *m=p;++m->q;if(m->alter_mmc)m->v.per^=UINT32_C(1)<<20;return m->fail_mmc?-1:0;}
static int reset(void *p,uint32_t before,uint32_t after){
 struct model *m=p;++m->w;assert(m->q==1&&m->v.per==before&&!(before&SD)&&after==(before|SD));
 if(m->fail_write)return -1;
 m->v.per=after;if(m->alter_reset)m->v.per^=UINT32_C(1)<<20;return 0;
}
static int run(struct model *m,int pin,int fence){
 struct atlas_r10_final_reset_session s={0};
 const struct atlas_r10_final_reset_ops o={m,read_reset,quiesce,reset};
 int r=atlas_r10_final_reset(&s,&o,pin,fence);
 unsigned reads=m->r,q=m->q,w=m->w;
 assert(atlas_r10_final_reset(&s,&o,1,1)!=0&&m->r==reads&&m->q==q&&m->w==w);
 ++groups;return r;
}
int main(void){
 struct model m=fresh();assert(run(&m,1,1)==0&&m.r==6&&m.q==1&&m.w==1&&m.v.per==ATLAS_R10_PER_MASTER_MASK);
 for(int pin=0;pin<2;pin++)for(int fence=0;fence<2;fence++)if(!pin||!fence){m=fresh();assert(run(&m,pin,fence)!=0&&!m.r&&!m.q&&!m.w);}
 for(unsigned i=1;i<=6;i++){
  m=fresh();m.fail_read=i;assert(run(&m,1,1)!=0&&m.q==(i>2)&&m.w==(i>4));
  for(unsigned f=0;f<5;f++){m=fresh();m.mut_read=i;m.which=f;assert(run(&m,1,1)!=0&&m.q==(i>2)&&m.w==(i>4));}
 }
 m=fresh();m.fail_mmc=1;assert(run(&m,1,1)!=0&&m.r==2&&m.q==1&&!m.w);
 m=fresh();m.alter_mmc=1;assert(run(&m,1,1)!=0&&m.q==1&&!m.w);
 m=fresh();m.alter_reset=1;assert(run(&m,1,1)!=0&&m.q==1&&m.w==1);
 m=fresh();m.fail_write=1;assert(run(&m,1,1)!=0&&m.r==4&&m.q==1&&m.w==1);
 for(unsigned bit=0;bit<32;bit++)if(UINT32_C(0x1000001f)&(UINT32_C(1)<<bit)){
  m=fresh();m.v.per^=UINT32_C(1)<<bit;assert(run(&m,1,1)!=0&&!m.q&&!m.w);
 }
 m=fresh();m.v.per|=SD;assert(run(&m,1,1)!=0&&!m.q&&!m.w);
 m=fresh();m.v.per|=UINT32_C(1)<<29;assert(run(&m,1,1)!=0&&!m.q&&!m.w);
 m=fresh();m.v.per2^=1;assert(run(&m,1,1)!=0&&!m.q&&!m.w);
 m=fresh();m.v.bridge^=1;assert(run(&m,1,1)!=0&&!m.q&&!m.w);
 m=fresh();m.v.ports=1;assert(run(&m,1,1)!=0&&!m.q&&!m.w);
 printf("PASS R10 final boot reset gate %u groups (simulated callbacks)\n",groups);
}
