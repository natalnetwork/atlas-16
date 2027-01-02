#ifndef ATLAS_HPS_LW_DIAG_H
#define ATLAS_HPS_LW_DIAG_H
#include "atlas_hps_bridge_readback.h"
#include "atlas_hps_gp_epoch.h"
/* Independent diagnostics prerequisites, never manufactured from GP
 * flags or scope readback alone. This restricted profile never grants
 * any address-space access; no claims that all file endpoints drained. */
enum {
    ATLAS_LW_DIAG_OWNER=1u<<0, ATLAS_LW_DIAG_IMAGE=1u<<1,
    ATLAS_LW_DIAG_PINNED_BOOT=1u<<2, ATLAS_LW_DIAG_FABRIC_MAP=1u<<3,
    ATLAS_LW_DIAG_NO_APERTURE=1u<<4, ATLAS_LW_DIAG_COLD_EMPTY_LW=1u<<5,
    ATLAS_LW_DIAG_NO_ALTERNATE_MASTER=1u<<6, ATLAS_LW_DIAG_FAULT_HOLD=1u<<7,
    ATLAS_LW_DIAG_REQUIRED=(1u<<8)-1
};
enum atlas_lw_diag_action {ATLAS_LW_DIAG_OPEN=1,ATLAS_LW_DIAG_CLOSE};
struct atlas_lw_diag_ops {
    void *context;
    int (*observe)(void *,enum atlas_r8_bridge_scope *,__u32 *);
    int (*effect)(void *,enum atlas_lw_diag_action);
    void (*fence)(void *);
    struct atlas_gp_ops gp;
};
struct atlas_lw_diag {
    struct atlas_lw_diag_ops ops;
    struct atlas_gp_epoch epoch;
    enum atlas_r8_bridge_scope scope;
    unsigned used,failed,completed;
};
/* One fresh configuration, exclusive same-thread diagnostic owner.
 * The only possible effects are one LW open and one LW close. No
 * DDR/H2F/F2H effect, no fabric aperture callback, no provider. Any
 * uncertainty fences; never blindly close or retry an uncertain bridge.
 * Owners remain held until separately safe retirement. */
int atlas_lw_diag_once(struct atlas_lw_diag *,const struct atlas_lw_diag_ops *);
#endif
