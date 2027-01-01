/* Portable test of GP challenge policy; no real MMIO or device action. */
#include "atlas_hps_gp_observer.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
struct fixture { __u32 gpo,gpi; unsigned safe,write,read,pause,wrong; int mode; };
static int safe(void *p){struct fixture *f=p;return ++f->safe!=f->wrong;}
static int rd_out(void *p,__u32 *v){struct fixture *f=p;*v=f->gpo;return f->mode==8?-1:0;}
static int rd_in(void *p,__u32 *v){struct fixture *f=p;f->read++;*v=f->gpi;if(f->mode==3&&f->write&&f->read%2==0)*v^=1;return f->mode==9?-1:0;}
static int wr(void *p,__u32 v){struct fixture *f=p;assert(v<=1);assert(v==(f->gpo^1u));f->gpo=v;f->write++;if(f->mode==4)return -1;return 0;}
static int pause_cb(void *p){struct fixture *f=p;f->pause++;if(f->mode==5)return -1;if(f->mode!=1&&f->mode!=7)f->gpi=(f->mode==2?0x59000000u:0xa9000000u)|(f->gpo<<23)|((__u32)f->write<<3);return 0;}
static struct atlas_gp_ops ops(struct fixture *f){return (struct atlas_gp_ops){f,safe,rd_out,rd_in,wr,pause_cb};}
static int call(struct fixture *f,struct atlas_gp_result *r){struct atlas_gp_ops o=ops(f);return atlas_gp_observe(&o,r);}
int main(void){unsigned c=0;struct atlas_gp_result r;struct fixture f={0};assert(call(&f,&r)==0&&r.samples==3&&f.write==3&&r.flags[0]==8&&r.flags[1]==16&&r.flags[2]==24);c++;
 for(int mode=1;mode<=9;mode++){if(mode==6)continue;memset(&f,0,sizeof f);f.mode=mode;assert(call(&f,&r)!=0);assert(!r.samples&&!r.flags[0]&&!r.flags[1]&&!r.flags[2]);assert(f.write<=3&&f.pause<=3*(ATLAS_GP_MAX_POLLS+1));c++;}
 memset(&f,0,sizeof f);f.gpi=0xa9800000;assert(call(&f,&r)!=0&&f.write==0);c++;
 memset(&f,0,sizeof f);f.gpo=1;assert(call(&f,&r)!=0&&f.write==0);c++;
 for(unsigned fail=1;fail<50;fail++){memset(&f,0,sizeof f);f.wrong=fail;int rc=call(&f,&r);if(f.safe>=fail){assert(rc!=0&&!r.samples);}else assert(rc==0);c++;}
 assert(atlas_gp_observe(0,&r)!=0&&!r.samples);c++;printf("PASS %u GP policy checks; bounded refusals, no authority\n",c);}
