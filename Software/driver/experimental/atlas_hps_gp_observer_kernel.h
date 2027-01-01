#ifndef ATLAS_HPS_GP_OBSERVER_KERNEL_H
#define ATLAS_HPS_GP_OBSERVER_KERNEL_H
#ifdef __KERNEL__
#include "atlas_hps_gp_observer.h"
#include "atlas_hps_socfpga_image.h"
#include "atlas_hps_bridge_owner.h"
/* No caller until a separately validated R9 profile and exact fitted image. */
int atlas_gp_kernel_observe(struct atlas_bridge_owner *,struct atlas_socfpga_image *,struct atlas_gp_result *);
#endif
#endif
