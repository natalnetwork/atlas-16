#include "atlas_ddr_diag_host.h"

enum { CMD=0,STATUS=1,BASE_STAGE=3,LINE_BASE=11,ABI=30,IDENT=31 };
enum { ACTIVE=1u<<16,Q=1u<<17,DRAINED=1u<<18,VERIFIED=1u<<19,REJECT=1u<<20,HOLD=1u<<21,TRANSITION=1u<<22 };
enum { EMPTY,ARM_MAYBE,ARMED,START_MAYBE,RUNNING,CLOSED };
#define ATLAS_MEM_BYTES 0x08000000u
#define TOTAL_WORDS 0x10000000u
#define ARM 0xa716dd11u
#define START 0xa716dd13u
#define REVOKE 0xa716dd12u
static atlas_ddr_diag_result identity(atlas_sector_bus bus){
    uint32_t a,b,c;
    if(bus.read(bus.context,IDENT,&a)||bus.read(bus.context,ABI,&b)||bus.read(bus.context,CMD,&c))return ATLAS_DDR_LINK_ERROR;
    return a==0x41543136u&&b==0x00010000u&&c==0x44445231u?ATLAS_DDR_OK:ATLAS_DDR_ABI_MISMATCH;
}
static bool read_status(atlas_sector_bus bus,uint32_t *st){return !bus.read(bus.context,STATUS,st)&&(*st&0xff000000u)==0xd3000000u;}
static bool closed(uint32_t st){return (st&(ACTIVE|Q|DRAINED|VERIFIED|HOLD|TRANSITION))==(Q|DRAINED|HOLD);}
static bool armed(uint32_t st){return (st&(ACTIVE|DRAINED|VERIFIED|REJECT|HOLD|TRANSITION))==(ACTIVE|DRAINED|VERIFIED|HOLD);}
static bool base_matches(atlas_ddr_diag_session *s){uint32_t base;return !s->bus.read(s->bus.context,LINE_BASE,&base)&&base==s->line_base;}

atlas_ddr_diag_result atlas_ddr_diag_probe(atlas_sector_bus bus,atlas_ddr_probe_result *out){
    if(!bus.read||!out)return ATLAS_DDR_ARGUMENT;
    *out=(atlas_ddr_probe_result){0};
    atlas_ddr_diag_result r=identity(bus);if(r!=ATLAS_DDR_OK)return r;
    uint32_t first,base,last;
    if(!read_status(bus,&first)||bus.read(bus.context,LINE_BASE,&base)||!read_status(bus,&last))return ATLAS_DDR_LINK_ERROR;
    *out=(atlas_ddr_probe_result){last,base};
    if(first!=last||last!=(0xd3000000u|Q|DRAINED|HOLD)||base)return ATLAS_DDR_BUSY;
    return ATLAS_DDR_OK;
}

atlas_ddr_diag_result atlas_ddr_diag_arm(atlas_ddr_diag_session *s,atlas_sector_bus bus,atlas_ddr_window_proof proof,unsigned polls){
    if(!s||s->phase!=EMPTY||!bus.read||!bus.write||!polls||proof.size_bytes!=ATLAS_MEM_BYTES||proof.byte_base%32u||proof.byte_base>0x40000000u-ATLAS_MEM_BYTES)return ATLAS_DDR_ARGUMENT;
    if(!proof.kernel_reserved||!proof.no_map||!proof.exclusive_owner||!proof.bridge_ready||!proof.firmware_clear||!proof.verified_bitstream)return ATLAS_DDR_PROOF_MISSING;
    atlas_ddr_diag_result result=identity(bus);if(result!=ATLAS_DDR_OK)return result;
    uint32_t st;if(!read_status(bus,&st))return ATLAS_DDR_LINK_ERROR;
    if(!closed(st))return ATLAS_DDR_BUSY;
    s->bus=bus;s->line_base=proof.byte_base>>5;s->phase=ARM_MAYBE;s->reservation_required=true;
    if(bus.write(bus.context,BASE_STAGE,proof.byte_base)||bus.write(bus.context,CMD,ARM))return ATLAS_DDR_ARM_UNCERTAIN;
    for(unsigned i=0;i<polls;++i){
        if(!read_status(bus,&st))return ATLAS_DDR_ARM_UNCERTAIN;
        if(armed(st)){if(!base_matches(s))return ATLAS_DDR_ARM_UNCERTAIN;s->phase=ARMED;return ATLAS_DDR_OK;}
        if(st&REJECT)return ATLAS_DDR_ARM_UNCERTAIN;
    }
    return ATLAS_DDR_ARM_UNCERTAIN;
}

atlas_ddr_diag_result atlas_ddr_diag_start(atlas_ddr_diag_session *s,unsigned polls){
    if(!s||!polls||s->phase!=ARMED||!s->reservation_required)return ATLAS_DDR_ARGUMENT;
    atlas_sector_bus bus=s->bus;uint32_t st;
    if(identity(bus)!=ATLAS_DDR_OK||!read_status(bus,&st)||!armed(st)||!base_matches(s)){
        s->phase=START_MAYBE;return ATLAS_DDR_START_UNCERTAIN;
    }
    s->phase=START_MAYBE;
    if(bus.write(bus.context,CMD,START))return ATLAS_DDR_START_UNCERTAIN;
    for(unsigned i=0;i<polls;++i){
        if(!read_status(bus,&st))return ATLAS_DDR_START_UNCERTAIN;
        if((st&(ACTIVE|VERIFIED|REJECT|HOLD|TRANSITION))==(ACTIVE|VERIFIED)){
            s->phase=RUNNING;return ATLAS_DDR_OK;
        }
        if(st&REJECT)return ATLAS_DDR_START_UNCERTAIN;
    }
    return ATLAS_DDR_START_UNCERTAIN;
}

atlas_ddr_diag_result atlas_ddr_diag_poll(atlas_ddr_diag_session *s,atlas_ddr_diag_stats *stats){
    if(!s||!stats||!s->reservation_required||(s->phase!=RUNNING&&s->phase!=START_MAYBE))return ATLAS_DDR_ARGUMENT;
    atlas_sector_bus bus=s->bus;atlas_ddr_diag_result result=identity(bus);if(result!=ATLAS_DDR_OK)return result;
    uint32_t first,last;
    if(!read_status(bus,&first))return ATLAS_DDR_LINK_ERROR;
    if((first&(ACTIVE|VERIFIED|HOLD|TRANSITION|REJECT))!=(ACTIVE|VERIFIED))return ATLAS_DDR_PROTOCOL_ERROR;
    uint32_t v[9];for(unsigned i=0;i<9;++i)if(bus.read(bus.context,i+2,&v[i]))return ATLAS_DDR_LINK_ERROR;
    if(!read_status(bus,&last))return ATLAS_DDR_LINK_ERROR;
    if((last&(ACTIVE|VERIFIED|HOLD|TRANSITION|REJECT))!=(ACTIVE|VERIFIED))return ATLAS_DDR_PROTOCOL_ERROR;
    *stats=(atlas_ddr_diag_stats){v[0],v[1],v[2],v[3],v[4],v[5],v[6],v[7],v[8]};
    if((first&7u)==4u||(last&7u)==4u)return ATLAS_DDR_PROTOCOL_ERROR;
    if((first&7u)!=3u||(last&7u)!=3u)return ATLAS_DDR_RUNNING;
    if(first!=last||!(last&8u)||stats->written!=TOTAL_WORDS||stats->verified!=TOTAL_WORDS||((last&16u)!=0)!=(stats->errors!=0))return ATLAS_DDR_PROTOCOL_ERROR;
    return stats->errors?ATLAS_DDR_TEST_ERRORS:ATLAS_DDR_PASS;
}

atlas_ddr_diag_result atlas_ddr_diag_execute(atlas_ddr_diag_session *s,atlas_sector_bus bus,atlas_ddr_window_proof proof,unsigned command_polls,unsigned scan_polls,atlas_ddr_watch watch,void *context,atlas_ddr_diag_stats *stats){
    if(!s||s->phase!=EMPTY||!bus.read||!bus.write||!command_polls||!scan_polls||!stats)return ATLAS_DDR_ARGUMENT;
    *stats=(atlas_ddr_diag_stats){0};
    if(!proof.kernel_reserved||!proof.no_map||!proof.exclusive_owner||!proof.bridge_ready||!proof.firmware_clear||!proof.verified_bitstream)return ATLAS_DDR_PROOF_MISSING;
    atlas_ddr_probe_result probe;
    atlas_ddr_diag_result r=atlas_ddr_diag_probe(bus,&probe);if(r!=ATLAS_DDR_OK)return r;
    r=atlas_ddr_diag_arm(s,bus,proof,command_polls);if(r!=ATLAS_DDR_OK)return r;
    r=atlas_ddr_diag_start(s,command_polls);if(r!=ATLAS_DDR_OK)return r;
    for(unsigned i=0;i<scan_polls;++i){
        r=atlas_ddr_diag_poll(s,stats);
        if(r!=ATLAS_DDR_RUNNING)return r;
        if(watch&&!watch(context,stats))return ATLAS_DDR_CANCELLED;
    }
    return ATLAS_DDR_TIMEOUT;
}

atlas_ddr_diag_result atlas_ddr_diag_revoke(atlas_ddr_diag_session *s,unsigned polls){
    if(!s||!polls||!s->reservation_required)return ATLAS_DDR_ARGUMENT;
    atlas_sector_bus bus=s->bus;uint32_t st;
    if(identity(bus)!=ATLAS_DDR_OK||!read_status(bus,&st))return ATLAS_DDR_REVOKE_UNCERTAIN;
    if(!closed(st)){
        if(bus.write(bus.context,CMD,REVOKE))return ATLAS_DDR_REVOKE_UNCERTAIN;
        bool ok=false;
        for(unsigned i=0;i<polls;++i){if(!read_status(bus,&st))return ATLAS_DDR_REVOKE_UNCERTAIN;if(closed(st)){ok=true;break;}}
        if(!ok)return ATLAS_DDR_REVOKE_UNCERTAIN;
    }
    s->phase=CLOSED;s->reservation_required=false;return ATLAS_DDR_OK;
}
