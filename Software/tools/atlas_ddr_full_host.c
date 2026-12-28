#include "atlas_ddr_full_host.h"

enum {CMD=0,STATUS=1,BASE_STAGE=3,LINE_BASE=11,ABI=30,IDENT=31};
enum {ACTIVE=1u<<16,Q=1u<<17,DRAINED=1u<<18,VERIFIED=1u<<19,REJECT=1u<<20,HOLD=1u<<21,TRANSITION=1u<<22,STAGED=1u<<23};
enum {EMPTY,ARM_MAYBE,ARMED,START_MAYBE,RELEASED,FAULT,CLOSED};
#define ARM 0xa716dd11u
#define REVOKE 0xa716dd12u
#define START 0xa716dd13u
static atlas_ddr_diag_result state(atlas_sector_bus bus,uint32_t *profile,uint32_t *status){
    uint32_t a,b;
    if(bus.read(bus.context,IDENT,&a)||bus.read(bus.context,ABI,&b)||
       bus.read(bus.context,CMD,profile)||bus.read(bus.context,STATUS,status))return ATLAS_DDR_LINK_ERROR;
    return a==0x41543136u&&(b==0x10000u||b==0x10001u)&&(*profile&0xffffff00u)==0x41544400u&&
        (*status&0xff000000u)==0xd3000000u?ATLAS_DDR_OK:ATLAS_DDR_ABI_MISMATCH;
}
static bool base_eq(atlas_sector_bus bus,uint32_t expected){
    uint32_t b;return !bus.read(bus.context,LINE_BASE,&b)&&b==expected;
}
static bool closed(uint32_t profile,uint32_t status){
    return profile==0x41544431u&&(status&(ACTIVE|Q|DRAINED|VERIFIED|HOLD|TRANSITION|STAGED))==(Q|DRAINED|HOLD);
}
static bool armed(uint32_t profile,uint32_t status){
    return profile==0x41544431u&&(status&(ACTIVE|DRAINED|VERIFIED|REJECT|HOLD|TRANSITION|STAGED))==(ACTIVE|DRAINED|VERIFIED|HOLD);
}
static bool active(uint32_t profile,uint32_t status){
    return (profile&0xffffff00u)==0x41544400u&&(status&(ACTIVE|VERIFIED|REJECT|HOLD|TRANSITION|STAGED))==(ACTIVE|VERIFIED);
}

atlas_ddr_diag_result atlas_ddr_full_probe(atlas_sector_bus bus){
    if(!bus.read)return ATLAS_DDR_ARGUMENT;
    uint32_t first_profile=0,first_status=0;
    for(unsigned i=0;i<3;i++){
        uint32_t profile,status,base;
        atlas_ddr_diag_result r=state(bus,&profile,&status);
        if(r!=ATLAS_DDR_OK)return r;
        if(bus.read(bus.context,LINE_BASE,&base))return ATLAS_DDR_LINK_ERROR;
        if(!closed(profile,status)||(status&REJECT)||base!=0)return ATLAS_DDR_BUSY;
        if(i&&(profile!=first_profile||status!=first_status))return ATLAS_DDR_BUSY;
        first_profile=profile;first_status=status;
    }
    return ATLAS_DDR_OK;
}
atlas_ddr_diag_result atlas_ddr_full_arm(atlas_ddr_full_session *s,atlas_sector_bus bus,atlas_ddr_window_proof proof,unsigned polls){
    if(!s||s->phase!=EMPTY||!bus.read||!bus.write||!polls||proof.size_bytes!=0x08000000u||proof.byte_base%32u||proof.byte_base>0x38000000u)return ATLAS_DDR_ARGUMENT;
    if(!proof.kernel_reserved||!proof.no_map||!proof.exclusive_owner||!proof.bridge_ready||!proof.firmware_clear||!proof.verified_bitstream)return ATLAS_DDR_PROOF_MISSING;
    uint32_t profile,status;
    atlas_ddr_diag_result r=state(bus,&profile,&status);if(r!=ATLAS_DDR_OK)return r;
    if(!closed(profile,status)||(status&REJECT)||!base_eq(bus,0))return ATLAS_DDR_BUSY;
    s->bus=bus;s->line_base=proof.byte_base>>5;s->phase=ARM_MAYBE;s->reservation_required=true;
    if(bus.write(bus.context,BASE_STAGE,proof.byte_base)||bus.write(bus.context,CMD,ARM))return ATLAS_DDR_ARM_UNCERTAIN;
    for(unsigned i=0;i<polls;++i){
        if(state(bus,&profile,&status)!=ATLAS_DDR_OK)return ATLAS_DDR_ARM_UNCERTAIN;
        if(armed(profile,status)){
            if(!base_eq(bus,s->line_base))return ATLAS_DDR_ARM_UNCERTAIN;
            s->phase=ARMED;return ATLAS_DDR_OK;
        }
        if(status&REJECT)return ATLAS_DDR_ARM_UNCERTAIN;
    }
    return ATLAS_DDR_ARM_UNCERTAIN;
}
atlas_ddr_diag_result atlas_ddr_full_start(atlas_ddr_full_session *s,unsigned polls){
    if(!s||s->phase!=ARMED||!s->reservation_required||!polls)return ATLAS_DDR_ARGUMENT;
    uint32_t profile,status;atlas_sector_bus bus=s->bus;s->phase=START_MAYBE;
    if(state(bus,&profile,&status)!=ATLAS_DDR_OK||!armed(profile,status)||!base_eq(bus,s->line_base))return ATLAS_DDR_START_UNCERTAIN;
    if(bus.write(bus.context,CMD,START))return ATLAS_DDR_START_UNCERTAIN;
    /* Wait for capability release AND real CPU reset/loader hold readiness. */
    for(unsigned i=0;i<polls;++i){
        if(state(bus,&profile,&status)!=ATLAS_DDR_OK)return ATLAS_DDR_START_UNCERTAIN;
        if(active(profile,status)&&(status&3u)==3u){s->phase=RELEASED;return ATLAS_DDR_OK;}
        if(status&REJECT)return ATLAS_DDR_START_UNCERTAIN;
    }
    return ATLAS_DDR_START_UNCERTAIN;
}
static bool loader_ready(atlas_ddr_full_session *s){
    uint32_t profile,status;return s&&s->phase==RELEASED&&s->reservation_required&&
        state(s->bus,&profile,&status)==ATLAS_DDR_OK&&active(profile,status);
}
static int load_read(void *ctx,unsigned a,uint32_t *v){
    atlas_ddr_full_session *s=ctx;
    if(!loader_ready(s))return -1;
    return s->bus.read(s->bus.context,a,v);
}
static int load_write(void *ctx,unsigned a,uint32_t v){
    atlas_ddr_full_session *s=ctx;
    if(!loader_ready(s))return -1;
    return s->bus.write(s->bus.context,a,v);
}
bool atlas_ddr_full_guest_active(atlas_ddr_full_session *s){
    uint32_t profile,status;
    if(!s||!s->guest_running)return false;
    if(s->phase==RELEASED&&s->reservation_required&&
       state(s->bus,&profile,&status)==ATLAS_DDR_OK&&active(profile,status)&&(status&3u)==1u)return true;
    s->guest_running=false;return false;
}
atlas_load_result atlas_ddr_full_load(atlas_ddr_full_session *s,const uint16_t *words,size_t count,bool release){
    if(s)s->guest_running=false;
    if(!loader_ready(s)||s->run_epoch==UINT64_MAX)return ATLAS_LOAD_HOLD_UNCONFIRMED;
    atlas_sector_bus bounded={s,load_read,load_write};
    atlas_load_result r=atlas_hps_load_rom(bounded,words,count,release);
    if(r==ATLAS_LOAD_OK&&release){
        ++s->run_epoch;s->exchange_claimed=false;s->guest_running=true;
    }
    if(r!=ATLAS_LOAD_OK&&r!=ATLAS_LOAD_ARGUMENT)s->phase=FAULT;
    return r;
}
atlas_ddr_diag_result atlas_ddr_full_revoke(atlas_ddr_full_session *s,unsigned polls){
    if(s)s->guest_running=false;
    if(!s||!polls||!s->reservation_required)return ATLAS_DDR_ARGUMENT;
    uint32_t profile,status;atlas_sector_bus bus=s->bus;
    if(state(bus,&profile,&status)!=ATLAS_DDR_OK)return ATLAS_DDR_REVOKE_UNCERTAIN;
    if(!closed(profile,status)||!base_eq(bus,0)){
        if(bus.write(bus.context,CMD,REVOKE))return ATLAS_DDR_REVOKE_UNCERTAIN;
        bool ok=false;
        for(unsigned i=0;i<polls;++i){
            if(state(bus,&profile,&status)!=ATLAS_DDR_OK)return ATLAS_DDR_REVOKE_UNCERTAIN;
            if(closed(profile,status)&&base_eq(bus,0)){ok=true;break;}
        }
        if(!ok)return ATLAS_DDR_REVOKE_UNCERTAIN;
    }
    s->phase=CLOSED;s->reservation_required=false;return ATLAS_DDR_OK;
}
