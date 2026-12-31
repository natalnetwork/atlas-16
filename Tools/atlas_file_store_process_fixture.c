/* TEST ONLY: full native durable C RPC + C generation backend.
 * No host backend callbacks; stdio substitutes for the independently
 * trusted target ingress/control. Only test-provisioned directories. */
#include "atlas_file_store.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
static int rd(void *p,size_t n){return !n||fread(p,1,n,stdin)==n;}
static int wr(const void *p,size_t n){return !n||fwrite(p,1,n,stdout)==n;}
static int flush(void){return fflush(stdout)==0;}
static uint16_t le16(const uint8_t *p){return (uint16_t)((uint16_t)p[0]|((uint16_t)p[1]<<8));}
static uint32_t le32(const uint8_t *p){return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);}
static uint64_t le64(const uint8_t *p){return (uint64_t)le32(p)|((uint64_t)le32(p+4)<<32);}
static void wr32(uint8_t *p,uint32_t v){for(unsigned i=0;i<4;i++)p[i]=(uint8_t)(v>>(i*8));}
static void wr64(uint8_t *p,uint64_t v){wr32(p,(uint32_t)v);wr32(p+4,(uint32_t)(v>>32));}
static int byte(uint8_t b){return wr(&b,1);}
static int code(uint16_t c){uint8_t b[2]={(uint8_t)c,(uint8_t)(c>>8)};return wr(b,2);}
static int recv_ingress(atlas_fwr_ingress *g){
    uint8_t p[18];if(!rd(p,sizeof p))return 0;
    g->boot=le64(p);g->lease=le64(p+8);g->owner=le16(p+16);return 1;
}
static int recv_time(uint64_t *now){uint8_t p[8];if(!rd(p,sizeof p))return 0;*now=le64(p);return 1;}
static int send_receipt(const atlas_fwr_receipt *r){
    uint8_t p[102];wr64(p,r->generation);wr32(p+8,r->sectors);memcpy(p+12,r->image_name,58);memcpy(p+70,r->digest,32);return wr(p,sizeof p);
}
static int recv_receipt(atlas_fwr_receipt *r){
    uint8_t p[102];if(!rd(p,sizeof p))return 0;
    memset(r,0,sizeof *r);r->generation=le64(p);r->sectors=le32(p+8);memcpy(r->image_name,p+12,58);memcpy(r->digest,p+70,32);return 1;
}
typedef struct { unsigned fault_phase,crash_phase;int err;unsigned hits; } fault_config;
static int hook(void *ctx,unsigned kind,unsigned phase,uint32_t lba,unsigned attempt){
    (void)lba;(void)attempt;fault_config *f=ctx;
    if(kind==AS_CHECKPOINT&&phase==f->crash_phase)_exit(84);
    if(kind==AS_CHECKPOINT&&phase==f->fault_phase){f->hits++;return f->err;}
    return 0;
}
static int state(atlas_journal *j){
    atlas_journal_snapshot s={0};uint8_t b[18];int c=atlas_journal_state(j,&s);
    wr64(b,s.boot);wr64(b+8,s.serial);b[16]=s.phase;b[17]=s.outcome;
    return byte('j')&&code((uint16_t)c)&&wr(b,sizeof b)&&flush();
}
int main(int argc,char **argv){
    if(argc!=4||(strcmp(argv[3],"0")&&strcmp(argv[3],"1")))return 2;
    atlas_journal *j=NULL;atlas_store *store=NULL;atlas_durable *d=NULL;fault_config fault={0};
    if(atlas_journal_open(argv[1],argv[3][0]=='1',NULL,NULL,&j)!=AJ_OK)return 3;
    if(atlas_store_open(argv[2],3,NULL,0,NULL,0,hook,&fault,&store)!=FWR_OK){atlas_journal_close(j);return 4;}
    atlas_durable_backend backend;
    if(atlas_store_backend(store,&backend)||(d=atlas_durable_create(j,&backend,10000))==NULL){atlas_store_close(store);atlas_journal_close(j);return 5;}
    int ok=state(j);
    while(ok){
        uint8_t op=0,reply[124];atlas_fwr_ingress g={0};uint64_t now=0;
        if(!rd(&op,1)||op=='Q')break;
        if(op=='B'){
            atlas_fwr_receipt r={0};uint32_t e=0;uint8_t b[4];if(!recv_ingress(&g)||!recv_time(&now)||!recv_receipt(&r)){ok=0;break;}
            uint16_t c=atlas_durable_bind(d,&g,&r,now,&e);wr32(b,e);ok=byte('b')&&code(c)&&wr(b,4)&&flush();
        }else if(op=='X'){
            uint8_t size[4],frame[600];if(!recv_ingress(&g)||!recv_time(&now)||!rd(size,4)){ok=0;break;}
            uint32_t n=le32(size);if(n>sizeof frame||!rd(frame,n)||atlas_durable_exchange(d,&g,now,frame,n,reply,sizeof reply)){ok=0;break;}
            ok=byte('x')&&wr(reply,sizeof reply)&&flush();
        }else if(op=='J')ok=state(j);
        else if(op=='D'){
            uint8_t flags;if(!rd(&flags,1)||(flags&~3u)||((flags&1u)&&!recv_ingress(&g))){ok=0;break;}
            ok=byte('d')&&code((uint16_t)atlas_durable_finish(d,(flags&1u)?&g:NULL,(flags&2u)!=0))&&flush();
        }else if(op=='R'){
            if(!recv_ingress(&g)){ok=0;break;}ok=byte('r')&&code((uint16_t)atlas_durable_revoke(d,&g))&&flush();
        }else if(op=='V'){
            atlas_fwr_receipt r={0};uint8_t kind=0;int c=atlas_durable_recover(d,&kind,&r);
            ok=byte('v')&&code((uint16_t)c)&&byte(kind)&&send_receipt(&r)&&flush();
        }else if(op=='F'){
            uint8_t p[5];if(!rd(p,sizeof p)){ok=0;break;}
            fault.fault_phase=p[0];fault.err=(int)le16(p+1);fault.crash_phase=p[3];fault.hits=0;ok=byte('f')&&flush();
        }else if(op=='H'){
            uint8_t b[4];wr32(b,fault.hits);ok=byte('h')&&wr(b,4)&&flush();
        }else {ok=0;break;}
    }
    atlas_durable_destroy(d);atlas_store_close(store);atlas_journal_close(j);return ok?0:6;
}
