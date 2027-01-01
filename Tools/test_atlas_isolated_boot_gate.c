/* Host-only tests for a fixed, two-file isolation diagnostic boot contract. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "atlas_isolated_boot_gate.h"
struct fixture {unsigned step,fail,launch_calls;};
static int observe(void *v){
    struct fixture *f=v;
    assert(f->step==0||f->step==7);
    return ++f->step==f->fail?-1:0;
}
static int size(void *v,const char *name,unsigned long *out){
    struct fixture *f=v;unsigned i=f->step==1?0:1;const struct atlas_boot_image *p=&atlas_isolated_images[i];
    assert(f->step==1||f->step==4);assert(!strcmp(name,p->path));*out=p->bytes;
    if(++f->step==f->fail)*out+=1;
    return 0;
}
static int read_exact(void *v,const char *name,unsigned long address,unsigned long length,unsigned long *out){
    struct fixture *f=v;unsigned i=f->step==2?0:1;const struct atlas_boot_image *p=&atlas_isolated_images[i];
    assert(f->step==2||f->step==5);assert(!strcmp(name,p->path)&&address==p->address&&length==p->bytes&&length>0);*out=length;
    if(++f->step==f->fail)*out-=1;
    return 0;
}
static int digest(void *v,unsigned long address,unsigned long length,unsigned char *hash){
    struct fixture *f=v;unsigned i=f->step==3?0:1;const struct atlas_boot_image *p=&atlas_isolated_images[i];
    assert(f->step==3||f->step==6);assert(address==p->address&&length==p->bytes);
    memcpy(hash,p->sha256,32);if(++f->step==f->fail)hash[0]^=1;return 0;
}
static int launch(void *v,unsigned long kernel,unsigned long dtb){
    struct fixture *f=v;assert(f->step==8);assert(kernel==0x02000000UL&&dtb==0x03f00000UL);++f->launch_calls;
    return 0; /* Returning from a boot attempt is always a failure. */
}
int main(void){
    struct fixture f={0};struct atlas_boot_ops ops={&f,observe,size,read_exact,digest,launch};
    assert(atlas_isolated_images[0].bytes==7177968UL&&atlas_isolated_images[1].bytes==20766UL);
    for(unsigned fail=1;fail<=8;++fail){
        memset(&f,0,sizeof f);f.fail=fail;
        assert(atlas_isolated_boot(&ops)<0);assert(!f.launch_calls&&f.step==fail);
    }
    memset(&f,0,sizeof f);assert(atlas_isolated_boot(&ops)<0&&f.launch_calls==1&&f.step==8);
    ops.digest=0;memset(&f,0,sizeof f);assert(atlas_isolated_boot(&ops)<0&&!f.step&&!f.launch_calls);
    puts("PASS pinned boot gate: eight step failures, return and missing callback refused");
    return 0;
}
