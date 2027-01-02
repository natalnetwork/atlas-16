#ifndef ATLAS_HPS_LW_DIAG_KERNEL_H
#define ATLAS_HPS_LW_DIAG_KERNEL_H
#ifdef __KERNEL__
#include "atlas_hps_lw_diag.h"
#include "atlas_hps_socfpga_image.h"
#include "atlas_hps_bridge_owner.h"
/* Source-only adapter. The independent boot qualification worker must
 * supply precisely these six facts, in particular no aperture access,
 * no alternate master and an empty LW bridge since cold reset.
 * No DTB flag or previous UART report may stand in for these facts. */
#define ATLAS_LW_DIAG_EXTERNAL (ATLAS_LW_DIAG_REQUIRED & ~(ATLAS_LW_DIAG_OWNER|ATLAS_LW_DIAG_IMAGE))
struct atlas_lw_diag_authority {
    void *context;
    int (*facts)(void *,__u32 *);
    void (*fence)(void *);
};
int atlas_lw_diag_kernel_once(struct atlas_bridge_owner *,struct atlas_socfpga_image *,
                              const struct atlas_lw_diag_authority *,struct atlas_lw_diag *);
#endif
#endif
