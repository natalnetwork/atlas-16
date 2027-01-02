/* Source-only host/ARM callback runner. No real MMIO address, no hardware. */
#include "atlas_native_office_intent_client.h"
#include "atlas_office_dialog_page_tx.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <inttypes.h>
static const char pin[]="8630e6b6a736b2ebeb81b66757e94bda4607b0843d39905b4aaf361daa27be02";
typedef struct {uint8_t digest[32];uint16_t owner;uint8_t profile,bank,rows,save;atlas_office_intent_notice notice;} fixture;
static int rd(char kind,unsigned i,uint32_t *v)
{
    int rc;printf("R %c %u\n",kind,i);fflush(stdout);return scanf("%d %" SCNx32,&rc,v)==2?rc:-1;
}
static int wr(char kind,unsigned i,uint32_t v)
{
    int rc;printf("W %c %u %08" PRIx32 "\n",kind,i,v);fflush(stdout);return scanf("%d",&rc)==1?rc:-1;
}
static int nr(void *p,unsigned i,uint32_t *v){(void)p;return rd('N',i,v);}
static int nw(void *p,unsigned i,uint32_t v){(void)p;return wr('N',i,v);}
static int pr(void *p,unsigned i,uint32_t *v){(void)p;return rd('P',i,v);}
static int pw(void *p,unsigned i,uint32_t v){(void)p;return wr('P',i,v);}
static int obs(char kind,const uint8_t hash[32],unsigned *bits)
{
    char hex[65];int rc;
    for(unsigned i=0;i<32;i++)snprintf(hex+2*i,3,"%02x",(unsigned)hash[i]);
    if(strcmp(hex,pin))return -1;
    printf("O %c %s\n",kind,hex);fflush(stdout);
    return scanf("%d %x",&rc,bits)==2?rc:-1;
}
static int no(void *opaque,const uint8_t hash[32],atlas_office_intent_context *x)
{
    fixture *f=opaque;unsigned bits;if(obs('N',hash,&bits))return -1;
    memset(x,0,sizeof *x);x->boot=77;x->generation=88;x->owner=f->owner;x->profile=f->profile;x->mode=2;x->bank=f->bank;x->live=1;
    x->host_drained=bits&1u;x->cpu_drained=(bits>>1)&1u;x->host_fresh=(bits>>2)&1u;x->cpu_fresh=(bits>>3)&1u;return 0;
}
static int po(void *opaque,const uint8_t hash[32],atlas_office_page_context *x)
{
    fixture *f=opaque;unsigned bits;if(obs('P',hash,&bits))return -1;
    memset(x,0,sizeof *x);x->boot=f->notice.boot;x->generation=f->notice.generation;x->serial=f->notice.serial;x->ticket=1;
    x->owner=f->notice.owner;x->keyseq=f->notice.key_sequence;x->profile=f->notice.profile;x->mode=f->notice.mode;x->bank=f->notice.bank;
    x->save=f->notice.save;x->rows=f->rows;x->live=1;x->host_drained=bits&1u;x->cpu_drained=(bits>>1)&1u;
    x->host_fresh=(bits>>2)&1u;x->cpu_fresh=(bits>>3)&1u;x->published=(bits>>7)&1u;memcpy(x->page_sha256,f->digest,32);return 0;
}
int main(int argc,char **argv)
{
    if(argc!=7||strlen(argv[2])!=64)return 2;
    fixture f={0};f.owner=(uint16_t)strtoul(argv[3],NULL,0);f.profile=(uint8_t)strtoul(argv[4],NULL,0);f.bank=(uint8_t)strtoul(argv[5],NULL,0);f.rows=(uint8_t)strtoul(argv[6],NULL,0);
    for(unsigned i=0;i<32;i++){unsigned v;if(sscanf(argv[2]+2*i,"%2x",&v)!=1)return 2;f.digest[i]=(uint8_t)v;}
    FILE *fp=fopen(argv[1],"rb");if(!fp)return 2;uint8_t page[208];size_t n=fread(page,1,sizeof page,fp);int extra=fgetc(fp);fclose(fp);
    if(n!=sizeof page||extra!=EOF)return 2;
    atlas_office_intent_io ni={&f,nr,nw,no};atlas_office_intent_client *ic=atlas_office_intent_client_create_hot_fixture(&ni,256);if(!ic)return 3;
    unsigned seq;int rc;printf("K\n");fflush(stdout);if(scanf("%x",&seq)!=1)return 3;
    if(atlas_office_intent_client_query(ic,0,&f.notice)!=1||f.notice.key_sequence!=seq)return 4;
    uint64_t pack=f.notice.owner+((uint64_t)f.notice.profile<<16)+((uint64_t)f.notice.mode<<24)+((uint64_t)f.notice.bank<<32)+((uint64_t)f.notice.save<<33)+((uint64_t)f.rows<<34);
    printf("B %" PRIx32 " 1 %" PRIx64 " %x\n",f.notice.serial,pack,(unsigned)f.notice.key_sequence);fflush(stdout);if(scanf("%d",&rc)!=1||rc)return 5;
    atlas_office_page_tx_io pi={&f,pr,pw,po};atlas_office_page_tx *tx=atlas_office_dialog_page_tx_create_hot_fixture(&pi,256);if(!tx)return 5;
    int result=atlas_office_dialog_page_tx_send(tx,page,sizeof page);
    printf("D %d\n",result);fflush(stdout);atlas_office_dialog_page_tx_destroy(tx);atlas_office_intent_client_destroy(ic);return 0;
}
