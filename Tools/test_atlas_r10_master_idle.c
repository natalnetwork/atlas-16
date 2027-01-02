/* Pure register-observation fixture; no MMIO or device access. */
#include "atlas_r10_master_idle.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
int main(void){
    struct atlas_r10_mmc_sample a={.ctrl=1u<<25,.status=4,.idsts=258,.cmd=0x20000011,.bmod=0x82},b=a;
    assert(atlas_r10_mmc_idle(&a,&b)==ATLAS_MMC_IDLE_INTERNAL_ENABLED);
    a.ctrl=0;a.bmod=0;b=a;assert(atlas_r10_mmc_idle(&a,&b)==ATLAS_MMC_IDLE_INTERNAL_DISABLED);
    struct atlas_r10_mmc_sample ok=a;unsigned n=2;
    const unsigned bad_status[]={3,4,5,6,7,9,10,17,18,19,20,21,22,23,24,25,26,27,28,29};
    for(unsigned i=0;i<sizeof bad_status/sizeof bad_status[0];i++){
        a=ok;a.status|=1u<<bad_status[i];b=a;assert(!atlas_r10_mmc_idle(&a,&b));n++;
    }
    a=ok;a.status&=~4u;b=a;assert(!atlas_r10_mmc_idle(&a,&b));n++;
    const unsigned bad_id[]={2,4,5,9,10,11,12,13,14,15,16};
    for(unsigned i=0;i<sizeof bad_id/sizeof bad_id[0];i++){a=ok;a.idsts|=1u<<bad_id[i];b=a;assert(!atlas_r10_mmc_idle(&a,&b));n++;}
    const unsigned bad_ctrl[]={0,1,2,5,8,9};
    for(unsigned i=0;i<sizeof bad_ctrl/sizeof bad_ctrl[0];i++){a=ok;a.ctrl|=1u<<bad_ctrl[i];b=a;assert(!atlas_r10_mmc_idle(&a,&b));n++;}
    const unsigned bad_cmd[]={24,25,26,27,31};
    for(unsigned i=0;i<sizeof bad_cmd/sizeof bad_cmd[0];i++){a=ok;a.cmd|=1u<<bad_cmd[i];b=a;assert(!atlas_r10_mmc_idle(&a,&b));n++;}
    a=ok;a.bmod|=1;b=a;assert(!atlas_r10_mmc_idle(&a,&b));n++;
    a=ok;b=a;b.idsts^=1;assert(!atlas_r10_mmc_idle(&a,&b));n++;
    a=ok;b=a;b.cmd^=1;assert(!atlas_r10_mmc_idle(&a,&b));n++;
    a=ok;b=a;b.ctrl^=1u<<25;assert(!atlas_r10_mmc_idle(&a,&b));n++;
    a=ok;b=a;a.bmod=0x80;b=a;assert(!atlas_r10_mmc_idle(&a,&b));n++;
    a=ok;a.ctrl=1u<<25;b=a;assert(!atlas_r10_mmc_idle(&a,&b));n++;
    assert(!atlas_r10_mmc_idle(NULL,&b)&&!atlas_r10_mmc_idle(&a,NULL));n+=2;
    struct atlas_r10_reset_sample x={0x1040001f,0xff,7,0},y=x;
    assert(atlas_r10_peripheral_reset_observed(&x,&y));n++;
    for(unsigned bit=0;bit<32;bit++){
        if(!(ATLAS_R10_PER_MASTER_MASK&(1u<<bit)))continue;
        x=(struct atlas_r10_reset_sample){ATLAS_R10_PER_MASTER_MASK,0xff,7,0};x.per&=~(1u<<bit);y=x;assert(!atlas_r10_peripheral_reset_observed(&x,&y));n++;
    }
    for(unsigned bit=0;bit<8;bit++){x=(struct atlas_r10_reset_sample){ATLAS_R10_PER_MASTER_MASK,0xff&~(1u<<bit),7,0};y=x;assert(!atlas_r10_peripheral_reset_observed(&x,&y));n++;}
    x=(struct atlas_r10_reset_sample){ATLAS_R10_PER_MASTER_MASK,0xff,7,1};y=x;assert(!atlas_r10_peripheral_reset_observed(&x,&y));n++;
    x=(struct atlas_r10_reset_sample){ATLAS_R10_PER_MASTER_MASK,0xff,3,0};y=x;assert(!atlas_r10_peripheral_reset_observed(&x,&y));n++;
    x=(struct atlas_r10_reset_sample){ATLAS_R10_PER_MASTER_MASK,0xff,7,0};y=x;y.per^=1u<<12;assert(!atlas_r10_peripheral_reset_observed(&x,&y));n++;
    printf("PASS %u MMC idle / peripheral-reset evidence cases; no access authority\n",n);
}
