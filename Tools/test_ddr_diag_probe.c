#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include "../Software/tools/atlas_ddr_diag_host.h"
static unsigned checks;
#define CHECK(x) do{++checks;if(!(x)){fprintf(stderr,"FAIL %d: %s\n",__LINE__,#x);exit(1);}}while(0)
typedef struct {uint32_t id,abi,profile,status,base;unsigned reads,writes,fail_read,unstable;} fixture;
static int rd(void *ctx,unsigned a,uint32_t *v){
 fixture *f=ctx;
 ++f->reads;if(f->fail_read==f->reads)return -1;
 switch(a){case 31:*v=f->id;break;case 30:*v=f->abi;break;case 0:*v=f->profile;break;case 1:*v=f->status;if(f->unstable&&f->reads>=6)*v^=1u<<16;break;case 11:*v=f->base;break;default:CHECK(0);}
 return 0;
}
static int wr(void *ctx,unsigned a,uint32_t v){(void)a;(void)v;fixture *f=ctx;f->writes++;return -1;}
static fixture fresh(void){return(fixture){0x41543136,0x10000,0x44445231,0xd3260000,0,0,0,0,0};}
int main(void){
 fixture f=fresh();atlas_sector_bus b={&f,rd,wr};atlas_ddr_probe_result p;
 CHECK(atlas_ddr_diag_probe(b,&p)==ATLAS_DDR_OK&&p.status==0xd3260000&&p.line_base==0&&f.writes==0);
 f=fresh();f.id=0;CHECK(atlas_ddr_diag_probe(b,&p)==ATLAS_DDR_ABI_MISMATCH&&f.writes==0);
 f=fresh();f.abi=2;CHECK(atlas_ddr_diag_probe(b,&p)==ATLAS_DDR_ABI_MISMATCH&&f.writes==0);
 f=fresh();f.profile=0x41544431;CHECK(atlas_ddr_diag_probe(b,&p)==ATLAS_DDR_ABI_MISMATCH&&f.writes==0);
 f=fresh();f.status|=1u<<16;CHECK(atlas_ddr_diag_probe(b,&p)==ATLAS_DDR_BUSY&&f.writes==0);
 f=fresh();f.base=1;CHECK(atlas_ddr_diag_probe(b,&p)==ATLAS_DDR_BUSY&&f.writes==0);
 f=fresh();f.status|=1u<<20;CHECK(atlas_ddr_diag_probe(b,&p)==ATLAS_DDR_BUSY&&f.writes==0);
 f=fresh();f.status|=1u<<23;CHECK(atlas_ddr_diag_probe(b,&p)==ATLAS_DDR_BUSY&&f.writes==0);
 f=fresh();f.unstable=1;CHECK(atlas_ddr_diag_probe(b,&p)==ATLAS_DDR_BUSY&&f.writes==0);
 f=fresh();f.fail_read=5;CHECK(atlas_ddr_diag_probe(b,&p)==ATLAS_DDR_LINK_ERROR&&f.writes==0);
 f=fresh();b.write=NULL;CHECK(atlas_ddr_diag_probe(b,&p)==ATLAS_DDR_OK&&f.writes==0);
 printf("PASS read-only DDR identity/closed-state probe %u checks\n",checks);return 0;
}
