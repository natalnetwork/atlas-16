/* MIT — classify register evidence only, not physical access authority. */
#include "atlas_hps_bridge_readback.h"

enum atlas_f2s_control atlas_f2s_classify(const struct atlas_bridge_readback *s,__u32 pin)
{
    if(!s||!pin||(pin&~AB_F2S_MASK)||s->role!=AB_F2S||
       s->flags!=(AB_PORT_BITS|AB_HANDOFF)||s->reset_status||s->remap_mask||s->remap_shadow||
       s->handoff_at_probe!=pin||s->handoff_now!=pin||(s->enabled_ports&~AB_F2S_MASK))
        return AB_F2S_INVALID;
    /* Check every physical port bit, including any outside the
     * independent handoff pin. A partial mask is never "disabled". */
    if(s->enabled_ports==0)return AB_F2S_ALL_PORT_BITS_ZERO;
    if(s->enabled_ports==pin)return AB_F2S_EXPECTED_PORT_BITS;
    return AB_F2S_OTHER_PORT_BITS;
}
int atlas_bridge_validate_inventory(const struct atlas_bridge_readback *s,size_t count,__u32 pin)
{
    static const __u32 remap[]={0x10,0x8,0};
    if(!s||count!=4)return -1;
    for(unsigned i=0;i<3;++i){
        const struct atlas_bridge_readback *r=&s[i];
        if(r->role!=i+1||(r->flags&~AB_REMAP_SHADOW)!=AB_RESET_RAW||
           r->reset_status>1||r->remap_mask!=remap[i]||
           (r->remap_shadow&~remap[i])||r->handoff_at_probe||r->handoff_now||r->enabled_ports||
           ((r->flags&AB_REMAP_SHADOW)?!remap[i]:r->remap_shadow!=0))
            return -1;
    }
    return atlas_f2s_classify(&s[3],pin)==AB_F2S_INVALID?-1:0;
}

enum atlas_r8_bridge_scope atlas_r8_bridge_scope(const struct atlas_bridge_readback *s,size_t n,__u32 pin)
{
    enum atlas_f2s_control f2s;
    if(pin!=0x1ffu||atlas_bridge_validate_inventory(s,n,pin))return AB_R8_INVALID;
    if(s[1].reset_status!=1||s[2].reset_status!=1||s[1].remap_shadow)return AB_R8_OTHER;
    f2s=atlas_f2s_classify(&s[3],pin);
    if(s[0].reset_status==1){
        if(s[0].remap_shadow||f2s!=AB_F2S_ALL_PORT_BITS_ZERO)return AB_R8_OTHER;
        return AB_R8_ISOLATED_BITS;
    }
    /* A known enabled LW shadow is a necessary observation, not real
     * L3 register readback. Missing/stale shadow stays unclassified. */
    if(!(s[0].flags&AB_REMAP_SHADOW)||s[0].remap_shadow!=0x10)return AB_R8_OTHER;
    if(f2s==AB_F2S_ALL_PORT_BITS_ZERO)return AB_R8_LW_ONLY_BITS;
    if(f2s==AB_F2S_EXPECTED_PORT_BITS)return AB_R8_LW_DDR_BITS;
    return AB_R8_OTHER;
}
