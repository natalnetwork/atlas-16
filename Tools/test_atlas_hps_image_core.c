#include "atlas_hps_image_core.h"
#include <openssl/sha.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned checks;
#define CHECK(x) do{++checks;if(!(x)){fprintf(stderr,"FAIL line %d: %s\n",__LINE__,#x);exit(1);}}while(0)
struct fake {unsigned hash,program,states,safes;int hash_fail,write_fail,state,change_state,change_data,unsafe_at,badstate;};
static int hash(void *p,const __u8 *b,size_t n,__u8 out[32]){
    struct fake *f=p;++f->hash;if(f->hash_fail==(int)f->hash)return -1;
    return SHA256(b,n,out)==out?0:-1;
}
static int program(void *p,const __u8 *b,size_t n){
    struct fake *f=p;++f->program;
    CHECK(n==64);
    if(f->change_data)((__u8 *)b)[0]^=1;
    return f->write_fail;
}
static int state(void *p){
    struct fake *f=p;++f->states;
    if(f->change_state&&(int)f->states==f->change_state)return f->badstate;
    return f->state;
}
static int safe(void *p){struct fake *f=p;++f->safes;return f->unsafe_at!=(int)f->safes;}
static struct atlas_image_ops ops(struct fake *f){return (struct atlas_image_ops){f,hash,program,safe,state};}
static void expect_zero(const __u8 *b){__u8 zero[32]={0};CHECK(!memcmp(b,zero,32));}
/* Compose the very same portable image merger with the actual boot
 * lifetime policy, including reset re-observation on both sides of
 * the fake manager write. Only physical evidence is synthetic. */
struct coupled {
    struct atlas_image_core image;
    struct atlas_lifetime_core life;
    struct atlas_lifetime_ticket ticket;
    struct fake f;
    struct atlas_image_ops o;
    __u32 raw_flags;
    int loaded,drop_after_write,revokes,forged;
    __u8 map[32];
};
static int coupled_witness(void *p,struct atlas_lifetime_evidence *e){
    struct coupled *c=p;
    e->flags=c->raw_flags;
    if(c->forged)e->flags|=ALW_IMAGE;
    memcpy(e->qsys_map,c->map,32);
    return atlas_image_merge_witness(&c->image,&c->o,e,c->loaded&&c->life.phase!=AL_FENCED);
}
static int coupled_safe(void *p){
    struct coupled *c=p;return atlas_lifetime_verify_asserted(&c->life,&c->ticket)==0;
}
static int coupled_hash(void *p,const __u8 *b,size_t n,__u8 digest[32]){
    return hash(&((struct coupled *)p)->f,b,n,digest);
}
static int coupled_program(void *p,const __u8 *b,size_t n){
    struct coupled *c=p;int rc=program(&c->f,b,n);
    if(c->drop_after_write)c->raw_flags^=ALW_DRAINED;
    return rc;
}
static int coupled_state(void *p){return state(&((struct coupled *)p)->f);}
static int coupled_read(void *p,__u32 port,__u32 word,__u32 *v){(void)p;(void)port;(void)word;*v=0;return -1;}
static int coupled_write(void *p,__u32 port,__u32 word,__u32 v){(void)p;(void)port;(void)word;(void)v;return -1;}
static void coupled_revoke(void *p){
    struct coupled *c=p;++c->revokes;atlas_image_fence(&c->image);c->loaded=0;
}
static void integration(const __u8 *b,const __u8 *pin){
    for(unsigned m=0;m<5;++m){
        struct coupled c={0};__u8 boot[16]={1},sid[16]={2};
        struct atlas_lifetime_provider provider={&c,coupled_witness,coupled_read,coupled_write,coupled_revoke};
        c.map[0]=3;c.f.state=1;c.o=(struct atlas_image_ops){&c,coupled_hash,coupled_program,coupled_safe,coupled_state};
        CHECK(!atlas_image_init(&c.image,pin,64));
        CHECK(!atlas_lifetime_init(&c.life,boot));
        CHECK(!atlas_lifetime_claim(&c.life,&provider,pin,c.map,sid,&c.ticket));
        c.raw_flags=ALW_RESET;CHECK(!atlas_lifetime_step(&c.life,&c.ticket,AL_ASSERTED));
        if(m==0){
            /* Correct reset flags alone must not invent loaded image. */
            CHECK(atlas_lifetime_step(&c.life,&c.ticket,AL_CONFIGURED)!=0&&c.revokes==1&&c.f.program==0);
        }else if(m==1){
            c.forged=1;CHECK(atlas_lifetime_step(&c.life,&c.ticket,AL_CONFIGURED)!=0&&c.revokes==1);
        }else if(m==2){
            c.drop_after_write=1;CHECK(atlas_image_program(&c.image,&c.o,b,64)!=0&&c.revokes==1&&c.f.program==1);
        }else{
            CHECK(!atlas_image_program(&c.image,&c.o,b,64)&&c.f.program==1);
            c.loaded=1;CHECK(!atlas_lifetime_step(&c.life,&c.ticket,AL_CONFIGURED));
            c.raw_flags=(ALW_LIVE&~ALW_IMAGE)|ALW_VIRGIN;
            CHECK(!atlas_lifetime_step(&c.life,&c.ticket,AL_LIVE));
            struct atlas_kio_pins pins;CHECK(!atlas_lifetime_bind(&c.life,&c.ticket,&pins));
            struct atlas_kio_snapshot s;CHECK(!atlas_lifetime_observe(&c.life,&c.ticket,&s)&&!memcmp(s.receipt.bitstream,pin,32));
            if(m==3)c.f.state=0;else c.raw_flags^=ALW_CONTINUOUS;
            CHECK(atlas_lifetime_observe(&c.life,&c.ticket,&s)!=0&&c.revokes==1);
            c.f.state=1;c.raw_flags=(ALW_LIVE&~ALW_IMAGE)|ALW_VIRGIN;
            CHECK(atlas_lifetime_observe(&c.life,&c.ticket,&s)!=0&&c.revokes==1);
            CHECK(!atlas_lifetime_detach(&c.life,&c.ticket));
        }
        c.forged=0;c.raw_flags=ALW_WITHDRAW;CHECK(!atlas_lifetime_retire(&c.life,&c.ticket));
        CHECK(c.revokes==1);
    }
}
int main(void){
    __u8 b[64]={0},pin[32],zero[32]={0},out[32];b[0]=42;CHECK(SHA256(b,sizeof b,pin)==pin);
    struct atlas_image_core c={0};
    for(size_t n=0;n<8;++n)if(n!=4)CHECK(atlas_image_init(&c,pin,n)!=0);
    CHECK(atlas_image_init(&c,pin,ATLAS_RBF_MAX+4)!=0);
    CHECK(atlas_image_init(&c,zero,64)!=0);
    CHECK(!atlas_image_init(&c,pin,64));
    CHECK(atlas_image_init(&c,pin,64)!=0);
    struct fake f={.state=1};struct atlas_image_ops o=ops(&f);
    memset(out,1,32);CHECK(atlas_image_observe(&c,&o,out)!=0);expect_zero(out);
    CHECK(!atlas_image_program(&c,&o,b,64));
    CHECK(f.hash==2&&f.program==1&&f.states==2&&f.safes==2);
    CHECK(!atlas_image_observe(&c,&o,out)&&!memcmp(out,pin,32));
    CHECK(atlas_image_program(&c,&o,b,64)!=0&&f.program==1);
    f.state=0;CHECK(atlas_image_observe(&c,&o,out)!=0);expect_zero(out);
    f.state=1;CHECK(atlas_image_observe(&c,&o,out)!=0);expect_zero(out);
    CHECK(atlas_image_program(&c,&o,b,64)!=0&&f.program==1);
    for(unsigned m=0;m<17;++m){
        struct atlas_image_core bad={0};struct fake g={.state=1};struct atlas_image_ops z=ops(&g);
        __u8 copy[68]={0};memcpy(copy,b,64);size_t n=64;
        CHECK(!atlas_image_init(&bad,pin,64));
        switch(m){
        case 0:n=0;break;case 1:n=60;break;case 2:n=68;break;
        case 3:copy[1]^=1;break;case 4:g.hash_fail=1;break;
        case 5:g.write_fail=-1;break;case 6:g.state=0;break;
        case 7:g.state=2;break;case 8:g.hash_fail=2;break;
        case 9:g.change_data=1;break;case 10:g.change_state=2;break;
        case 11:atlas_image_fence(&bad);break;case 12:z.operating=NULL;break;
        case 13:g.unsafe_at=1;break;case 14:g.unsafe_at=2;break;case 15:z.safe=NULL;break;case 16:g.change_state=1;g.badstate=2;break;
        }
        CHECK(atlas_image_program(&bad,&z,copy,n)!=0);
        CHECK(g.program==((m>=5&&m<=10)||m==14||m==16?1u:0u));
        CHECK(atlas_image_observe(&bad,&z,out)!=0);expect_zero(out);
        z=ops(&g);g.state=1;g.hash_fail=g.write_fail=g.change_data=g.change_state=g.unsafe_at=0;
        CHECK(atlas_image_program(&bad,&z,b,64)!=0);
        CHECK(atlas_image_observe(&bad,&z,out)!=0);expect_zero(out);
    }
    /* Independent length pin must match even when a malicious/trusted
     * staging mistake supplied a valid hash of a different-sized image. */
    struct atlas_image_core wronglen={0};struct fake h={.state=1};struct atlas_image_ops ho=ops(&h);
    __u8 shortpin[32];CHECK(SHA256(b,60,shortpin)==shortpin);
    CHECK(!atlas_image_init(&wronglen,shortpin,64));
    CHECK(atlas_image_program(&wronglen,&ho,b,60)!=0&&h.program==0&&h.hash==0);
    for(unsigned m=0;m<7;++m){
        struct atlas_image_core c2={0};struct fake f2={.state=1};struct atlas_image_ops o2=ops(&f2);
        struct atlas_lifetime_evidence e={.flags=ALW_RESET};
        CHECK(!atlas_image_init(&c2,pin,64));
        if(m==0){CHECK(!atlas_image_merge_witness(&c2,&o2,&e,0)&&e.flags==ALW_RESET);expect_zero(e.bitstream);continue;}
        if(m==1)e.flags|=ALW_IMAGE;
        if(m==2)e.bitstream[0]=42;
        if(m==3){CHECK(!atlas_image_program(&c2,&o2,b,64));
            CHECK(!atlas_image_merge_witness(&c2,&o2,&e,1));
            CHECK(e.flags==ALW_CONFIG&&!memcmp(e.bitstream,pin,32));continue;}
        if(m==4){CHECK(!atlas_image_program(&c2,&o2,b,64));f2.state=0;}
        CHECK(atlas_image_merge_witness(&c2,&o2,&e,m==1||m==2?0:m==6?2:1)!=0);
        CHECK(!e.flags);expect_zero(e.bitstream);
    }
    integration(b,pin);
    printf("PASS %u pinned full-image checks (synthetic manager, real SHA-256)\n",checks);return 0;
}
