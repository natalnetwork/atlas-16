/* MIT — bounded Linux ioctl client over an existing exclusive transport. */
#include "atlas_hps_device_client.h"
#include <stdlib.h>
#include <stdbool.h>
#include <string.h>
#include <sys/ioctl.h>
struct endpoint {
    struct atlas_kio_client *client;unsigned port;
    void *context;
    int (*live)(void *,const atlas_fwr_ingress *,const atlas_fwr_receipt *);
    int (*code)(void *,const uint8_t[32],const uint8_t[32]);
};
struct atlas_kio_client {
    atlas_kio_invoke invoke;void *context;
    struct atlas_kio_expected expected;
    struct atlas_kio_receipt receipt;
    struct endpoint afsb,afge,adw;
    bool dead,seen,hid_bound;
};
static bool zero(const void *p,size_t n)
{const uint8_t *b=p;uint8_t x=0;for(size_t i=0;i<n;++i)x|=b[i];return x==0;}
static int lose(atlas_kio_client *c)
{
    if(c&&!c->dead){
        c->dead=true;struct atlas_kio_control ctl={ATLAS_KIO_ABI,{0}};
        /* Independent kernel path: failure cannot be replayed or treated
         * as proof of withdrawal. Kernel close/watchdog remains fallback. */
        (void)c->invoke(c->context,ATLAS_KIO_REVOKE,&ctl,sizeof ctl);
    }
    return -1;
}
static void emergency(void *context){(void)lose(context);}
static int platform(void *context,int fresh,atlas_board_reset_receipt *out)
{
    atlas_kio_client *c=context;
    if(!out)return -1;
    memset(out,0,sizeof *out);
    if(!c||c->dead||(fresh!=0&&fresh!=1))return -1;
    struct atlas_kio_receipt_request r={0};r.abi=ATLAS_KIO_ABI;r.flags=fresh?ATLAS_KIO_REQUIRE_FRESH:0;
    uint32_t flags=r.flags;
    if(c->invoke(c->context,ATLAS_KIO_RECEIPT,&r,sizeof r)||r.abi!=ATLAS_KIO_ABI||r.flags!=flags||
       !zero(r.reserved,sizeof r.reserved)||!r.receipt.event||zero(r.receipt.exclusive_session,16)||
       memcmp(r.receipt.kernel_boot,c->expected.kernel_boot,16)||memcmp(r.receipt.bitstream,c->expected.bitstream,32)||
       memcmp(r.receipt.qsys_map,c->expected.qsys_map,32)||
       (c->seen&&memcmp(&c->receipt,&r.receipt,sizeof r.receipt)))return lose(c);
    c->receipt=r.receipt;c->seen=true;
    out->event=r.receipt.event;memcpy(out->kernel_boot,r.receipt.kernel_boot,16);
    memcpy(out->bitstream,r.receipt.bitstream,32);memcpy(out->qsys_map,r.receipt.qsys_map,32);
    memcpy(out->exclusive_session,r.receipt.exclusive_session,16);return 0;
}
int atlas_kio_client_create(atlas_kio_invoke invoke,void *context,const struct atlas_kio_expected *expected,atlas_kio_client **out)
{
    if(!out)return -1;
    *out=NULL;
    if(!invoke||!expected||zero(expected->kernel_boot,16)||zero(expected->bitstream,32)||zero(expected->qsys_map,32))return -1;
    atlas_kio_client *c=calloc(1,sizeof *c);if(!c)return -1;
    c->invoke=invoke;c->context=context;c->expected=*expected;
    atlas_board_reset_receipt r;
    if(platform(c,1,&r)){free(c);return -1;}
    *out=c;return 0;
}
int atlas_kio_fd_invoke(void *fd_pointer,unsigned long cmd,void *buffer,size_t size)
{
    if(!fd_pointer||!buffer||size!=_IOC_SIZE(cmd)||*(const int *)fd_pointer<0||
       (cmd!=ATLAS_KIO_READ&&cmd!=ATLAS_KIO_WRITE&&cmd!=ATLAS_KIO_RECEIPT&&cmd!=ATLAS_KIO_REVOKE))return -1;
    return ioctl(*(const int *)fd_pointer,cmd,buffer)==0?0:-1;
}
static bool valid_port(unsigned p){return p>=ATLAS_KIO_ATB2&&p<=ATLAS_KIO_ADW1;}
int atlas_kio_client_read32(atlas_kio_client *c,unsigned port,unsigned word,uint32_t *value)
{
    if(!value)return -1;
    *value=0;
    if(!c||c->dead||!valid_port(port)||word>255)return -1;
    struct atlas_kio_word w={ATLAS_KIO_ABI,port,word,0,{0}};
    if(c->invoke(c->context,ATLAS_KIO_READ,&w,sizeof w)||w.abi!=ATLAS_KIO_ABI||w.port!=port||w.word!=word||
       !zero(w.reserved,sizeof w.reserved))return lose(c);
    *value=w.value;return 0;
}
int atlas_kio_client_write32(atlas_kio_client *c,unsigned port,unsigned word,uint32_t value)
{
    if(!c||c->dead||!valid_port(port)||word>255)return -1;
    struct atlas_kio_word w={ATLAS_KIO_ABI,port,word,value,{0}};
    if(c->invoke(c->context,ATLAS_KIO_WRITE,&w,sizeof w)||w.abi!=ATLAS_KIO_ABI||w.port!=port||w.word!=word||w.value!=value||
       !zero(w.reserved,sizeof w.reserved))return lose(c);
    return 0;
}
static int admin_read(void *c,unsigned w,uint32_t *v){return atlas_kio_client_read32(c,ATLAS_KIO_AFSM,w,v);}
static int admin_write(void *c,unsigned w,uint32_t v){return atlas_kio_client_write32(c,ATLAS_KIO_AFSM,w,v);}
int atlas_kio_client_admin_io(atlas_kio_client *c,atlas_file_admin_io *out)
{
    if(!out)return -1;
    memset(out,0,sizeof *out);if(!c||c->dead)return -1;
    *out=(atlas_file_admin_io){c,admin_read,admin_write,emergency};return 0;
}
static int hid_read(void *c,unsigned w,uint32_t *v)
{
    if(w!=1&&w!=23&&w!=24&&(w<28||w>30))return -1;
    return atlas_kio_client_read32(c,ATLAS_KIO_AFSM,w,v);
}
static int hid_write(void *c,unsigned w,uint32_t v)
{
    if(w<25||w>27)return -1;
    return atlas_kio_client_write32(c,ATLAS_KIO_AFSM,w,v);
}
int atlas_kio_client_hid_io(atlas_kio_client *c,atlas_hid_io *out)
{
    if(!out)return -1;
    memset(out,0,sizeof *out);if(!c||c->dead||c->hid_bound)return -1;
    c->hid_bound=true;*out=(atlas_hid_io){c,hid_read,hid_write,emergency};return 0;
}
int atlas_kio_client_platform_io(atlas_kio_client *c,atlas_board_platform_io *out)
{
    if(!out)return -1;
    memset(out,0,sizeof *out);if(!c||c->dead)return -1;
    *out=(atlas_board_platform_io){c,platform,emergency};return 0;
}
static int endpoint_read(void *x,unsigned w,uint32_t *v){struct endpoint *e=x;return atlas_kio_client_read32(e->client,e->port,w,v);}
static int endpoint_write(void *x,unsigned w,uint32_t v){struct endpoint *e=x;return atlas_kio_client_write32(e->client,e->port,w,v);}
static int endpoint_live(void *x,const atlas_fwr_ingress *g,const atlas_fwr_receipt *r)
{
    struct endpoint *e=x;
    return e&&!e->client->dead&&g&&r?e->live(e->context,g,r):0;
}
static int endpoint_code(void *x,const uint8_t r[32],const uint8_t w[32])
{
    struct endpoint *e=x;
    return e&&!e->client->dead&&r&&w?e->code(e->context,r,w):0;
}
int atlas_kio_client_file_io(atlas_kio_client *c,unsigned port,void *context,
    int (*live)(void *,const atlas_fwr_ingress *,const atlas_fwr_receipt *),atlas_file_hps_io *out)
{
    if(!out)return -1;
    memset(out,0,sizeof *out);if(!c||c->dead||!live||(port!=ATLAS_KIO_AFSB&&port!=ATLAS_KIO_AFGE))return -1;
    struct endpoint *e=port==ATLAS_KIO_AFSB?&c->afsb:&c->afge;
    if(e->client)return -1;
    *e=(struct endpoint){c,port,context,live,NULL};*out=(atlas_file_hps_io){e,endpoint_read,endpoint_write,endpoint_live};return 0;
}
int atlas_kio_client_document_io(atlas_kio_client *c,void *context,
    int (*code)(void *,const uint8_t[32],const uint8_t[32]),atlas_doc_witness_io *out)
{
    if(!out)return -1;
    memset(out,0,sizeof *out);if(!c||c->dead||!code||c->adw.client)return -1;
    struct endpoint *e=&c->adw;*e=(struct endpoint){c,ATLAS_KIO_ADW1,context,NULL,code};
    *out=(atlas_doc_witness_io){e,endpoint_read,endpoint_write,endpoint_code};return 0;
}
void atlas_kio_client_revoke(atlas_kio_client *c){(void)lose(c);}
void atlas_kio_client_destroy(atlas_kio_client *c)
{if(c){(void)lose(c);memset(c,0,sizeof *c);free(c);}}
