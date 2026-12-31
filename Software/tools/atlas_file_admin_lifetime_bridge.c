// MIT — durable service bridge; no device mapping, reset, or driver authority.
#include "atlas_file_admin_lifetime_bridge.h"
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

enum { BOARD=1u<<0,SESSION=1u<<1,LEASE=1u<<2,ROM=1u<<4,HOLD=1u<<5,
       MANAGER=1u<<6,OWNER_LIVE=1u<<7,AFSB_DRAIN=1u<<8,AFGE_DRAIN=1u<<9,
       NATIVE_OWNER=1u<<10,NATIVE_GRANT=1u<<11,NATIVE_ARMED=1u<<12,FAULTED=1u<<13,
       LOADER_REQ=1u<<14,MANAGER_REQ=1u<<15,OWNER_REQ=1u<<16,BUS_ARMED=1u<<17,PENDING=1u<<18 };
#define DOC_HOST_DRAIN 1u
#define DOC_CPU_DRAIN 2u
#define DOC_COMPOSITE_DRAIN 4u
#define DOC_ALL_DRAINS 7u
#define FRESH_ALL 15u
#define BASE (BOARD|SESSION|LEASE|ROM|MANAGER|AFSB_DRAIN|AFGE_DRAIN|LOADER_REQ|MANAGER_REQ|BUS_ARMED)
#define NO_OWNER (HOLD|OWNER_LIVE|NATIVE_OWNER|NATIVE_GRANT|NATIVE_ARMED|FAULTED|OWNER_REQ|PENDING)
struct atlas_file_admin_lifetime_bridge {
    atlas_file_admin *admin;
    atlas_board_platform_io platform;
    atlas_file_hps_service *service;
    uint64_t generation;
    atlas_board_reset_receipt receipt;
    bool lost,bound,receipt_seen;
};
static int lose(atlas_file_admin_lifetime_bridge *b)
{
    if(b&&!b->lost){b->lost=true;b->platform.revoke(b->platform.context);}
    return -1;
}
static bool same(const atlas_board_reset_receipt *a,const atlas_board_reset_receipt *b)
{
    return a->event==b->event&&!memcmp(a->kernel_boot,b->kernel_boot,16)&&
        !memcmp(a->bitstream,b->bitstream,32)&&!memcmp(a->qsys_map,b->qsys_map,32)&&
        !memcmp(a->exclusive_session,b->exclusive_session,16);
}
/* Journal's bound provider. Fresh reservation requires actual v3
 * observation bracketed by independent protected platform receipts;
 * ongoing journal liveness only rechecks the protected platform event.
 * Never reenter the service or journal from a provider callback. */
static int reset_observe(void *context,int fresh,atlas_board_reset_receipt *out)
{
    atlas_file_admin_lifetime_bridge *b=context;
    if(out)memset(out,0,sizeof *out);
    if(!b||!out||b->lost)return -1;
    atlas_board_reset_receipt a={0},z={0};
    if(b->platform.observe(b->platform.context,fresh,&a)||
       (b->receipt_seen&&!same(&b->receipt,&a))||(!fresh&&!b->receipt_seen))return lose(b);
    if(fresh){
        atlas_file_admin_lifetime_status v;
        if(atlas_file_admin_observe_lifetime(b->admin,&v)!=SUP_OK||
           (v.board_status&(BASE|NO_OWNER))!=BASE||v.document_status!=DOC_ALL_DRAINS||
           v.lifetime_status!=FRESH_ALL)return lose(b);
        if(b->platform.observe(b->platform.context,fresh,&z)||!same(&a,&z))return lose(b);
        if(!b->receipt_seen){b->receipt=a;b->receipt_seen=true;}
    }
    *out=a;return 0;
}
static bool current(atlas_file_admin_lifetime_bridge *b)
{
    uint64_t g=0;
    return b&&!b->lost&&b->bound&&b->service&&b->generation&&
        atlas_file_hps_service_board_reset_state(b->service,&g)==AJ_OK&&g==b->generation;
}
static int life_observe(void *context,atlas_doc_witness_lifetime *out)
{
    atlas_file_admin_lifetime_bridge *b=context;
    if(out)memset(out,0,sizeof *out);
    if(!b||!out||!b->bound)return -1;
    atlas_file_admin_lifetime_status v;
    if(!current(b)||atlas_file_admin_observe_lifetime(b->admin,&v)!=SUP_OK||!current(b))return lose(b);
    out->reset_generation=b->generation;
    out->withdrawn=(v.lifetime_status&ATLAS_ADMIN_OWNER_WITHDRAWN)!=0;
    /* The independent owner-live transition may make composite idle false
     * before grants are armed. Preserve raw drains in that phase; joint
     * quiescence with withdrawal always requires the composite as well.
     * The service additionally reads both local STOP statuses. */
    const bool comparable=!out->withdrawn||(v.document_status&DOC_COMPOSITE_DRAIN)!=0;
    out->host_drained=comparable&&(v.document_status&DOC_HOST_DRAIN)!=0;
    out->cpu_drained=comparable&&(v.document_status&DOC_CPU_DRAIN)!=0;
    out->fresh_reset=(v.lifetime_status&ATLAS_ADMIN_RESET_FRESH)!=0;
    return 0;
}
static int withdraw(void *context)
{
    atlas_file_admin_lifetime_bridge *b=context;
    atlas_file_admin_lifetime_status v;
    if(!current(b)||atlas_file_admin_observe_lifetime(b->admin,&v)!=SUP_OK||
       (v.document_status&DOC_ALL_DRAINS)!=DOC_ALL_DRAINS||
       (v.board_status&(AFSB_DRAIN|AFGE_DRAIN))!=(AFSB_DRAIN|AFGE_DRAIN))return lose(b);
    if(!(v.lifetime_status&ATLAS_ADMIN_OWNER_WITHDRAWN)){
        if(atlas_file_admin_stop_owner(b->admin)!=SUP_OK)return lose(b);
    }
    if(!current(b)||atlas_file_admin_observe_lifetime(b->admin,&v)!=SUP_OK||
       !(v.lifetime_status&ATLAS_ADMIN_OWNER_WITHDRAWN)||
       (v.document_status&DOC_ALL_DRAINS)!=DOC_ALL_DRAINS)return lose(b);
    return 0;
}
int atlas_file_admin_lifetime_bridge_create(atlas_file_admin *admin,const atlas_board_platform_io *platform,
    atlas_file_admin_lifetime_bridge **out)
{
    if(!out)return SUP_INVALID;
    *out=NULL;
    if(!admin||!platform||!platform->observe||!platform->revoke)return SUP_INVALID;
    atlas_file_admin_lifetime_bridge *b=calloc(1,sizeof *b);
    if(!b)return SUP_FAULT;
    b->admin=admin;b->platform=*platform;*out=b;return SUP_OK;
}
int atlas_file_admin_lifetime_bridge_io(atlas_file_admin_lifetime_bridge *b,atlas_doc_witness_lifetime_io *out)
{
    if(!out)return SUP_INVALID;
    memset(out,0,sizeof *out);
    if(!b||b->lost)return SUP_INVALID;
    *out=(atlas_doc_witness_lifetime_io){b,life_observe};return SUP_OK;
}
int atlas_file_admin_lifetime_bridge_bind(atlas_file_admin_lifetime_bridge *b,atlas_file_hps_service *s,
    const uint8_t bitstream[32],const uint8_t map[32],uint64_t *generation)
{
    if(!generation)return AJ_INVALID;
    *generation=0;
    if(!b||!s||!bitstream||!map)return AJ_INVALID;
    if(b->bound||b->lost||b->service)return AJ_FENCE;
    b->service=s;
    if(atlas_file_hps_service_set_board_withdraw(s,b,withdraw)!=SUP_OK){(void)lose(b);return AJ_FENCE;}
    uint64_t g=0;
    int rc=atlas_file_hps_service_bind_board_reset(s,bitstream,map,reset_observe,b,&g);
    if(rc!=AJ_OK){(void)lose(b);return rc;}
    b->generation=g;b->bound=true;
    if(!current(b)){(void)lose(b);return AJ_FENCE;}
    *generation=g;return AJ_OK;
}
void atlas_file_admin_lifetime_bridge_destroy(atlas_file_admin_lifetime_bridge *b)
{
    if(b){memset(b,0,sizeof *b);free(b);}
}
