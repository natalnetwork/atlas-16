/* Portable client and actual protected policy core composition, no MMIO. */
#include "atlas_hps_device_client.h"
#include "atlas_hps_transport_core.h"
#include <stdio.h>
#include <string.h>
struct fake {
 struct atlas_kio_core core;struct atlas_kio_snapshot snap;
 unsigned rd,wr,obs,revoke,invokes,revokes_sent;int token;
 int fail_io,corrupt_read,corrupt_receipt,change_receipt,lose_reply;
};
static unsigned checks;
#define CHECK(x) do{++checks;if(!(x)){fprintf(stderr,"FAIL %s:%d: %s\n",__FILE__,__LINE__,#x);return 1;}}while(0)
static int obs(void *x,struct atlas_kio_snapshot *o){struct fake *f=x;++f->obs;*o=f->snap;return 0;}
static int rd(void *x,__u32 p,__u32 w,__u32 *o){struct fake *f=x;++f->rd;
 if(f->fail_io)return -1;
 *o=0x5a000000u|(p<<8)|w;
 if(p==ATLAS_KIO_AFSM){static const __u32 a[20]={0x4d534641,3,0x2032b,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,7,15};if(w<20)*o=a[w];}
 if(p==ATLAS_KIO_ATB2&&w==0)*o=0x41544232;
 if(p==ATLAS_KIO_ATB2&&w==2)*o=0x41544f32;
 return 0;
}
static int wr(void *x,__u32 p,__u32 w,__u32 v){struct fake *f=x;(void)p;(void)w;(void)v;++f->wr;return f->fail_io?-1:0;}
static void rev(void *x){++((struct fake *)x)->revoke;}
static int invoke(void *x,unsigned long cmd,void *buf,size_t sz){struct fake *f=x;++f->invokes;
 if(cmd==ATLAS_KIO_REVOKE)++f->revokes_sent;
 int rc=atlas_kio_core_dispatch(&f->core,&f->token,cmd,buf,sz);
 if(!rc&&cmd==ATLAS_KIO_READ&&f->corrupt_read)((struct atlas_kio_word *)buf)->word^=1;
 if(!rc&&cmd==ATLAS_KIO_RECEIPT){struct atlas_kio_receipt_request *r=buf;if(f->corrupt_receipt)r->reserved[0]=1;if(f->change_receipt)r->receipt.exclusive_session[0]^=1;}
 if(!rc&&f->lose_reply&&cmd==ATLAS_KIO_WRITE){atlas_kio_core_reply_lost(&f->core,&f->token);return -1;}
 return rc? -1:0;
}
static struct atlas_kio_expected pins;
static int fixture(struct fake *f){
 memset(f,0,sizeof *f);memset(&pins,0,sizeof pins);
 f->snap.flags=ATLAS_KIO_REQUIRED|ATLAS_KIO_FRESH_RESET;f->snap.receipt.event=7;
 memset(f->snap.receipt.kernel_boot,1,16);memset(f->snap.receipt.bitstream,2,32);memset(f->snap.receipt.qsys_map,3,32);memset(f->snap.receipt.exclusive_session,4,16);
 memcpy(pins.kernel_boot,f->snap.receipt.kernel_boot,16);memcpy(pins.bitstream,f->snap.receipt.bitstream,32);memcpy(pins.qsys_map,f->snap.receipt.qsys_map,32);
 struct atlas_kio_pins k;memcpy(&k,&pins,sizeof k);struct atlas_kio_backend b={f,obs,rd,wr,rev};
 return atlas_kio_core_init(&f->core,&k,&b)||atlas_kio_core_open(&f->core,&f->token);
}
static unsigned live_calls,code_calls;
static int live(void *p,const atlas_fwr_ingress *g,const atlas_fwr_receipt *r){++live_calls;return p&&g&&r&&g->owner==8;}
static int code(void *p,const uint8_t r[32],const uint8_t w[32]){++code_calls;return p&&r&&w&&r[0]==1&&w[0]==2;}
static int valid(void){
 struct fake f;CHECK(!fixture(&f));atlas_kio_client *c=NULL;CHECK(!atlas_kio_client_create(invoke,&f,&pins,&c)&&c);
 atlas_board_platform_io platform;atlas_file_admin_io admin;atlas_file_hps_io a,b;atlas_doc_witness_io w;
 CHECK(!atlas_kio_client_platform_io(c,&platform)&&!atlas_kio_client_admin_io(c,&admin));
 CHECK(!atlas_kio_client_file_io(c,ATLAS_KIO_AFSB,&f,live,&a));
 CHECK(!atlas_kio_client_file_io(c,ATLAS_KIO_AFGE,&f,live,&b));
 CHECK(!atlas_kio_client_document_io(c,&f,code,&w));
 atlas_file_hps_io spare;CHECK(atlas_kio_client_file_io(c,ATLAS_KIO_AFSB,&f,live,&spare)!=0);
 CHECK(atlas_kio_client_file_io(c,ATLAS_KIO_ATB2,&f,live,&spare)!=0);
 uint32_t v=0;CHECK(!admin.read32(admin.context,0,&v)&&v==0x4d534641);
 CHECK(!a.read32(a.context,1,&v)&&v==(0x5a000000u|(ATLAS_KIO_AFSB<<8)|1));
 CHECK(!b.read32(b.context,1,&v)&&v==(0x5a000000u|(ATLAS_KIO_AFGE<<8)|1));
 CHECK(!w.read32(w.context,1,&v)&&v==(0x5a000000u|(ATLAS_KIO_ADW1<<8)|1));
 CHECK(!w.write32(w.context,2,123));CHECK(!a.write32(a.context,16,0x474f2121));CHECK(!b.write32(b.context,18,1));
 CHECK(f.wr==3);atlas_fwr_ingress g={1,1,8};atlas_fwr_receipt r={0};
 CHECK(a.live(a.context,&g,&r)==1&&b.live(b.context,&g,&r)==1&&live_calls==2);
 g.owner=9;CHECK(!a.live(a.context,&g,&r));uint8_t rom[32]={1},writer[32]={2};CHECK(w.code_live(w.context,rom,writer)==1);
 atlas_board_reset_receipt br={0};CHECK(!platform.observe(platform.context,1,&br)&&br.event==7&&br.exclusive_session[0]==4);
 f.snap.flags&=~ATLAS_KIO_FRESH_RESET;CHECK(!platform.observe(platform.context,0,&br)&&br.event==7);
 platform.revoke(platform.context);CHECK(f.revoke==1&&f.revokes_sent==1);
 g.owner=8;unsigned lc=live_calls,cc=code_calls;
 CHECK(a.live(a.context,&g,&r)==0&&w.code_live(w.context,rom,writer)==0&&live_calls==lc&&code_calls==cc);
 CHECK(admin.read32(admin.context,0,&v)!=0&&v==0&&!f.fail_io);
 CHECK(platform.observe(platform.context,0,&br)!=0&&!br.event);
 admin.emergency(admin.context);atlas_kio_client_destroy(c);CHECK(f.revoke==1&&f.revokes_sent==1);
 return 0;
}
static int failures(void){
 struct fake f;atlas_kio_client *c=NULL;
 for(int i=0;i<6;i++){
  CHECK(!fixture(&f));
  if(i==0)pins.bitstream[0]^=1;
  if(i==1)pins.qsys_map[0]^=1;
  if(i==2)pins.kernel_boot[0]^=1;
  if(i==3)f.corrupt_receipt=1;
  if(i==4)f.snap.receipt.event=0;
  if(i==5)f.snap.flags&=~ATLAS_KIO_FRESH_RESET;
  CHECK(atlas_kio_client_create(invoke,&f,&pins,&c)!=0&&!c&&f.wr==0&&f.revokes_sent==1&&f.revoke==1);
 }
 for(int i=0;i<5;i++){
  CHECK(!fixture(&f));CHECK(!atlas_kio_client_create(invoke,&f,&pins,&c));unsigned writes=f.wr,inv=f.invokes;
  if(i==0)f.fail_io=1;
  if(i==1)f.corrupt_read=1;
  if(i==2)f.lose_reply=1;
  if(i==3)f.change_receipt=1;
  if(i==4)f.corrupt_receipt=1;
  uint32_t v=0xffffffffu;atlas_board_platform_io p;CHECK(!atlas_kio_client_platform_io(c,&p));atlas_board_reset_receipt r={0};
  if(i<=1)CHECK(atlas_kio_client_read32(c,ATLAS_KIO_AFSM,0,&v)!=0&&v==0);
  else if(i==2)CHECK(atlas_kio_client_write32(c,ATLAS_KIO_AFSM,9,0x101)!=0&&f.wr==writes+1);
  else CHECK(p.observe(p.context,1,&r)!=0&&r.event==0);
  CHECK(f.revokes_sent==1&&f.revoke==1&&f.invokes==inv+2);
  CHECK(atlas_kio_client_write32(c,ATLAS_KIO_AFSM,9,0x101)!=0&&f.wr==writes+(i==2)&&f.invokes==inv+2);
  atlas_kio_client_destroy(c);c=NULL;CHECK(f.revokes_sent==1);
 }
 CHECK(!fixture(&f));CHECK(!atlas_kio_client_create(invoke,&f,&pins,&c));atlas_kio_client_destroy(c);
 CHECK(f.revokes_sent==1&&f.revoke==1);
 int bad_fd=-1;uint32_t x=0;
 CHECK(atlas_kio_fd_invoke(&bad_fd,ATLAS_KIO_READ,&x,sizeof x)!=0);
 return 0;
}
int main(void){if(valid()||failures())return 1;printf("PASS protected device client %u checks, real policy dispatcher, no actual device\n",checks);return 0;}
