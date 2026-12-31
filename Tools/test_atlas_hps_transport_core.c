/* Independent policy oracle: fake protected backend, no device access. */
#include "atlas_hps_transport_core.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

struct fake {
    struct atlas_kio_snapshot snap;
    unsigned reads,writes,observes,revokes,trigger;
    int fail_read,fail_write,fail_observe;
    unsigned bad_reg,bad_round;
    __u32 bad_value;
};
static unsigned checks;
#define CHECK(x) do { ++checks; if(!(x)){fprintf(stderr,"FAIL %s:%d: %s\n",__FILE__,__LINE__,#x);return 1;} } while(0)
static int observe(void *p,struct atlas_kio_snapshot *out){
    struct fake *f=p;++f->observes;
    if(f->trigger&&f->observes==f->trigger)++f->snap.receipt.event;
    if(f->fail_observe)return -1;
    *out=f->snap;return 0;
}
static int read32(void *p,__u32 port,__u32 word,__u32 *out){
    struct fake *f=p;++f->reads;
    if(f->fail_read)return -1;
    *out=0x5a5a0000u|(port<<8)|word;
    if(port==ATLAS_KIO_AFSM){
        static const __u32 values[20]={0x4d534641u,3u,0x2032bu,1u,0,0,0,0,0,0,0,0,0,0,0,0,0,0,7u,15u};
        if(word<20)*out=values[word];
        if(word==f->bad_reg&&f->bad_round&&f->reads>=f->bad_round)*out=f->bad_value;
    }
    if(port==ATLAS_KIO_ATB2&&word==0)*out=0x41544232u;
    if(port==ATLAS_KIO_ATB2&&word==2)*out=0x41544f32u;
    return 0;
}
static int write32(void *p,__u32 port,__u32 word,__u32 value){
    struct fake *f=p;(void)port;(void)word;(void)value;++f->writes;
    return f->fail_write?-1:0;
}
static void revoke(void *p){++((struct fake *)p)->revokes;}
static struct atlas_kio_pins pins;
static void fixture(struct fake *f){
    memset(f,0,sizeof *f);memset(&pins,0,sizeof pins);
    f->snap.flags=ATLAS_KIO_REQUIRED|ATLAS_KIO_FRESH_RESET;
    f->snap.receipt.event=19;
    memset(f->snap.receipt.kernel_boot,1,16);memset(f->snap.receipt.bitstream,2,32);
    memset(f->snap.receipt.qsys_map,3,32);memset(f->snap.receipt.exclusive_session,4,16);
    memcpy(pins.kernel_boot,f->snap.receipt.kernel_boot,16);
    memcpy(pins.bitstream,f->snap.receipt.bitstream,32);
    memcpy(pins.qsys_map,f->snap.receipt.qsys_map,32);
}
static int init(struct atlas_kio_core *c,struct fake *f){
    const struct atlas_kio_backend b={f,observe,read32,write32,revoke};
    return atlas_kio_core_init(c,&pins,&b);
}
static int owner,other;
static int opened(struct atlas_kio_core *c,struct fake *f){fixture(f);return init(c,f)||atlas_kio_core_open(c,&owner);}
static struct atlas_kio_word word(__u32 port,__u32 reg){struct atlas_kio_word w={0};w.abi=ATLAS_KIO_ABI;w.port=port;w.word=reg;return w;}
static struct atlas_kio_receipt_request receipt(int fresh){struct atlas_kio_receipt_request r={0};r.abi=ATLAS_KIO_ABI;r.flags=fresh?ATLAS_KIO_REQUIRE_FRESH:0;return r;}
static int dispatch(struct atlas_kio_core *c,unsigned long op,void *buf,size_t sz){return atlas_kio_core_dispatch(c,&owner,op,buf,sz);}
static int in(unsigned w,unsigned lo,unsigned hi){return w>=lo&&w<=hi;}
/* Separate explicit register direction oracle, derived from HDL cases. */
static int legal(unsigned p,unsigned w,int write){
    if(p==ATLAS_KIO_ATB2)return write?(in(w,16,28)||in(w,33,36)):(in(w,0,15)||in(w,30,32));
    if(p==ATLAS_KIO_AFSM)return write?in(w,4,9):(in(w,0,3)||in(w,10,19));
    if(p==ATLAS_KIO_AFSB)return write?(in(w,8,19)||in(w,32,62)):(in(w,0,3)||in(w,20,30)||in(w,32,172));
    if(p==ATLAS_KIO_AFGE)return write?(in(w,8,14)||in(w,16,19)):(in(w,0,3)||in(w,20,27));
    if(p==ATLAS_KIO_ADW1)return write?(w==2||w==15):(w==0||w==1||in(w,3,14));
    return 0;
}
static int direction_matrix(void){
    struct atlas_kio_core c;struct fake f;CHECK(!opened(&c,&f));
    CHECK(f.writes==0&&f.reads==22&&f.observes==2);
    for(unsigned p=0;p<8;++p)for(unsigned w=0;w<300;++w)for(int write=0;write<2;++write){
        struct atlas_kio_word q=word(p,w);unsigned rd=f.reads,wr=f.writes,obs=f.observes;
        if(write)q.value=0x12345678u;
        int rc=dispatch(&c,write?ATLAS_KIO_WRITE:ATLAS_KIO_READ,&q,sizeof q);
        int allowed=legal(p,w,write);
        CHECK((rc==ATLAS_KIO_OK)==allowed);
        CHECK(f.reads==rd+(unsigned)(allowed&&!write)&&f.writes==wr+(unsigned)(allowed&&write));
        CHECK(f.observes==obs+(unsigned)(allowed?2:0));
        if(!allowed&&!write)CHECK(q.value==0);
    }
    CHECK(f.revokes==0);atlas_kio_core_close(&c,&owner);CHECK(f.revokes==1);
    CHECK(atlas_kio_core_open(&c,&owner)!=ATLAS_KIO_OK);atlas_kio_core_close(&c,&owner);CHECK(f.revokes==1);
    return 0;
}
static int qualification(void){
    struct atlas_kio_core c;struct fake f;
    for(unsigned i=0;i<8;++i){fixture(&f);CHECK(!init(&c,&f));
      if(i==0)f.snap.receipt.event=0;
      if(i==1)f.snap.receipt.kernel_boot[0]^=1;
      if(i==2)f.snap.receipt.bitstream[0]^=1;
      if(i==3)f.snap.receipt.qsys_map[0]^=1;
      if(i==4)memset(f.snap.receipt.exclusive_session,0,16);
      if(i==5)f.snap.flags&=~ATLAS_KIO_FRESH_RESET;
      if(i==6)f.snap.flags|=0x80000000u;
      if(i==7)f.fail_observe=1;
      CHECK(atlas_kio_core_open(&c,&owner)!=ATLAS_KIO_OK);CHECK(f.writes==0&&f.reads==0&&f.revokes==1);
      CHECK(atlas_kio_core_open(&c,&owner)!=ATLAS_KIO_OK&&f.revokes==1);
    }
    for(unsigned b=1;b&&b<=ATLAS_KIO_REQUIRED;b<<=1)if(b&ATLAS_KIO_REQUIRED){fixture(&f);CHECK(!init(&c,&f));f.snap.flags&=~b;
      CHECK(atlas_kio_core_open(&c,&owner)!=ATLAS_KIO_OK&&f.reads==0&&f.revokes==1);}
    const unsigned regs[]={0,1,2,3,10,11,17,18,19};
    for(unsigned i=0;i<sizeof regs/sizeof *regs;i++){fixture(&f);CHECK(!init(&c,&f));f.bad_reg=regs[i];f.bad_round=1;f.bad_value=0xfeedu;
      CHECK(atlas_kio_core_open(&c,&owner)!=ATLAS_KIO_OK&&f.writes==0&&f.revokes==1);}
    fixture(&f);CHECK(!init(&c,&f));f.bad_reg=19;f.bad_round=15;f.bad_value=8;
    CHECK(atlas_kio_core_open(&c,&owner)!=ATLAS_KIO_OK&&f.revokes==1);
    fixture(&f);CHECK(!init(&c,&f));f.trigger=2;
    CHECK(atlas_kio_core_open(&c,&owner)!=ATLAS_KIO_OK&&f.revokes==1);
    return 0;
}
static int session_and_shape(void){
    struct atlas_kio_core c;struct fake f;CHECK(!opened(&c,&f));unsigned n=f.observes,rd=f.reads,wr=f.writes;
    CHECK(atlas_kio_core_open(&c,&other)!=ATLAS_KIO_OK&&f.revokes==0);
    struct atlas_kio_word w=word(ATLAS_KIO_AFSB,1);
    CHECK(atlas_kio_core_dispatch(&c,&other,ATLAS_KIO_READ,&w,sizeof w)!=ATLAS_KIO_OK);
    atlas_kio_core_close(&c,&other);CHECK(f.revokes==0);
    w.abi=0;CHECK(dispatch(&c,ATLAS_KIO_READ,&w,sizeof w)!=ATLAS_KIO_OK);
    w=word(ATLAS_KIO_AFSB,1);w.reserved[2]=1;CHECK(dispatch(&c,ATLAS_KIO_READ,&w,sizeof w)!=ATLAS_KIO_OK);
    w=word(ATLAS_KIO_AFSB,1);w.value=1;CHECK(dispatch(&c,ATLAS_KIO_READ,&w,sizeof w)!=ATLAS_KIO_OK&&w.value==0);
    w=word(ATLAS_KIO_AFSB,1);CHECK(dispatch(&c,ATLAS_KIO_READ,&w,sizeof w-1)!=ATLAS_KIO_OK);
    CHECK(dispatch(&c,ATLAS_KIO_READ+0x100000,&w,sizeof w)!=ATLAS_KIO_OK);
    CHECK(dispatch(&c,ATLAS_KIO_READ,NULL,sizeof w)!=ATLAS_KIO_OK);
    struct atlas_kio_receipt_request r=receipt(1);r.receipt.event=99;
    CHECK(dispatch(&c,ATLAS_KIO_RECEIPT,&r,sizeof r)!=ATLAS_KIO_OK&&r.receipt.event==0);
    r=receipt(1);r.reserved[1]=1;CHECK(dispatch(&c,ATLAS_KIO_RECEIPT,&r,sizeof r)!=ATLAS_KIO_OK&&r.receipt.event==0);
    CHECK(f.observes==n&&f.reads==rd&&f.writes==wr&&f.revokes==0);
    r=receipt(1);CHECK(!dispatch(&c,ATLAS_KIO_RECEIPT,&r,sizeof r)&&r.receipt.event==19&&!memcmp(&r.receipt,&f.snap.receipt,sizeof r.receipt));
    f.snap.flags&=~ATLAS_KIO_FRESH_RESET;r=receipt(1);CHECK(dispatch(&c,ATLAS_KIO_RECEIPT,&r,sizeof r)!=ATLAS_KIO_OK&&r.receipt.event==0&&f.revokes==0);
    r=receipt(0);CHECK(!dispatch(&c,ATLAS_KIO_RECEIPT,&r,sizeof r)&&r.receipt.event==19);
    f.snap.flags|=ATLAS_KIO_FRESH_RESET;r=receipt(0);CHECK(dispatch(&c,ATLAS_KIO_RECEIPT,&r,sizeof r)!=ATLAS_KIO_OK&&r.receipt.event==0&&f.revokes==1);
    r=receipt(0);CHECK(dispatch(&c,ATLAS_KIO_RECEIPT,&r,sizeof r)!=ATLAS_KIO_OK&&f.revokes==1);
    return 0;
}
static int lost_operations(void){
    struct atlas_kio_core c;struct fake f;
    for(unsigned i=0;i<8;i++){CHECK(!opened(&c,&f));unsigned rd=f.reads,wr=f.writes;
        if(i==0)f.fail_read=1;
        if(i==1)f.fail_write=1;
        if(i==2)f.trigger=f.observes+2;
        if(i==3)f.snap.receipt.exclusive_session[0]^=1;
        if(i==4)f.snap.receipt.bitstream[0]^=1;
        if(i==5)f.snap.flags&=~ATLAS_KIO_BRIDGE_LIVE;
        if(i==6)f.fail_observe=1;
        if(i==7)f.trigger=f.observes+1;
        int write=i==1||i==2;
        struct atlas_kio_word w=word(ATLAS_KIO_AFSB,write?16:1);
        CHECK(dispatch(&c,write?ATLAS_KIO_WRITE:ATLAS_KIO_READ,&w,sizeof w)!=ATLAS_KIO_OK);
        CHECK(f.revokes==1&&f.reads==rd+(i==0)&&f.writes==wr+(i==1||i==2));
        if(!write)CHECK(w.value==0);
        f.fail_read=f.fail_write=f.fail_observe=0;f.trigger=0;
        w=word(ATLAS_KIO_AFSB,16);CHECK(dispatch(&c,ATLAS_KIO_WRITE,&w,sizeof w)!=ATLAS_KIO_OK);
        CHECK(f.revokes==1&&f.writes==wr+(i==1||i==2));
        atlas_kio_core_close(&c,&owner);CHECK(f.revokes==1);
    }
    CHECK(!opened(&c,&f));struct atlas_kio_word w=word(ATLAS_KIO_AFSM,9);w.value=0x101;
    CHECK(!dispatch(&c,ATLAS_KIO_WRITE,&w,sizeof w)&&f.writes==1);
    atlas_kio_core_reply_lost(&c,&owner);CHECK(f.revokes==1);
    CHECK(dispatch(&c,ATLAS_KIO_WRITE,&w,sizeof w)!=ATLAS_KIO_OK&&f.writes==1);
    CHECK(!opened(&c,&f));struct atlas_kio_control ctl={ATLAS_KIO_ABI,{0}};
    CHECK(!dispatch(&c,ATLAS_KIO_REVOKE,&ctl,sizeof ctl)&&f.revokes==1);
    CHECK(dispatch(&c,ATLAS_KIO_REVOKE,&ctl,sizeof ctl)!=ATLAS_KIO_OK&&f.revokes==1);
    return 0;
}
struct user_copy {unsigned copied_in,copied_out;int fail_in,fail_out;unsigned char bytes[128];};
static int copy_in(void *p,void *dst,size_t n){struct user_copy *u=p;++u->copied_in;if(u->fail_in)return -1;memcpy(dst,u->bytes,n);return 0;}
static int copy_out(void *p,const void *src,size_t n){struct user_copy *u=p;++u->copied_out;if(u->fail_out)return -1;memcpy(u->bytes,src,n);return 0;}
static int user_copy_tests(void){
    struct atlas_kio_core c;struct fake f;CHECK(!opened(&c,&f));
    struct user_copy u={0};struct atlas_kio_copy copy={&u,copy_in,copy_out};
    struct atlas_kio_word w=word(ATLAS_KIO_AFSB,1);memcpy(u.bytes,&w,sizeof w);
    unsigned rd=f.reads,wr=f.writes,obs=f.observes;
    CHECK(atlas_kio_core_user_call(&c,&other,1,ATLAS_KIO_READ,&copy)==ATLAS_KIO_DENIED);
    CHECK(atlas_kio_core_user_call(&c,&owner,1,0xdead,&copy)==ATLAS_KIO_NOTTY);
    CHECK(u.copied_in==0&&u.copied_out==0&&f.reads==rd&&f.writes==wr&&f.observes==obs);
    u.fail_in=1;CHECK(atlas_kio_core_user_call(&c,&owner,1,ATLAS_KIO_READ,&copy)==ATLAS_KIO_USER_FAULT);
    CHECK(u.copied_in==1&&u.copied_out==0&&f.reads==rd&&f.observes==obs&&f.revokes==0);
    u.fail_in=0;CHECK(!atlas_kio_core_user_call(&c,&owner,1,ATLAS_KIO_READ,&copy));
    memcpy(&w,u.bytes,sizeof w);CHECK(w.value==(0x5a5a0000u|(ATLAS_KIO_AFSB<<8)|1));
    CHECK(u.copied_out==1&&f.reads==rd+1&&f.revokes==0);
    w=word(ATLAS_KIO_AFSB,16);w.value=0x474f2121;memcpy(u.bytes,&w,sizeof w);
    CHECK(!atlas_kio_core_user_call(&c,&owner,1,ATLAS_KIO_WRITE,&copy));CHECK(f.writes==wr+1&&u.copied_out==1);
    w=word(ATLAS_KIO_AFSB,32);memcpy(u.bytes,&w,sizeof w);u.fail_out=1;
    CHECK(atlas_kio_core_user_call(&c,&owner,1,ATLAS_KIO_READ,&copy)==ATLAS_KIO_USER_FAULT);
    CHECK(f.reads==rd+2&&u.copied_out==2&&f.revokes==1);
    CHECK(atlas_kio_core_user_call(&c,&owner,1,ATLAS_KIO_READ,&copy)==ATLAS_KIO_DENIED&&f.reads==rd+2);
    atlas_kio_core_shutdown(&c);CHECK(f.revokes==1);
    CHECK(!opened(&c,&f));u.copied_in=u.copied_out=0;u.fail_out=0;
    CHECK(atlas_kio_core_user_call(&c,&owner,0,ATLAS_KIO_READ,&copy)==ATLAS_KIO_DENIED);
    CHECK(f.revokes==1&&u.copied_in==0&&u.copied_out==0);
    CHECK(atlas_kio_core_user_call(&c,&owner,1,ATLAS_KIO_READ,&copy)==ATLAS_KIO_DENIED&&f.revokes==1);
    fixture(&f);CHECK(!init(&c,&f));atlas_kio_core_shutdown(&c);CHECK(f.revokes==1);
    CHECK(atlas_kio_core_open(&c,&owner)!=ATLAS_KIO_OK&&f.reads==0);
    return 0;
}
int main(void){
    CHECK(sizeof(struct atlas_kio_word)==32);CHECK(sizeof(struct atlas_kio_receipt)==104);
    CHECK(sizeof(struct atlas_kio_receipt_request)==128);CHECK(sizeof(struct atlas_kio_control)==16);
    if(direction_matrix()||qualification()||session_and_shape()||lost_operations()||user_copy_tests())return 1;
    printf("PASS protected transport policy %u checks, 4800 register-direction cases\n",checks);return 0;
}
