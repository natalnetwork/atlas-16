/* MIT: typed one-shot AFSM v5 input client. No hardware addresses. */
#include "atlas_hid_client.h"
#include <stddef.h>
#include <string.h>
enum {VERSION=1,CAP=23,STATUS=24,STAGE_KEY=25,STAGE_MOUSE=26,COMMAND=27,NEXT=28,LAST=29,RESULT=30};
enum {READY=1,FAULT=2,STAGED=4,MOUSE_VALID=8};
static int lose(atlas_hid_client *h){if(h&&!h->dead){h->dead=true;h->live=false;if(h->io.emergency)h->io.emergency(h->io.context);}return -1;}
static bool rd(atlas_hid_client*h,unsigned w,uint32_t*v){return h->io.read32(h->io.context,w,v)==0;}
static bool wr(atlas_hid_client*h,unsigned w,uint32_t v){return h->io.write32(h->io.context,w,v)==0;}
static bool key_ok(uint16_t k){return k==0||k==9||(k>=32&&k<=126)||(k>=128&&k<=152);}
int atlas_hid_client_open(atlas_hid_client *h,const atlas_hid_io *io){
    if(!h||h->live||h->dead||!io||!io->read32||!io->write32||!io->emergency)return -1;
    h->io=*io;uint32_t v,s,n,l,r;
    if(!rd(h,VERSION,&v)||v!=5||!rd(h,CAP,&v)||v!=0x35444948u||!rd(h,STATUS,&s)||(s&~15u)||(s&(FAULT|STAGED)))return lose(h);
    if(!(s&READY))return 1;
    if(!rd(h,NEXT,&n)||n!=1||!rd(h,LAST,&l)||l!=0||!rd(h,RESULT,&r)||r>2||!rd(h,STATUS,&s)||s!=READY)return lose(h);
    h->next=1;h->live=true;return 0;
}
static int command(atlas_hid_client*h,unsigned stage,unsigned op,uint32_t value){
    if(!h||!h->live||h->dead)return -1;
    if(!h->next||h->next>=0xffffffu)return lose(h);
    uint32_t s,n,l,r;
    if(!rd(h,STATUS,&s)||(s&~(READY|MOUSE_VALID))||!(s&READY)||!rd(h,NEXT,&n)||n!=h->next||!rd(h,LAST,&l)||l!=h->next-1)return lose(h);
    if(!wr(h,stage,value)||!rd(h,STATUS,&s)||(s&~(READY|STAGED|MOUSE_VALID))||(s&(READY|STAGED))!=(READY|STAGED))return lose(h);
    if(!wr(h,COMMAND,(h->next<<8)|op)||!rd(h,LAST,&l)||l!=h->next||!rd(h,RESULT,&r)||r!=1||!rd(h,NEXT,&n)||n!=h->next+1||!rd(h,STATUS,&s)||(s&~(READY|MOUSE_VALID))||!(s&READY))return lose(h);
    ++h->next;return 0;
}
int atlas_hid_client_keyboard(void *p,uint16_t k){atlas_hid_client*h=p;if(!key_ok(k))return -1;return command(h,STAGE_KEY,1,k);}
int atlas_hid_client_mouse(void *p,uint16_t x,uint16_t y,uint16_t b){
    atlas_hid_client*h=p;
    if(x>=854||y>=480||(b&~0x800fu)||(!(b&0x8000u)&&(b&15u)))return -1;
    uint32_t v=0xa6000000u|((uint32_t)(b>>15)<<23)|((uint32_t)(b&15u)<<19)|((uint32_t)y<<10)|x;
    return command(h,STAGE_MOUSE,2,v);
}
void atlas_hid_client_close(atlas_hid_client *h){
    if(!h||!h->live||h->dead)return;
    // Best effort neutralization over the still-live typed channel; any
    // failure revokes, no retry. Closing a HID client is terminal.
    if(atlas_hid_client_keyboard(h,0)||atlas_hid_client_mouse(h,0,0,0))return;
    h->live=false;h->dead=true;
}
