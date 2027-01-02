/* Source-only host/Cortex-A9 callback runner for actual relative RTL.
 * No target addresses or device accesses. */
#include "atlas_native_office_result_client.h"
#include <inttypes.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
static const char pin[]="8630e6b6a736b2ebeb81b66757e94bda4607b0843d39905b4aaf361daa27be02";
typedef struct {uint32_t serial,ticket;uint8_t save;} fixture;
static int rd(void *opaque,unsigned i,uint32_t *v)
{
    (void)opaque;int rc;printf("R %u\n",i);fflush(stdout);return scanf("%d %" SCNx32,&rc,v)==2?rc:-1;
}
static int wr(void *opaque,unsigned i,uint32_t v)
{
    (void)opaque;int rc;printf("W %u %08" PRIx32 "\n",i,v);fflush(stdout);return scanf("%d",&rc)==1?rc:-1;
}
static int observe(void *opaque,const uint8_t hash[32],atlas_office_result_context *x)
{
    fixture *f=opaque;char hex[65];unsigned flags;int rc;
    for(unsigned i=0;i<32;i++)snprintf(hex+2*i,3,"%02x",(unsigned)hash[i]);
    if(strcmp(hex,pin))return -1;
    printf("O %s\n",hex);fflush(stdout);
    if(scanf("%d %x",&rc,&flags)!=2||rc)return -1;
    memset(x,0,sizeof *x);x->boot=UINT64_C(0x1122334455667788);x->generation=UINT64_C(0xdeadbeef01234567);
    x->serial=f->serial;x->ticket=f->ticket;x->owner=0x7788;x->profile=2;x->mode=2;x->bank=1;x->save=f->save;x->live=1;
    x->host_drained=flags&1u;x->cpu_drained=(flags>>1)&1u;x->host_fresh=(flags>>2)&1u;x->cpu_fresh=(flags>>3)&1u;
    return 0;
}
static int set(fixture *f,uint32_t s,uint32_t t,unsigned save,unsigned flags,unsigned index,unsigned cancel)
{
    int rc;f->serial=s;f->ticket=t;f->save=(uint8_t)save;
    printf("S %" PRIu32 " %" PRIu32 " %u %u %u %u\n",s,t,save,flags,index,cancel);fflush(stdout);
    return scanf("%d",&rc)==1?rc:-1;
}
static int query(atlas_office_result_client *c,const fixture *f,int want,unsigned index,unsigned cancel)
{
    atlas_office_dialog_result r;memset(&r,0xa5,sizeof r);
    int rc=atlas_office_result_client_query(c,f->serial,f->ticket,&r);
    printf("Q %d %" PRIu32 " %" PRIu32 " %u %u\n",rc,r.serial,r.ticket,(unsigned)r.index,(unsigned)r.canceled);fflush(stdout);
    if(rc!=want)return -1;
    if(rc==1)return r.serial==f->serial&&r.ticket==f->ticket&&r.index==index&&r.canceled==cancel&&r.save==f->save&&r.owner==0x7788&&r.profile==2&&r.mode==2&&r.bank==1?0:-1;
    const unsigned char *p=(const unsigned char *)&r;
    for(size_t i=0;i<sizeof r;i++)if(p[i])return -1;
    return 0;
}
int main(int argc,char **argv)
{
    bool loss=argc==2&&!strcmp(argv[1],"loss");
    fixture f={0};if(set(&f,7,9,0,127,17,0))return 2;
    atlas_office_result_io io={&f,rd,wr,observe};
    atlas_office_result_client *c=atlas_office_result_client_create_hot_fixture(&io,256);if(!c)return 3;
    int err=0;
    if(loss){if(query(c,&f,-1,0,0)||query(c,&f,-1,0,0))err=4;}
    else if(query(c,&f,1,17,0)||query(c,&f,1,17,0)||set(&f,8,10,1,123,511,1)||query(c,&f,0,0,0)||
       set(&f,8,10,1,127,511,1)||query(c,&f,1,511,1)||query(c,&f,1,511,1)||
       set(&f,9,10,1,127,511,1)||query(c,&f,-1,0,0)||query(c,&f,-1,0,0))err=4;
    atlas_office_result_client_destroy(c);printf("D %d\n",err);fflush(stdout);return err;
}
