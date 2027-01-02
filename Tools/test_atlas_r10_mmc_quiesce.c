#include "atlas_r10_mmc_quiesce.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define B(n) (UINT32_C(1)<<(n))
struct model {struct atlas_r10_mmc_sample v;unsigned reads,writes,fail_read,fail_write,mut_read,which,alter_after_write;};
static unsigned groups;
static int read_sample(void *p,struct atlas_r10_mmc_sample *s){
    struct model *m=p;++m->reads;
    if(m->reads==m->fail_read)return -1;
    *s=m->v;
    if(m->reads==m->mut_read){
        switch(m->which){case 0:s->ctrl^=B(25);break;case 1:s->status^=B(9);break;case 2:s->idsts^=B(13);break;case 3:s->cmd^=B(31);break;case 4:s->bmod^=B(7);break;default:s->bmod^=B(1);break;}
    }
    return 0;
}
static int clear(void *p,unsigned reg,uint32_t old,uint32_t value){
    struct model *m=p;++m->writes;
    assert(reg==ATLAS_R10_MMC_BMOD||reg==ATLAS_R10_MMC_CTRL);
    uint32_t *word=reg==ATLAS_R10_MMC_BMOD?&m->v.bmod:&m->v.ctrl;
    assert(*word==old);
    assert(value==(old&~(reg==ATLAS_R10_MMC_BMOD?B(7):B(25))));
    if(m->writes==m->fail_write)return -1;
    *word=value;if(m->writes==m->alter_after_write)m->v.bmod^=B(1);return 0;
}
static struct model fresh(int enabled){
    struct model m={0};m.v.status=B(2);m.v.ctrl=enabled?B(25):0;m.v.bmod=B(1)|(enabled?B(7):0);return m;
}
static int run(struct model *m,int pins,int no_more){
    struct atlas_r10_mmc_quiesce_session s={0};
    const struct atlas_r10_mmc_quiesce_ops ops={m,read_sample,clear};
    int r=atlas_r10_mmc_quiesce(&s,&ops,pins,no_more);
    unsigned read=m->reads,write=m->writes;
    assert(atlas_r10_mmc_quiesce(&s,&ops,1,1)!=0&&m->reads==read&&m->writes==write);
    ++groups;return r;
}
int main(void){
    struct model m=fresh(1);assert(run(&m,1,1)==0&&m.writes==2&&m.reads==6&&!(m.v.ctrl&B(25))&&!(m.v.bmod&B(7))&&(m.v.bmod&B(1)));
    m=fresh(0);assert(run(&m,1,1)==0&&m.writes==0&&m.reads==2);
    for(int pin=0;pin<2;pin++)for(int no=0;no<2;no++)if(!pin||!no){m=fresh(1);assert(run(&m,pin,no)!=0&&m.writes==0&&m.reads==0);}
    for(unsigned bit=1;bit<=6;bit++){
        m=fresh(1);m.fail_read=bit;assert(run(&m,1,1)!=0&&m.writes==(bit<=2?0u:bit<=4?1u:2u));
        for(unsigned field=0;field<6;field++){m=fresh(1);m.mut_read=bit;m.which=field;assert(run(&m,1,1)!=0&&m.writes==(bit<=2?0u:bit<=4?1u:2u));}
    }
    for(unsigned i=1;i<=2;i++){m=fresh(1);m.fail_write=i;assert(run(&m,1,1)!=0&&m.writes==i);}
    for(unsigned i=1;i<=2;i++){m=fresh(1);m.alter_after_write=i;assert(run(&m,1,1)!=0&&m.writes==i);}
    m=fresh(1);m.v.status|=B(9);assert(run(&m,1,1)!=0&&m.writes==0);
    m=fresh(1);m.v.idsts|=B(13);assert(run(&m,1,1)!=0&&m.writes==0);
    m=fresh(1);m.v.bmod&=~B(7);assert(run(&m,1,1)!=0&&m.writes==0);
    printf("PASS R10 final MMC quiesce %u groups, one-shot, write masks and all readback stages\n",groups);
}
