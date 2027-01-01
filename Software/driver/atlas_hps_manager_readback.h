#ifndef ATLAS_HPS_MANAGER_READBACK_H
#define ATLAS_HPS_MANAGER_READBACK_H
#include <linux/types.h>
/* Cyclone V manager registers, read twice under exclusive ownership.
 * No observation below is an image pin, drain proof or access grant. */
struct atlas_manager_readback { __u32 stat,control,monitor; };
enum atlas_manager_scope {ATLAS_MGR_UNKNOWN,ATLAS_MGR_NO_POWER,ATLAS_MGR_COLD_RESET,ATLAS_MGR_WAIT_CONFIG,ATLAS_MGR_OPERATING_BITS,ATLAS_MGR_POWERUP_BITS};
enum atlas_manager_scope atlas_manager_classify(const struct atlas_manager_readback *,const struct atlas_manager_readback *);
int atlas_manager_first_config_cold(const struct atlas_manager_readback *,const struct atlas_manager_readback *);
int atlas_manager_first_config_operating(const struct atlas_manager_readback *,const struct atlas_manager_readback *);
#ifdef __KERNEL__
struct fpga_manager;
int atlas_target_socfpga_manager_readback(struct fpga_manager *,struct atlas_manager_readback *);
#endif
#endif
