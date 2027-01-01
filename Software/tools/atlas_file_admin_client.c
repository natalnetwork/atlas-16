// MIT — AFSM v1/v2/v3/v4 serialized, bounded relative client. No hardware mapping.
#include "atlas_file_admin_client.h"
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

enum { ID=0,VERSION=1,STATUS=2,NEXT=3,BOOT_LOW=4,BOOT_HIGH=5,
       LEASE_LOW=6,LEASE_HIGH=7,OWNER=8,CMD=9,RESULT=10,LAST=11,
       OBS_BOOT_LOW=12,OBS_BOOT_HIGH=13,OBS_LEASE_LOW=14,OBS_LEASE_HIGH=15,OBS_OWNER=16,PHASE=17,DOCUMENT_STATUS=18,LIFETIME_STATUS=19 };
enum { CLAIM=1,HEARTBEAT=2,START_MANAGER=3,START_OWNER=4,STOP_OWNER=5,STOP_MANAGER=6,STOP_ALL=7 };
enum { BOARD=1u<<0,SESSION=1u<<1,LEASE=1u<<2,OVERLAY_DRAIN=1u<<3,ROM=1u<<4,HOLD=1u<<5,
       MANAGER=1u<<6,OWNER_LIVE=1u<<7,AFSB_DRAIN=1u<<8,AFGE_DRAIN=1u<<9,
       NATIVE_OWNER=1u<<10,NATIVE_GRANT=1u<<11,NATIVE_ARMED=1u<<12,FAULTED=1u<<13,
       LOADER_REQ=1u<<14,MANAGER_REQ=1u<<15,OWNER_REQ=1u<<16,BUS_ARMED=1u<<17,PENDING=1u<<18 };
#define DRAINS (AFSB_DRAIN|AFGE_DRAIN)
#define NATIVE_ACTIVE (NATIVE_OWNER|NATIVE_GRANT|NATIVE_ARMED)
#define REQS (LOADER_REQ|MANAGER_REQ|OWNER_REQ)
#define KNOWN_STATUS ((1u<<19)-1)
#define DOCUMENT_DRAINS 7u
#define DOCUMENT_CODE_FAULT 8u
#define DOCUMENT_KNOWN 15u
#define LIFETIME_KNOWN 15u
#define NONCES_FRESH (ATLAS_ADMIN_HOST_NONCE_FRESH|ATLAS_ADMIN_CPU_NONCE_FRESH)
struct atlas_file_admin {atlas_file_admin_io io;unsigned polls;uint32_t next,document_status,lifetime_status;unsigned profile;bool fenced,closed,seen_nonfresh;};

static int fault(atlas_file_admin *a)
{
    if(a&&!a->fenced){a->fenced=true;a->io.emergency(a->io.context);}
    return SUP_FAULT;
}
static bool rd(atlas_file_admin *a,unsigned reg,uint32_t *v)
{
    return a->io.read32(a->io.context,reg,v)==0;
}
static bool wr(atlas_file_admin *a,unsigned reg,uint32_t v)
{
    return a->io.write32(a->io.context,reg,v)==0;
}
static bool lifetime_status(atlas_file_admin *a)
{
    if(a->profile<3)return true;
    if(!rd(a,LIFETIME_STATUS,&a->lifetime_status)||(a->lifetime_status&~LIFETIME_KNOWN))return false;
    bool fresh=(a->lifetime_status&ATLAS_ADMIN_RESET_FRESH)!=0;
    if(fresh&&((a->lifetime_status&NONCES_FRESH)!=NONCES_FRESH||a->seen_nonfresh))return false;
    if(!fresh)a->seen_nonfresh=true;
    return true;
}
static bool status(atlas_file_admin *a,uint32_t *v)
{
    return rd(a,STATUS,v)&&!(*v&~KNOWN_STATUS)&&(*v&(BOARD|BUS_ARMED|FAULTED))==(BOARD|BUS_ARMED)&&
        (a->profile==1||(rd(a,DOCUMENT_STATUS,&a->document_status)&&!(a->document_status&~DOCUMENT_KNOWN)))&&lifetime_status(a);
}
static int state(atlas_file_admin *a,uint32_t *v)
{
    if(!a)return SUP_INVALID;
    if(a->fenced)return SUP_FAULT;
    if(a->closed)return SUP_DENIED;
    uint32_t seq;
    if(!rd(a,NEXT,&seq)||seq!=a->next||!status(a,v))return fault(a);
    return SUP_OK;
}
static bool doc_drained(const atlas_file_admin *a)
{
    return a->profile==1||((a->document_status&DOCUMENT_DRAINS)==DOCUMENT_DRAINS&&
        (a->profile<3||(a->lifetime_status&ATLAS_ADMIN_OWNER_WITHDRAWN)));
}
static bool doc_code_clear(const atlas_file_admin *a)
{
    return a->profile==1||!(a->document_status&DOCUMENT_CODE_FAULT);
}
static int wait_state_profile(atlas_file_admin *a,uint32_t mask,uint32_t expected,bool drain)
{
    for(unsigned i=0;i<a->polls;i++){
        uint32_t s;int rc=state(a,&s);
        if(rc!=SUP_OK)return rc;
        if((s&mask)==expected&&(!drain||doc_drained(a)))return SUP_OK;
    }
    return fault(a);
}
static int wait_state(atlas_file_admin *a,uint32_t mask,uint32_t expected)
{
    return wait_state_profile(a,mask,expected,false);
}
static int issue(atlas_file_admin *a,unsigned opcode)
{
    uint32_t s,last,result,next;int rc=state(a,&s);
    if(rc!=SUP_OK)return rc;
    if(a->next==0||a->next>=0xffffffu)return fault(a);
    uint32_t seq=a->next;
    /* Exactly one write. Never replay a possibly accepted command. */
    if(!wr(a,CMD,(seq<<8)|opcode))return fault(a);
    if(!rd(a,LAST,&last)||last!=seq||!rd(a,RESULT,&result)||
       !rd(a,NEXT,&next)||next!=seq+1||!status(a,&s))return fault(a);
    a->next=next;
    if(result==2)return SUP_DENIED;
    return result==1?SUP_OK:fault(a);
}
static int open_profile(const atlas_file_admin_io *io,unsigned polls,atlas_file_admin **out,unsigned profile)
{
    if(out)*out=NULL;
    if(!io||!io->read32||!io->write32||!io->emergency||!out||!polls)return SUP_INVALID;
    atlas_file_admin *a=calloc(1,sizeof *a);if(!a)return SUP_FAULT;
    a->io=*io;a->polls=polls;a->next=1;a->profile=profile;
    uint32_t id,ver,seq,last,result,s,phase;
    if(!rd(a,ID,&id)||id!=0x4d534641u||!rd(a,VERSION,&ver)||ver!=profile||
       !rd(a,NEXT,&seq)||seq!=1||!rd(a,LAST,&last)||last||!rd(a,RESULT,&result)||result||
       !status(a,&s)||(s&(REQS|LEASE|ROM|MANAGER|OWNER_LIVE|PENDING|HOLD|NATIVE_ACTIVE))!=HOLD||
       !rd(a,PHASE,&phase)||phase!=0||!doc_code_clear(a)){free(a);return SUP_DENIED;}
    if(profile>=3&&(a->lifetime_status!=LIFETIME_KNOWN||
       !doc_drained(a)||(s&DRAINS)!=DRAINS)){free(a);return SUP_DENIED;}
    *out=a;return SUP_OK;
}
int atlas_file_admin_open(const atlas_file_admin_io *io,unsigned polls,atlas_file_admin **out)
{
    return open_profile(io,polls,out,1);
}
int atlas_file_admin_open_document(const atlas_file_admin_io *io,unsigned polls,atlas_file_admin **out)
{
    return open_profile(io,polls,out,2);
}
int atlas_file_admin_open_document_lifetime(const atlas_file_admin_io *io,unsigned polls,atlas_file_admin **out)
{
    return open_profile(io,polls,out,3);
}
int atlas_file_admin_open_document_continuity(const atlas_file_admin_io *io,unsigned polls,atlas_file_admin **out)
{
    return open_profile(io,polls,out,4);
}
int atlas_file_admin_open_document_hid(const atlas_file_admin_io *io,unsigned polls,atlas_file_admin **out)
{
    return open_profile(io,polls,out,5);
}
int atlas_file_admin_observe_lifetime(atlas_file_admin *a,atlas_file_admin_lifetime_status *out)
{
    if(!out)return SUP_INVALID;
    memset(out,0,sizeof *out);
    if(!a)return SUP_INVALID;
    if(a->profile<3)return SUP_DENIED;
    uint32_t s,t;int rc=state(a,&s);
    if(rc!=SUP_OK)return rc;
    uint32_t d=a->document_status,l=a->lifetime_status;
    rc=state(a,&t);
    if(rc!=SUP_OK)return rc;
    if(s!=t||d!=a->document_status||l!=a->lifetime_status)return SUP_DENIED;
    /* Reject inconsistent stable snapshots rather than allowing a stale
     * reported withdrawal to bypass the independent authority bits. */
    if((l&ATLAS_ADMIN_OWNER_WITHDRAWN)&&
       (s&(OWNER_REQ|OWNER_LIVE|NATIVE_ACTIVE)))return fault(a);
    if((l&ATLAS_ADMIN_RESET_FRESH)&&(s&OWNER_LIVE))return fault(a);
    *out=(atlas_file_admin_lifetime_status){s,d,l};
    return SUP_OK;
}
int atlas_file_admin_claim_loader(atlas_file_admin *a)
{
    uint32_t s;int rc=state(a,&s);if(rc!=SUP_OK)return rc;
    if((s&(SESSION|OVERLAY_DRAIN|HOLD|REQS|LEASE|PENDING))!=(SESSION|OVERLAY_DRAIN|HOLD))return SUP_DENIED;
    rc=issue(a,CLAIM);if(rc!=SUP_OK)return rc;
    return wait_state(a,LOADER_REQ|LEASE,LOADER_REQ|LEASE);
}
int atlas_file_admin_heartbeat(atlas_file_admin *a)
{
    uint32_t s;int rc=state(a,&s);if(rc!=SUP_OK)return rc;
    if(!(s&LOADER_REQ))return SUP_DENIED;
    return issue(a,HEARTBEAT);
}
int atlas_file_admin_start_manager(atlas_file_admin *a)
{
    uint32_t s;int rc=state(a,&s);if(rc!=SUP_OK)return rc;
    const uint32_t required=LOADER_REQ|LEASE|ROM|DRAINS;
    if((s&(required|HOLD|MANAGER_REQ|MANAGER|OWNER_REQ|OWNER_LIVE|NATIVE_ACTIVE|PENDING))!=required)return SUP_DENIED;
    if(!doc_drained(a)||(a->profile>=4&&!doc_code_clear(a)))return SUP_DENIED;
    rc=issue(a,START_MANAGER);if(rc!=SUP_OK)return rc;
    return wait_state(a,MANAGER|MANAGER_REQ|PENDING|ROM|HOLD,MANAGER|MANAGER_REQ|ROM);
}
int atlas_file_admin_observe_owner(atlas_file_admin *a,const atlas_fwr_ingress *want)
{
    if(!want||!want->boot||!want->lease||!want->owner)return SUP_INVALID;
    uint32_t s;int rc=state(a,&s);if(rc!=SUP_OK)return rc;
    const uint32_t required=LOADER_REQ|LEASE|ROM|MANAGER|MANAGER_REQ|OWNER_REQ|OWNER_LIVE;
    if((s&(required|PENDING|HOLD))!=required||!doc_code_clear(a))return SUP_DENIED;
    if(a->profile>=3&&(a->lifetime_status&(ATLAS_ADMIN_RESET_FRESH|ATLAS_ADMIN_OWNER_WITHDRAWN)))return SUP_DENIED;
    uint32_t b0,b1,l0,l1,o,b02,b12,l02,l12,o2;
    if(!rd(a,OBS_BOOT_LOW,&b0)||!rd(a,OBS_BOOT_HIGH,&b1)||!rd(a,OBS_LEASE_LOW,&l0)||
       !rd(a,OBS_LEASE_HIGH,&l1)||!rd(a,OBS_OWNER,&o)||
       !rd(a,OBS_BOOT_LOW,&b02)||!rd(a,OBS_BOOT_HIGH,&b12)||!rd(a,OBS_LEASE_LOW,&l02)||
       !rd(a,OBS_LEASE_HIGH,&l12)||!rd(a,OBS_OWNER,&o2))return fault(a);
    rc=state(a,&s);if(rc!=SUP_OK)return rc;
    if((s&(required|PENDING|HOLD))!=required||!doc_code_clear(a)||b0!=b02||b1!=b12||l0!=l02||l1!=l12||o!=o2||o>0xffffu)return fault(a);
    if(a->profile>=3&&(a->lifetime_status&(ATLAS_ADMIN_RESET_FRESH|ATLAS_ADMIN_OWNER_WITHDRAWN)))return fault(a);
    const uint64_t boot=((uint64_t)b1<<32)|b0,lease=((uint64_t)l1<<32)|l0;
    return boot==want->boot&&lease==want->lease&&o==want->owner?SUP_OK:SUP_DENIED;
}
static bool equal_plan(const atlas_fwr_ingress *g,const atlas_fwr_ingress *h,const atlas_fwr_receipt *r,const atlas_fwr_receipt *t)
{
    return g->boot==h->boot&&g->lease==h->lease&&g->owner==h->owner&&r->generation==t->generation&&
           r->sectors==t->sectors&&!memcmp(r->image_name,t->image_name,sizeof r->image_name)&&
           !memcmp(r->digest,t->digest,sizeof r->digest);
}
int atlas_file_admin_publish_owner(atlas_file_admin *a,const atlas_file_hps_owner_plan *plan)
{
    uint32_t s;int rc=state(a,&s);if(rc!=SUP_OK)return rc;
    atlas_fwr_ingress g,h;atlas_fwr_receipt r,t;
    if(atlas_file_hps_owner_view(plan,&g,&r)!=SUP_OK||!g.boot||!g.lease||!g.owner)return SUP_DENIED;
    const uint32_t required=LOADER_REQ|LEASE|ROM|MANAGER|MANAGER_REQ|DRAINS;
    if((s&(required|HOLD|OWNER_REQ|OWNER_LIVE|NATIVE_ACTIVE|PENDING))!=required)return SUP_DENIED;
    if(!doc_drained(a)||!doc_code_clear(a))return SUP_DENIED;
    if(!wr(a,BOOT_LOW,(uint32_t)g.boot)||!wr(a,BOOT_HIGH,(uint32_t)(g.boot>>32))||
       !wr(a,LEASE_LOW,(uint32_t)g.lease)||!wr(a,LEASE_HIGH,(uint32_t)(g.lease>>32))||
       !wr(a,OWNER,g.owner))return fault(a);
    /* Do not issue a stale proposal even if staging completed. */
    if(atlas_file_hps_owner_view(plan,&h,&t)!=SUP_OK||!equal_plan(&g,&h,&r,&t))return fault(a);
    if(a->profile>=2){
        rc=state(a,&s);if(rc!=SUP_OK)return rc;
        if(!doc_drained(a)||!doc_code_clear(a))return fault(a);
    }
    rc=issue(a,START_OWNER);if(rc!=SUP_OK)return rc;
    rc=wait_state(a,OWNER_REQ|OWNER_LIVE|PENDING,OWNER_REQ|OWNER_LIVE);
    if(rc!=SUP_OK)return rc;
    if(atlas_file_hps_owner_view(plan,&h,&t)!=SUP_OK||!equal_plan(&g,&h,&r,&t))return fault(a);
    return atlas_file_admin_observe_owner(a,&g)==SUP_OK?SUP_OK:fault(a);
}
int atlas_file_admin_stop_owner(atlas_file_admin *a)
{
    int rc=issue(a,STOP_OWNER);if(rc!=SUP_OK)return rc;
    return wait_state_profile(a,OWNER_REQ|OWNER_LIVE|PENDING|DRAINS|NATIVE_ACTIVE,DRAINS,true);
}
int atlas_file_admin_stop_manager(atlas_file_admin *a)
{
    int rc=issue(a,STOP_MANAGER);if(rc!=SUP_OK)return rc;
    return wait_state_profile(a,MANAGER_REQ|MANAGER|OWNER_REQ|OWNER_LIVE|PENDING|DRAINS|NATIVE_ACTIVE,DRAINS,true);
}
int atlas_file_admin_stop_all(atlas_file_admin *a)
{
    if(a&&a->profile>=4)return SUP_DENIED;
    int rc=issue(a,STOP_ALL);if(rc!=SUP_OK)return rc;
    rc=wait_state(a,REQS|LEASE|MANAGER|OWNER_LIVE|ROM|HOLD|PENDING,HOLD);
    if(rc==SUP_OK)a->closed=true;
    return rc;
}
int atlas_file_admin_request_continuity_shutdown(atlas_file_admin *a)
{
    if(!a)return SUP_INVALID;
    if(a->profile<4)return SUP_DENIED;
    uint32_t s;int rc=state(a,&s);if(rc!=SUP_OK)return rc;
    if((s&(MANAGER_REQ|MANAGER|OWNER_REQ|OWNER_LIVE|NATIVE_ACTIVE|PENDING|DRAINS))!=DRAINS||!doc_drained(a))return SUP_DENIED;
    /* Unlike legacy STOP_ALL, released CPU reset is terminal loss in v4.
     * Request independent withdrawal; no fake in-band acknowledgement,
     * no retry and no assertion that the physical device is drained. */
    a->closed=true;a->io.emergency(a->io.context);return SUP_OK;
}
void atlas_file_admin_destroy(atlas_file_admin *a)
{
    if(a){if(!a->closed&&!a->fenced)fault(a);free(a);}
}
