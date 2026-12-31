/* TEST ONLY: framed stdio bridge for executing the native RPC core on ARM.
 * Backend callbacks go to the parent test process's actual GenerationStore.
 * Not a trusted production ingress, daemon, filesystem or MMIO transport.
 * All test IPC fields explicitly LE, not C struct layout. */
#include "atlas_file_rpc.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int rd(void *p,size_t n){return !n||fread(p,1,n,stdin)==n;}
static int wr(const void *p,size_t n){return !n||fwrite(p,1,n,stdout)==n;}
static int flush(void){return fflush(stdout)==0;}
static uint16_t le16(const uint8_t *p){return (uint16_t)((uint16_t)p[0]|((uint16_t)p[1]<<8));}
static uint32_t le32(const uint8_t *p){return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);}
static uint64_t le64(const uint8_t *p){return (uint64_t)le32(p)|((uint64_t)le32(p+4)<<32);}
static void wr32(uint8_t *p,uint32_t v){for(unsigned i=0;i<4;i++)p[i]=(uint8_t)(v>>(i*8));}
static void wr64(uint8_t *p,uint64_t v){wr32(p,(uint32_t)v);wr32(p+4,(uint32_t)(v>>32));}
static int byte(uint8_t b){return wr(&b,1);}
static int code(uint16_t c){uint8_t b[2]={(uint8_t)c,(uint8_t)(c>>8)};return wr(b,2)&&flush();}
static int recv_ingress(atlas_fwr_ingress *g)
{
    uint8_t p[18];if(!rd(p,sizeof p))return 0;
    g->boot=le64(p);g->lease=le64(p+8);g->owner=le16(p+16);return 1;
}
static int recv_time(uint64_t *now)
{
    uint8_t p[8];if(!rd(p,sizeof p))return 0;*now=le64(p);return 1;
}
static int send_receipt(const atlas_fwr_receipt *r)
{
    uint8_t p[102];wr64(p,r->generation);wr32(p+8,r->sectors);
    memcpy(p+12,r->image_name,58);memcpy(p+70,r->digest,32);
    return wr(p,sizeof p);
}
static int recv_receipt(atlas_fwr_receipt *r)
{
    uint8_t p[102];if(!rd(p,sizeof p))return 0;
    memset(r,0,sizeof *r);r->generation=le64(p);r->sectors=le32(p+8);
    memcpy(r->image_name,p+12,58);memcpy(r->digest,p+70,32);return 1;
}
static int recv_result(atlas_fwr_result *r)
{
    uint8_t p[29];if(!rd(p,sizeof p))return 0;
    memset(r,0,sizeof *r);r->code=le16(p);r->outcome=p[2];r->phase=p[3];
    r->attempts=p[4];r->reserved=p[5];r->os_errno=le16(p+6);r->lba=le32(p+8);
    memcpy(r->affected,p+12,17);return recv_receipt(&r->receipt);
}
static uint16_t admit(void *unused,const atlas_fwr_receipt *prior,atlas_fwr_catalog *catalog)
{
    (void)unused;uint8_t c[2],n[2];
    if(!byte('a')||!send_receipt(prior)||!flush()||!rd(c,sizeof c))return FWR_BACKEND_FAILURE;
    if(le16(c)!=FWR_OK)return le16(c);
    if(!recv_receipt(&catalog->observed)||!rd(n,sizeof n))return FWR_BACKEND_FAILURE;
    catalog->count=le16(n);
    if(catalog->count>ATLAS_FWR_MAX_FILES||!rd(catalog->names,(size_t)catalog->count*17))return FWR_BACKEND_FAILURE;
    return FWR_OK;
}
static int save(void *unused,const atlas_fwr_receipt *prior,const char *name,int replace,const uint8_t *data,uint32_t len,atlas_fwr_result *out)
{
    (void)unused;uint8_t b[5];wr32(b+1,len);b[0]=(uint8_t)replace;
    uint8_t rc;
    if(!byte('w')||!send_receipt(prior)||!wr(name,17)||!wr(b,sizeof b)||!wr(data,len)||!flush()||
       !rd(&rc,1)||rc||!recv_result(out))return -1;
    return 0;
}
static int inspect(void *unused,atlas_fwr_result *out)
{
    (void)unused;uint8_t rc;
    if(!byte('i')||!flush()||!rd(&rc,1)||rc||!recv_result(out))return -1;
    return 0;
}
int main(int argc,char **argv)
{
    if(argc!=2)return 2;
    uint64_t boot=strtoull(argv[1],NULL,16);
    atlas_fwr_backend b={.admit=admit,.save=save,.inspect=inspect};
    atlas_fwr *s=atlas_fwr_create(&b,boot,10000);
    if(!s)return 2;
    int success=1;
    for(;;){
        uint8_t op=0;atlas_fwr_ingress ingress={0};uint64_t now=0;
        uint8_t reply[ATLAS_FWR_REPLY_BYTES];
        if(!rd(&op,1))break;
        if(op=='Q')break;
        if(op=='B'){
            atlas_fwr_receipt r={0};uint32_t epoch=0;uint8_t e[4];
            if(!recv_ingress(&ingress)||!recv_time(&now)||!recv_receipt(&r)){success=0;break;}
            uint16_t c=atlas_fwr_bind(s,&ingress,&r,now,&epoch);wr32(e,epoch);
            if(!byte('b')||!code(c)||!wr(e,4)||!flush()){success=0;break;}
        }else if(op=='X'){
            uint8_t size[4],frame[600];
            if(!recv_ingress(&ingress)||!recv_time(&now)||!rd(size,4)){success=0;break;}
            uint32_t n=le32(size);
            if(n>sizeof frame||!rd(frame,n)||atlas_fwr_exchange(s,&ingress,now,frame,n,reply,sizeof reply)||
               !byte('x')||!wr(reply,sizeof reply)||!flush()){success=0;break;}
        }else if(op=='R'){
            if(!recv_ingress(&ingress)||!byte('r')||!code(atlas_fwr_revoke(s,&ingress))){success=0;break;}
        }else if(op=='E'){
            if(!recv_time(&now)||!byte('e')||!code(atlas_fwr_expire(s,now))){success=0;break;}
        }else if(op=='I'){
            if(atlas_fwr_reconcile(s,reply,sizeof reply)||!byte('x')||!wr(reply,sizeof reply)||!flush()){success=0;break;}
        }else{success=0;break;}
    }
    atlas_fwr_destroy(s);return success?0:3;
}
