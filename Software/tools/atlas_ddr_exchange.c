#include "atlas_ddr_exchange.h"
#include <stddef.h>

enum { KEYBOARD=5, MOUSE_PACKED=14, MAILBOX_ABI=30 };
static bool alive(atlas_ddr_exchange *e){
    return e&&!e->closed&&e->guest&&e->epoch==e->guest->run_epoch&&
        atlas_ddr_full_guest_active(e->guest);
}
static bool can_read(unsigned a){
    return a>=ATLAS_HPS_STATE&&a<=ATLAS_HPS_ERROR;
}
static bool can_write(unsigned a){
    return a>=ATLAS_HPS_SESSION&&a<=ATLAS_HPS_DATA;
}
static int read_media(void *ctx,unsigned a,uint32_t *v){
    atlas_ddr_exchange *e=ctx;
    if(!can_read(a)||!alive(e))return -1;
    atlas_sector_bus b=e->guest->bus;
    if(b.read(b.context,a,v)||!alive(e))return -1;
    return 0;
}
static int write_media(void *ctx,unsigned a,uint32_t v){
    atlas_ddr_exchange *e=ctx;
    if(!can_write(a)||!alive(e))return -1;
    atlas_sector_bus b=e->guest->bus;
    if(b.write(b.context,a,v)||!alive(e))return -1;
    return 0;
}
atlas_service_result atlas_ddr_exchange_arm(atlas_ddr_exchange *e,
    atlas_ddr_full_session *g,const char *snapshot,uint32_t token){
    if(!e||!g||!snapshot||!token||e->guest||e->closed||g->exchange_claimed||
       !atlas_ddr_full_guest_active(g))return ATLAS_SERVICE_PROTOCOL_ERROR;
    // Open only an existing regular read-only image, never a device. No
    // service callbacks before the file has been independently inspected.
    if(atlas_image_open(&e->image,snapshot,false)!=ATLAS_IMAGE_OK)return ATLAS_SERVICE_MEDIA_ERROR;
    if(!atlas_ddr_full_guest_active(g)){
        atlas_image_close(&e->image);return ATLAS_SERVICE_LINK_ERROR;
    }
    e->guest=g;e->epoch=g->run_epoch;g->exchange_claimed=true;
    atlas_sector_bus bounded={e,read_media,write_media};
    atlas_service_result r=atlas_sector_service_arm(&e->service,bounded,&e->image,token);
    if(r!=ATLAS_SERVICE_ARMED)atlas_ddr_exchange_close(e);
    return r;
}
atlas_service_result atlas_ddr_exchange_poll(atlas_ddr_exchange *e){
    if(!alive(e))return ATLAS_SERVICE_LINK_ERROR;
    if(!e->service.armed||e->image.writable||e->image.fd<0)return ATLAS_SERVICE_PROTOCOL_ERROR;
    atlas_service_result r=atlas_sector_service_poll(&e->service);
    if(r!=ATLAS_SERVICE_IDLE&&r!=ATLAS_SERVICE_COMPLETE&&r!=ATLAS_SERVICE_MEDIA_ERROR)
        atlas_ddr_exchange_close(e);
    return r;
}
int atlas_ddr_exchange_key(atlas_ddr_exchange *e,uint16_t k){
    // Escape (Hack code 140) is the explicit desktop-to-TEXT event.
    // Do not broaden the allowlist to arbitrary special or MMIO values.
    if(!(k==0||(k>=32&&k<=126)||k==128||k==129||k==140)||!alive(e)||!e->service.armed||e->service.faulted)return -1;
    atlas_sector_bus b=e->guest->bus;uint32_t actual;
    if(b.write(b.context,KEYBOARD,k)||!alive(e)||
       b.read(b.context,KEYBOARD,&actual)||actual!=k||!alive(e)){
        atlas_ddr_exchange_close(e);return -1;
    }
    return 0;
}
int atlas_ddr_exchange_mouse(atlas_ddr_exchange *e,uint16_t x,uint16_t y,uint16_t buttons){
    if(x>=854u||y>=480u||(buttons&0x7ff0u)||(!(buttons&0x8000u)&&(buttons&15u))||
       !alive(e)||!e->service.armed||e->service.faulted)return -1;
    atlas_sector_bus b=e->guest->bus;uint32_t actual;
    // A legacy profile never receives a transaction to the reserved word.
    if(b.read(b.context,MAILBOX_ABI,&actual)||!alive(e)){
        atlas_ddr_exchange_close(e);return -1;
    }
    if(actual!=0x00010001u)return -1;
    if(b.read(b.context,MOUSE_PACKED,&actual)||!alive(e)){
        atlas_ddr_exchange_close(e);return -1;
    }
    if((actual>>24)!=0xa6u)return -1;
    uint32_t packet=0xa6000000u|((buttons&0x8000u)?0x00800000u:0u)|
                    ((uint32_t)(buttons&15u)<<19)|((uint32_t)y<<10)|x;
    if(b.write(b.context,MOUSE_PACKED,packet)||!alive(e)||
       b.read(b.context,MOUSE_PACKED,&actual)||actual!=packet||!alive(e)){
        atlas_ddr_exchange_close(e);return -1;
    }
    return 0;
}
void atlas_ddr_exchange_close(atlas_ddr_exchange *e){
    if(!e)return;
    // Pure host-side teardown. The owner must revoke/drain the full guest;
    // never silently issue a reset, rearm or a post-fault keyboard write.
    atlas_image_close(&e->image);e->closed=true;e->service.armed=false;e->service.faulted=true;
}
