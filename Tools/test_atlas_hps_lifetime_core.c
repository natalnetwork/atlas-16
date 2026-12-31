#include "atlas_hps_lifetime_core.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned checks;
#define CHECK(x) do { ++checks; if(!(x)){fprintf(stderr,"FAIL line %d: %s\n",__LINE__,#x);exit(1);} } while(0)
struct fake {
    struct atlas_lifetime_evidence e;
    unsigned samples,reads,writes,revokes;
    int fail_sample,fail_io,change_second;
};
static int sample(void *p,struct atlas_lifetime_evidence *e) {
    struct fake *f=p; ++f->samples; *e=f->e;
    if(f->change_second && f->samples%2==0)e->flags^=ALW_CONTINUOUS;
    return f->fail_sample;
}
static int read32(void *p,__u32 port,__u32 word,__u32 *v) {
    struct fake *f=p; ++f->reads; *v=0;
    if(port==ATLAS_KIO_AFSM) switch(word) {
        case 0:*v=0x4d534641u;break;case 1:*v=3;break;
        case 2:*v=0x2032bu;break;case 3:*v=1;break;
        case 18:*v=7;break;case 19:*v=15;break;
    }
    if(port==ATLAS_KIO_ATB2){if(!word)*v=0x41544232u;if(word==2)*v=0x41544f32u;}
    return f->fail_io;
}
static int write32(void *p,__u32 port,__u32 word,__u32 value) {
    struct fake *f=p;(void)port;(void)word;(void)value;++f->writes;return f->fail_io;
}
static void revoke(void *p) {++((struct fake *)p)->revokes;}
static __u8 boot[16]={1},image[32]={2},map[32]={3},session[16]={4};
static void set(struct fake *f,__u32 flags) {
    memset(&f->e,0,sizeof f->e);f->e.flags=flags;
    memcpy(f->e.bitstream,image,32);memcpy(f->e.qsys_map,map,32);
}
static struct atlas_lifetime_ticket claim(struct atlas_lifetime_core *a,struct fake *f) {
    struct atlas_lifetime_provider p={f,sample,read32,write32,revoke};
    struct atlas_lifetime_ticket t={0};CHECK(atlas_lifetime_claim(a,&p,image,map,session,&t)==0);
    CHECK(t.owner==f&&t.event>0);return t;
}
static void ready(struct atlas_lifetime_core *a,struct fake *f,const struct atlas_lifetime_ticket *t) {
    set(f,ALW_RESET);CHECK(!atlas_lifetime_step(a,t,AL_ASSERTED));
    set(f,ALW_CONFIG);CHECK(!atlas_lifetime_step(a,t,AL_CONFIGURED));
    set(f,ALW_LIVE|ALW_VIRGIN);CHECK(!atlas_lifetime_step(a,t,AL_LIVE));
}
static void done(struct atlas_lifetime_core *a,struct fake *f,const struct atlas_lifetime_ticket *t) {
    atlas_lifetime_fence(a,t);
    set(f,ALW_WITHDRAW);CHECK(!atlas_lifetime_retire(a,t));
}
struct chain {struct atlas_lifetime_core *a;struct atlas_lifetime_ticket t;};
static int chain_obs(void *p,struct atlas_kio_snapshot *s) {
    struct chain *c=p;return atlas_lifetime_observe(c->a,&c->t,s);
}
static int chain_read(void *p,__u32 port,__u32 word,__u32 *v) {
    struct chain *c=p;return atlas_lifetime_read(c->a,&c->t,port,word,v);
}
static int chain_write(void *p,__u32 port,__u32 word,__u32 v) {
    struct chain *c=p;return atlas_lifetime_write(c->a,&c->t,port,word,v);
}
static void chain_fence(void *p){struct chain *c=p;atlas_lifetime_fence(c->a,&c->t);}
static void integration(void) {
    struct atlas_lifetime_core a={0};struct fake f={0},other={0};
    struct atlas_kio_pins pins;struct atlas_kio_snapshot s;
    struct atlas_lifetime_ticket bad={0};struct atlas_lifetime_provider p={&other,sample,read32,write32,revoke};
    CHECK(!atlas_lifetime_init(&a,boot));struct atlas_lifetime_ticket t=claim(&a,&f);
    CHECK(t.event==1);
    CHECK(atlas_lifetime_claim(&a,&p,image,map,session,&bad)!=0&&bad.event==0);
    CHECK(atlas_lifetime_bind(&a,&t,&pins)!=0);
    CHECK(atlas_lifetime_observe(&a,&t,&s)!=0);
    __u32 v=123;CHECK(atlas_lifetime_read(&a,&t,2,0,&v)!=0&&v==0&&f.reads==0);
    CHECK(atlas_lifetime_write(&a,&t,2,4,0)!=0&&f.writes==0);
    ready(&a,&f,&t);
    CHECK(atlas_lifetime_observe(&a,&t,&s)!=0);
    CHECK(!atlas_lifetime_bind(&a,&t,&pins));
    CHECK(atlas_lifetime_detach(&a,&t)!=0);
    CHECK(!memcmp(pins.kernel_boot,boot,16)&&!memcmp(pins.bitstream,image,32)&&!memcmp(pins.qsys_map,map,32));
    struct atlas_kio_pins dup;CHECK(atlas_lifetime_bind(&a,&t,&dup)!=0);
    CHECK(!atlas_lifetime_observe(&a,&t,&s));CHECK(s.flags==(ATLAS_KIO_REQUIRED|ATLAS_KIO_FRESH_RESET));
    CHECK(s.receipt.event==1&&!memcmp(s.receipt.exclusive_session,session,16)&&!memcmp(s.receipt.kernel_boot,boot,16));
    struct chain c={&a,t};struct atlas_kio_backend b={&c,chain_obs,chain_read,chain_write,chain_fence};
    struct atlas_kio_core transport;int token;
    CHECK(!atlas_kio_core_init(&transport,&pins,&b));CHECK(!atlas_kio_core_open(&transport,&token));
    CHECK(f.reads==22);
    struct atlas_kio_word w={ATLAS_KIO_ABI,ATLAS_KIO_AFSM,4,42,{0}};
    CHECK(!atlas_kio_core_dispatch(&transport,&token,ATLAS_KIO_WRITE,&w,sizeof w)&&f.writes==1);
    set(&f,ALW_LIVE);CHECK(!atlas_lifetime_observe(&a,&t,&s)&&s.flags==ATLAS_KIO_REQUIRED);
    set(&f,ALW_LIVE|ALW_VIRGIN);CHECK(atlas_lifetime_observe(&a,&t,&s)!=0&&f.revokes==1);
    CHECK(!s.receipt.event&&!s.flags);
    CHECK(atlas_kio_core_dispatch(&transport,&token,ATLAS_KIO_WRITE,&w,sizeof w)!=0&&f.writes==1);
    atlas_kio_core_close(&transport,&token);atlas_lifetime_fence(&a,&t);CHECK(f.revokes==1);
    CHECK(atlas_lifetime_retire(&a,&t)!=0);
    set(&f,ALW_WITHDRAW);CHECK(atlas_lifetime_retire(&a,&t)!=0);
    CHECK(!atlas_lifetime_detach(&a,&t));
    f.e.flags^=ALW_DRAINED;CHECK(atlas_lifetime_retire(&a,&t)!=0);
    f.e.flags^=ALW_DRAINED;f.e.qsys_map[0]^=1;CHECK(atlas_lifetime_retire(&a,&t)!=0);
    set(&f,ALW_WITHDRAW);CHECK(!atlas_lifetime_retire(&a,&t));
    CHECK(atlas_lifetime_init(&a,boot)!=0);
    session[0]=5;struct atlas_lifetime_ticket t2=claim(&a,&f);CHECK(t2.event==2);
    CHECK(atlas_lifetime_read(&a,&t,2,0,&v)!=0&&v==0);
    CHECK(atlas_lifetime_write(&a,&t,2,4,0)!=0);
    atlas_lifetime_fence(&a,&t);CHECK(f.revokes==1);
    CHECK(atlas_lifetime_step(&a,&t,AL_ASSERTED)!=0);
    ready(&a,&f,&t2);CHECK(!atlas_lifetime_bind(&a,&t2,&pins));
    struct atlas_lifetime_ticket foreign=t2;foreign.owner=&other;
    CHECK(atlas_lifetime_observe(&a,&foreign,&s)!=0);
    atlas_lifetime_fence(&a,&foreign);CHECK(f.revokes==1);
    CHECK(!atlas_lifetime_observe(&a,&t2,&s)&&s.receipt.event==2&&!memcmp(s.receipt.exclusive_session,session,16));
    f.fail_io=1;CHECK(atlas_lifetime_write(&a,&t2,2,4,0)!=0&&f.writes==2&&f.revokes==2);
    CHECK(atlas_lifetime_write(&a,&t2,2,4,0)!=0&&f.writes==2);
    CHECK(!atlas_lifetime_detach(&a,&t2));done(&a,&f,&t2);CHECK(f.revokes==2);
    session[0]=4;
}
static void phase_failures(void) {
    /* All missing and all extra flag cases at every stage; configured
     * digest is not trusted before a successful observed reset. */
    const enum atlas_lifetime_phase stages[]={AL_ASSERTED,AL_CONFIGURED,AL_LIVE};
    const __u32 expected[]={ALW_RESET,ALW_CONFIG,ALW_LIVE|ALW_VIRGIN};
    for(size_t stage=0;stage<3;++stage) {
        for(unsigned mutation=0;mutation<16;++mutation) {
            struct atlas_lifetime_core a={0};struct fake f={0};
            CHECK(!atlas_lifetime_init(&a,boot));struct atlas_lifetime_ticket t=claim(&a,&f);
            for(size_t i=0;i<stage;++i){set(&f,expected[i]);CHECK(!atlas_lifetime_step(&a,&t,stages[i]));}
            set(&f,expected[stage]);
            switch(mutation) {
                case 12:f.e.qsys_map[0]^=1;break;
                case 13:if(stage==0)f.e.flags^=ALW_MAP;else f.e.bitstream[0]^=1;break;
                case 14:f.fail_sample=1;break;
                case 15:f.change_second=1;f.samples=0;break;
                default:f.e.flags^=1u<<mutation;
            }
            CHECK(atlas_lifetime_step(&a,&t,stages[stage])!=0&&f.revokes==1);
            struct atlas_kio_pins pins;CHECK(atlas_lifetime_bind(&a,&t,&pins)!=0);
            f.fail_sample=f.change_second=0;done(&a,&f,&t);CHECK(f.revokes==1);
        }
    }
    struct atlas_lifetime_core a={0};struct fake f={0};
    CHECK(!atlas_lifetime_init(&a,boot));struct atlas_lifetime_ticket t=claim(&a,&f);
    set(&f,ALW_CONFIG);CHECK(atlas_lifetime_step(&a,&t,AL_CONFIGURED)!=0&&f.revokes==1);done(&a,&f,&t);
}
static void live_failures(void) {
    for(unsigned m=0;m<15;++m) {
        struct atlas_lifetime_core a={0};struct fake f={0};struct atlas_kio_pins pins;struct atlas_kio_snapshot s;
        CHECK(!atlas_lifetime_init(&a,boot));struct atlas_lifetime_ticket t=claim(&a,&f);
        ready(&a,&f,&t);CHECK(!atlas_lifetime_bind(&a,&t,&pins));
    CHECK(atlas_lifetime_detach(&a,&t)!=0);
        set(&f,ALW_LIVE|ALW_VIRGIN);
        if(m==10){f.fail_sample=1;}else if(m==11){f.e.bitstream[31]^=1;}else if(m==12){f.e.qsys_map[31]^=1;}else if(m==13){f.e.flags^=1u<<31;}
        else if(m==14){f.fail_io=1;__u32 v=99;CHECK(atlas_lifetime_read(&a,&t,2,0,&v)!=0&&v==0&&f.reads==1);}
        else f.e.flags^=1u<<m;
        CHECK(atlas_lifetime_observe(&a,&t,&s)!=0&&f.revokes==1&&!s.flags&&!s.receipt.event);
        f.fail_sample=f.fail_io=0;set(&f,ALW_LIVE|ALW_VIRGIN);CHECK(atlas_lifetime_observe(&a,&t,&s)!=0);
        CHECK(!atlas_lifetime_detach(&a,&t));done(&a,&f,&t);CHECK(f.revokes==1);
    }
}
static void lifecycle_edges(void) {
    for(unsigned m=0;m<6;++m){
        struct atlas_lifetime_core a={0};struct fake f={0};struct atlas_kio_pins pins;
        CHECK(!atlas_lifetime_init(&a,boot));struct atlas_lifetime_ticket t=claim(&a,&f);
        ready(&a,&f,&t);
        if(m==0)f.e.flags=ALW_LIVE;
        if(m==1)f.e.bitstream[0]^=1;
        if(m==2)f.e.qsys_map[0]^=1;
        if(m==3)f.fail_sample=1;
        if(m==4){f.change_second=1;f.samples=0;}
        if(m==5){CHECK(atlas_lifetime_detach(&a,&t)!=0);CHECK(atlas_lifetime_retire(&a,&t)!=0);atlas_lifetime_fence(&a,&t);}
        CHECK(atlas_lifetime_bind(&a,&t,&pins)!=0&&f.revokes==1);
        CHECK(!memcmp(&pins,&(struct atlas_kio_pins){0},sizeof pins));
        f.fail_sample=f.change_second=0;done(&a,&f,&t);
        CHECK(!atlas_lifetime_init(&(struct atlas_lifetime_core){0},boot));
        struct atlas_lifetime_ticket second=claim(&a,&f);CHECK(second.event==2);
        CHECK(!memcmp(a.boot,boot,16));done(&a,&f,&second);
    }
}
static void preprogram(void) {
    for(unsigned m=0;m<5;++m){
        struct atlas_lifetime_core a={0};struct fake f={0};
        CHECK(!atlas_lifetime_init(&a,boot));struct atlas_lifetime_ticket t=claim(&a,&f);
        set(&f,ALW_RESET);CHECK(atlas_lifetime_verify_asserted(&a,&t)!=0&&!f.revokes);
        CHECK(!atlas_lifetime_step(&a,&t,AL_ASSERTED));
        if(m==0)f.e.flags^=ALW_DRAINED;
        if(m==1)f.e.flags|=ALW_BRIDGE;
        if(m==2)f.e.qsys_map[0]^=1;
        if(m==3){f.change_second=1;f.samples=0;}
        if(m==4){CHECK(!atlas_lifetime_verify_asserted(&a,&t));CHECK(!f.revokes);CHECK(atlas_lifetime_step(&a,&t,AL_CONFIGURED)!=0); }
        else CHECK(atlas_lifetime_verify_asserted(&a,&t)!=0&&f.revokes==1);
        f.change_second=0;done(&a,&f,&t);
    }
}
static void entropy(void) {
    struct atlas_lifetime_core a={0};struct fake f={0};struct atlas_lifetime_ticket t;
    struct atlas_lifetime_provider p={&f,sample,read32,write32,revoke};__u8 z[32]={0};
    CHECK(atlas_lifetime_init(&a,z)!=0);
    CHECK(atlas_lifetime_claim(&a,&p,image,map,session,&t)!=0);
    CHECK(!atlas_lifetime_init(&a,boot));
    CHECK(atlas_lifetime_claim(&a,&p,z,map,session,&t)!=0);
    CHECK(atlas_lifetime_claim(&a,&p,image,z,session,&t)!=0);
    CHECK(atlas_lifetime_claim(&a,&p,image,map,z,&t)!=0);
    a.last_event=(__u64)-2;t=claim(&a,&f);CHECK(t.event==(__u64)-1);done(&a,&f,&t);
    CHECK(atlas_lifetime_claim(&a,&p,image,map,session,&t)!=0&&t.event==0);
}
int main(void) {
    integration();phase_failures();live_failures();lifecycle_edges();preprogram();entropy();
    printf("PASS %u boot-owned lifetime checks (host, synthetic observations)\n",checks);return 0;
}
