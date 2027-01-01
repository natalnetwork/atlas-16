/* Pure R8 window acquisition/rollback tests, no actual device mapping. */
#include "atlas_hps_r8_window_lease.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
struct fixture {
 unsigned calls,fail,eligible,eligible_calls,eligible_fail,reserved,mapped,unmaps,releases;
 unsigned reserve_stack[5],map_stack[5];
};
static int eligible(void *v){struct fixture *f=v; return f->eligible&&++f->eligible_calls!=f->eligible_fail?0:-1;}
static int reserve(void *v,const struct atlas_kio_resource *r,void **handle){
 struct fixture *f=v;*handle=0;
 if(++f->calls==f->fail)return -1;
 assert(r->port>=1&&r->port<=5&&f->reserved<5);
 f->reserve_stack[f->reserved++]=r->port;*handle=&f->reserve_stack[f->reserved-1];return 0;
}
static int map(void *v,const struct atlas_kio_resource *r,void **handle){
 struct fixture *f=v;*handle=0;
 if(++f->calls==f->fail)return -1;
 assert(f->reserved==f->mapped+1&&f->reserve_stack[f->reserved-1]==r->port);
 f->map_stack[f->mapped++]=r->port;*handle=&f->map_stack[f->mapped-1];return 0;
}
static void unmap(void *v,const struct atlas_kio_resource *r,void *ptr){
 struct fixture *f=v;assert(f->mapped&&f->map_stack[f->mapped-1]==r->port&&ptr==&f->map_stack[f->mapped-1]);
 f->mapped--;f->unmaps++;
}
static void release(void *v,const struct atlas_kio_resource *r,void *ptr){
 struct fixture *f=v;assert(f->reserved&&f->reserve_stack[f->reserved-1]==r->port&&ptr==&f->reserve_stack[f->reserved-1]);
 assert(f->reserved==f->mapped+1);f->reserved--;f->releases++;
}
static const struct atlas_kio_resource windows[]={
 {5,0xff240900,128},{2,0xff240880,128},{1,0xff240000,256},{4,0xff240800,128},{3,0xff240400,1024}};
int main(void){
 struct atlas_r8_window_lease l;struct fixture f;
 struct atlas_r8_window_ops o={&f,eligible,reserve,map,unmap,release};
 for(unsigned i=1;i<=10;i++){
  memset(&l,0,sizeof l);memset(&f,0,sizeof f);f.eligible=1;f.fail=i;
  assert(atlas_r8_window_open(&l,windows,5,&o)!=0);
  assert(f.calls==i&&!f.reserved&&!f.mapped&&!l.live);
  assert(f.releases==i/2&&f.unmaps==(i-1)/2);
 }
 memset(&l,0,sizeof l);memset(&f,0,sizeof f);f.eligible=1;
 assert(!atlas_r8_window_open(&l,windows,5,&o)&&f.calls==10&&l.live);
 for(unsigned i=1;i<=5;i++)assert(l.slots[i-1].resource.port==i);
 assert(atlas_r8_window_open(&l,windows,5,&o)!=0&&f.calls==10);
 f.eligible=0;assert(atlas_r8_window_close(&l)!=0&&f.mapped==5&&f.reserved==5);
 f.eligible=1;assert(!atlas_r8_window_close(&l)&&!f.mapped&&!f.reserved&&f.unmaps==5&&f.releases==5);
 assert(atlas_r8_window_close(&l)!=0&&atlas_r8_window_open(&l,windows,5,&o)!=0);
 memset(&l,0,sizeof l);memset(&f,0,sizeof f);f.eligible=1;
 struct atlas_kio_resource bad[5];memcpy(bad,windows,sizeof bad);bad[0].span=64;
 assert(atlas_r8_window_open(&l,bad,5,&o)!=0&&!f.calls);
 bad[0]=bad[1];assert(atlas_r8_window_open(&l,bad,5,&o)!=0&&!f.calls);
 assert(atlas_r8_window_open(&l,windows,4,&o)!=0&&!f.calls);
 for(unsigned i=1;i<=2;i++){
  memset(&l,0,sizeof l);memset(&f,0,sizeof f);f.eligible=1;f.eligible_fail=i;
  assert(atlas_r8_window_open(&l,windows,5,&o)!=0&&!l.live&&!f.reserved&&!f.mapped);
  assert(f.calls==(i==1?0:10));assert(f.unmaps==(i==1?0:5)&&f.releases==f.unmaps);
 }
 puts("PASS exact five-window acquisition, ten rollback points, two eligibility failures, bounded ordered lease");
}
