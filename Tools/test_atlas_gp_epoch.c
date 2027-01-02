/* Original R9 GP observer followed by continuation using fake hard GP CSR.
 * No MMIO, bridge controls, provider admission or actual device I/O. */
#include "atlas_hps_gp_epoch.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
struct f { __u32 gpo,gpi,flags; unsigned reads,writes,checks,fail_at,delay,waiting; int mode; };
static int safe(void *p){struct f *f=p;return ++f->checks!=f->fail_at;}
static int out(void *p,__u32 *v){struct f *f=p;*v=f->gpo;return 0;}
static int in(void *p,__u32 *v){struct f *f=p;*v=f->gpi;++f->reads;return 0;}
static int wr(void *p,__u32 v){struct f *f=p;assert(v==(f->gpo^1u));f->gpo=v;f->writes++;f->waiting=f->delay;return f->mode==3?-1:0;}
static int pause_cb(void *p){struct f *f=p;
    if(f->mode==4)return -1;
    if(f->waiting){f->waiting--;return 0;}
    if(f->mode!=1)f->gpi=(f->mode==2?0x59000000u:ATLAS_GP_SIGNATURE)|(f->gpo<<23)|f->flags;
    return 0;
}
static struct atlas_gp_ops ops(struct f *f){return (struct atlas_gp_ops){f,safe,out,in,wr,pause_cb};}
static void reset(struct f *f,struct atlas_gp_epoch *e){memset(f,0,sizeof *f);memset(e,0,sizeof *e);f->flags=0x6fb;}
static void valid(struct f *f,struct atlas_gp_epoch *e){
    struct atlas_gp_ops o=ops(f);assert(!atlas_gp_epoch_begin(e,&o));assert(f->writes==3&&f->gpo==1);
}
static void lost(struct f *f,struct atlas_gp_epoch *e,struct atlas_gp_ops *o){
    unsigned w=f->writes;f->mode=0;f->flags=0x6fb;f->fail_at=0;
    assert(atlas_gp_epoch_next(e,o)!=0&&atlas_gp_epoch_begin(e,o)!=0&&f->writes==w);
}
int main(void){
    struct f f;struct atlas_gp_epoch e;struct atlas_gp_ops o=ops(&f);
    reset(&f,&e);valid(&f,&e);
    assert(!atlas_gp_epoch_next(&e,&o)&&f.writes==6&&f.gpo==0);
    assert(!atlas_gp_epoch_next(&e,&o)&&f.writes==9&&f.gpo==1);
    unsigned count=1;
    reset(&f,&e);valid(&f,&e);f.delay=2;
    assert(!atlas_gp_epoch_next(&e,&o)&&f.writes==6&&f.gpo==0);count++;
    reset(&f,&e);valid(&f,&e);struct f other=f;struct atlas_gp_ops wrong=ops(&other);
    assert(atlas_gp_epoch_next(&e,&wrong)!=0&&other.writes==3);lost(&f,&e,&o);count++;
    reset(&f,&e);valid(&f,&e);wrong=o;wrong.pause=NULL;
    assert(atlas_gp_epoch_next(&e,&wrong)!=0);lost(&f,&e,&o);count++;
    /* Each missing or extra status bit is refused; physical 0x6fb alone
     * is not general all-master drain or provider authority. */
    for(unsigned b=0;b<23;b++){
        reset(&f,&e);f.flags^=1u<<b;assert(atlas_gp_epoch_begin(&e,&o)!=0);
        lost(&f,&e,&o);count++;
        reset(&f,&e);valid(&f,&e);f.flags^=1u<<b;
        assert(atlas_gp_epoch_next(&e,&o)!=0);lost(&f,&e,&o);count++;
    }
    reset(&f,&e);valid(&f,&e);f.gpi^=1;unsigned w=f.writes;
    assert(atlas_gp_epoch_next(&e,&o)!=0&&f.writes==w);lost(&f,&e,&o);count++;
    reset(&f,&e);valid(&f,&e);f.gpo^=1;w=f.writes;
    assert(atlas_gp_epoch_next(&e,&o)!=0&&f.writes==w);lost(&f,&e,&o);count++;
    for(int mode=1;mode<=4;mode++){
        reset(&f,&e);valid(&f,&e);f.mode=mode;
        assert(atlas_gp_epoch_next(&e,&o)!=0&&f.writes<=6);lost(&f,&e,&o);count++;
    }
    reset(&f,&e);valid(&f,&e);unsigned start=f.checks;
    assert(!atlas_gp_epoch_next(&e,&o));unsigned checks=f.checks-start;assert(checks==47);
    for(unsigned i=1;i<=checks;i++){
        reset(&f,&e);valid(&f,&e);f.fail_at=f.checks+i;
        assert(atlas_gp_epoch_next(&e,&o)!=0);lost(&f,&e,&o);count++;
    }
    reset(&f,&e);assert(atlas_gp_epoch_next(&e,&o)!=0&&f.writes==0);
    assert(atlas_gp_epoch_begin(&e,NULL)!=0);lost(&f,&e,&o);count++;
    printf("PASS %u GP epoch groups, %u continuation safety callbacks; no bridge/provider access\n",count,checks);
}
