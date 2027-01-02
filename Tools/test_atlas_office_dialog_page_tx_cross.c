/* Offline fixture runner: callbacks connect to an independent RTL harness.
 * This program has no physical address or access to a real board. */
#include "atlas_office_dialog_page_tx.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <inttypes.h>
static const char pin[]="887d70afbd652fa51c363da0d0e43f80e9388a3bd39dff85f89c8474347d1ffd";
typedef struct { uint8_t digest[32]; } fixture;
static int rd(void *opaque,unsigned i,uint32_t *v)
{
    (void)opaque;int rc;
    printf("R %u\n",i);fflush(stdout);
    return scanf("%d %" SCNx32,&rc,v)==2?rc:-1;
}
static int wr(void *opaque,unsigned i,uint32_t v)
{
    (void)opaque;int rc;
    printf("W %u %08" PRIx32 "\n",i,v);fflush(stdout);
    return scanf("%d",&rc)==1?rc:-1;
}
static int observe(void *opaque,const uint8_t hash[32],atlas_office_page_context *x)
{
    fixture *f=opaque;char hex[65];unsigned bits;int rc;
    for(unsigned i=0;i<32;i++)snprintf(hex+2*i,3,"%02x",(unsigned)hash[i]);
    if(strcmp(hex,pin))return -1;
    printf("O %s\n",hex);fflush(stdout);
    if(scanf("%d %x",&rc,&bits)!=2||rc)return -1;
    memset(x,0,sizeof *x);
    x->boot=77;x->generation=88;x->serial=1;x->ticket=1;x->owner=8;x->keyseq=9;
    x->profile=1;x->mode=2;x->bank=1;x->rows=4;x->live=1;
    x->host_drained=bits&1u;x->cpu_drained=(bits>>1)&1u;x->host_fresh=(bits>>2)&1u;
    x->cpu_fresh=(bits>>3)&1u;x->published=(bits>>7)&1u;memcpy(x->page_sha256,f->digest,32);
    return 0;
}
int main(int argc,char **argv)
{
    if(argc!=3||strlen(argv[2])!=64)return 2;
    fixture f={0};
    for(unsigned i=0;i<32;i++){unsigned v;if(sscanf(argv[2]+2*i,"%2x",&v)!=1)return 2;f.digest[i]=(uint8_t)v;}
    FILE *in=fopen(argv[1],"rb");if(!in)return 2;uint8_t page[208];
    size_t got=fread(page,1,sizeof page,in);int extra=fgetc(in);fclose(in);
    if(got!=sizeof page||extra!=EOF)return 2;
    atlas_office_page_tx_io io={&f,rd,wr,observe};
    atlas_office_page_tx *tx=atlas_office_dialog_page_tx_create_capture_fixture(&io,256);
    if(!tx)return 3;
    int result=atlas_office_dialog_page_tx_send(tx,page,sizeof page);
    printf("D %d\n",result);fflush(stdout);atlas_office_dialog_page_tx_destroy(tx);
    return 0;
}
