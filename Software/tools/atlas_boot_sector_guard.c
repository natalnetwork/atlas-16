#include "atlas_boot_sector_guard.h"

enum { UNARMED,IDLE,CLAIMED };
static int deny(atlas_boot_sector_guard *g){if(g)g->faulted=true;return -1;}
static bool live(atlas_boot_sector_guard *g)
{
    return g&&g->initialized&&!g->faulted&&g->fence&&g->fence(g->fence_context,g->epoch);
}
static int low_read(atlas_boot_sector_guard *g,unsigned reg,uint32_t *v)
{
    *v=0;
    if(!live(g)||g->lower.read(g->lower.context,reg,v)!=0||!live(g)){*v=0;return deny(g);}
    return 0;
}
static int low_write(atlas_boot_sector_guard *g,unsigned reg,uint32_t v)
{
    if(!live(g)||g->lower.write(g->lower.context,reg,v)!=0||!live(g))return deny(g);
    return 0;
}
int atlas_boot_sector_guard_open(atlas_boot_sector_guard *g,atlas_sector_bus lower,
    void *context,atlas_boot_sector_fence fence,uint64_t epoch)
{
    if(!g||g->initialized||g->faulted||!lower.read||!lower.write||!fence||!epoch||!fence(context,epoch))return deny(g);
    *g=(atlas_boot_sector_guard){.lower=lower,.fence_context=context,.fence=fence,.epoch=epoch,.initialized=true};
    return 0;
}
static int read_guard(void *context,unsigned reg,uint32_t *v)
{
    atlas_boot_sector_guard *g=context;
    if(!v)return deny(g);
    *v=0;
    /* In particular no reading of DATA from a guest WRITE stage. */
    switch(reg){case ATLAS_HPS_STATE:case ATLAS_HPS_REQ_SESSION:case ATLAS_HPS_REQ_ID:case ATLAS_HPS_REQ_LBA:
      case ATLAS_HPS_SESSION:case ATLAS_HPS_ID:case ATLAS_HPS_STATUS:case ATLAS_HPS_ERROR:break;
      default:return deny(g);}
    return low_read(g,reg,v);
}
static int action_guard(atlas_boot_sector_guard*g,uint32_t v)
{
    uint32_t state,s,id;
    if(v==ATLAS_HPS_CLEAR_REJECT){if(g->phase==CLAIMED)return deny(g);return low_write(g,ATLAS_HPS_ACTION,v);}
    if(v==ATLAS_HPS_ARM){
        if(g->phase!=UNARMED||!g->session||low_read(g,ATLAS_HPS_STATE,&state)||state!=0)return deny(g);
        if(low_write(g,ATLAS_HPS_ACTION,v))return -1;
        g->phase=IDLE;return 0;
    }
    if(v==ATLAS_HPS_CLAIM){
        if(g->phase!=IDLE||g->shadow_id<=g->last_id||low_read(g,ATLAS_HPS_STATE,&state)||
           (state!=(ATLAS_HPS_ARMED|ATLAS_HPS_BUSY|ATLAS_HPS_QUEUED)&&state!=(ATLAS_HPS_ARMED|ATLAS_HPS_BUSY|ATLAS_HPS_QUEUED|ATLAS_HPS_WRITE))||
           low_read(g,ATLAS_HPS_REQ_SESSION,&s)||low_read(g,ATLAS_HPS_REQ_ID,&id)||s!=g->session||id!=g->shadow_id)return deny(g);
        if(low_write(g,ATLAS_HPS_ACTION,v))return -1;
        g->last_id=id;g->phase=CLAIMED;g->guest_write=(state&ATLAS_HPS_WRITE)!=0;g->words=0;g->pending_index=false;return 0;
    }
    if(g->phase!=CLAIMED)return deny(g);
    if(v==ATLAS_HPS_SUCCESS){if(g->guest_write||g->words!=256||g->pending_index)return deny(g);}
    else if((v&255u)==ATLAS_HPS_FAIL && v<=0xffffu){
        unsigned error=v>>8;
        if(g->guest_write){if(error!=ATLAS_IMAGE_READ_ONLY||g->words||g->pending_index)return deny(g);}
        else if(error==0||(error>ATLAS_IMAGE_IO&&error!=ATLAS_HPS_ERR_PROTOCOL))return deny(g);
    }else return deny(g);
    if(low_write(g,ATLAS_HPS_ACTION,v))return -1;
    g->phase=IDLE;g->shadow_id=0;g->guest_write=false;g->pending_index=false;return 0;
}
static int write_guard(void *context,unsigned reg,uint32_t value)
{
    atlas_boot_sector_guard *g=context;if(!live(g))return deny(g);
    switch(reg){
      case ATLAS_HPS_SESSION:
        if(g->phase==CLAIMED||!value||(g->session&&value!=g->session))return deny(g);
        if(low_write(g,reg,value))return -1;
        g->session=value;return 0;
      case ATLAS_HPS_ID:
        if(g->phase!=IDLE||!g->session||value<=g->last_id)return deny(g);
        if(low_write(g,reg,value))return -1;
        g->shadow_id=value;return 0;
      case ATLAS_HPS_ACTION:return action_guard(g,value);
      case ATLAS_HPS_INDEX:
        if(g->phase!=CLAIMED||g->guest_write||g->pending_index||g->words>=256||value!=g->words)return deny(g);
        if(low_write(g,reg,value))return -1;
        g->pending_index=true;return 0;
      case ATLAS_HPS_DATA:
        if(g->phase!=CLAIMED||g->guest_write||!g->pending_index||g->words>=256||value>0xffffu)return deny(g);
        if(low_write(g,reg,value))return -1;
        g->pending_index=false;++g->words;return 0;
      default:return deny(g);
    }
}
atlas_sector_bus atlas_boot_sector_guard_bus(atlas_boot_sector_guard*g)
{
    return (atlas_sector_bus){.context=g,.read=read_guard,.write=write_guard};
}
