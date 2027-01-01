/* MIT — passive classification of pinned Cyclone V configuration manager. */
#include "atlas_hps_manager_readback.h"
enum atlas_manager_scope atlas_manager_classify(const struct atlas_manager_readback *a,const struct atlas_manager_readback *b)
{
    unsigned mode,msel;
    if(!a||!b||a->stat!=b->stat||a->control!=b->control||a->monitor!=b->monitor)return ATLAS_MGR_UNKNOWN;
    mode=a->stat&7;msel=(a->stat>>3)&31;
    /* Exact mode table in the pinned manager; reserved MSEL values fail. */
    if(msel>=16||(msel&3)==3||a->monitor&~0xfffu)return ATLAS_MGR_UNKNOWN;
    if(!(a->monitor&0x800u))return ATLAS_MGR_NO_POWER;
    /* Ongoing configuration write, CRC/PR error: no stable classification. */
    if((a->control&0x100u)||(a->monitor&0x48u))return ATLAS_MGR_UNKNOWN;
    if(mode==0&&atlas_manager_first_config_cold(a,b))return ATLAS_MGR_POWERUP_BITS;
    if(mode==1||mode==2){
      if(a->monitor&6u)return ATLAS_MGR_UNKNOWN;
      return mode==1?ATLAS_MGR_COLD_RESET:ATLAS_MGR_WAIT_CONFIG;
    }
    if(mode==4&&(a->monitor&7u)==7u&&!(a->control&1u))return ATLAS_MGR_OPERATING_BITS;
    return ATLAS_MGR_UNKNOWN;
}

/* Narrow first-config observation: the exact stable tuple physically seen on
 * the unconfigured DE10 Nano. Never accepts mode 4 or a changed MSEL. This
 * is register evidence, not a rail/clock/drain or release authorization.
 */
int atlas_manager_first_config_cold(const struct atlas_manager_readback *a,const struct atlas_manager_readback *b)
{return a&&b&&a->stat==0x50u&&a->control==0x200u&&a->monitor==0xb01u&&b->stat==a->stat&&b->control==a->control&&b->monitor==a->monitor;}

/* After the full manager sequence, require user mode, unchanged MSEL and
 * FPP32/x8 control with configuration transfer/enable released. CONF_DONE
 * and nSTATUS must be high; INIT_DONE and the external CONF_DONE pin may
 * be present depending on configuration routing. No image authority here.
 */
int atlas_manager_first_config_operating(const struct atlas_manager_readback *a,const struct atlas_manager_readback *b)
{return a&&b&&a->stat==0x54u&&a->control==0x2c0u&&(a->monitor&~0x404u)==0xb03u&&b->stat==a->stat&&b->control==a->control&&b->monitor==a->monitor;}
