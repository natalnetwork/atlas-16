#ifndef ATLAS_HPS_R8_BRIDGE_TRANSITION_H
#define ATLAS_HPS_R8_BRIDGE_TRANSITION_H
#include "atlas_hps_bridge_readback.h"
/* These are independently qualified provider facts, never derived
 * from raw bridge register classification or supplied by userspace. */
enum {
 AB_R8_OWNER=1u<<0, AB_R8_IMAGE=1u<<1, AB_R8_MAP=1u<<2,
 AB_R8_CLOCKS=1u<<3, AB_R8_CONTINUITY=1u<<4,
 AB_R8_CPU_HELD=1u<<5, AB_R8_DDR_DRAINED=1u<<6,
 AB_R8_LW_DRAINED=1u<<7, AB_R8_ADMISSION_CLOSED=1u<<8,
 AB_R8_FAILSAFE=1u<<9,
 AB_R8_REQUIRED=(1u<<10)-1,
 AB_R8_CRITICAL=AB_R8_OWNER|AB_R8_IMAGE|AB_R8_MAP|AB_R8_CLOCKS|AB_R8_CONTINUITY|AB_R8_FAILSAFE
};
enum atlas_r8_bridge_action {AB_R8_NO_ACTION,AB_R8_OPEN_LW,AB_R8_OPEN_DDR,AB_R8_CLOSE_DDR,AB_R8_CLOSE_LW};
struct atlas_r8_bridge_ops {
 void *context;
 int (*observe)(void *,enum atlas_r8_bridge_scope *,__u32 *);
 int (*effect)(void *,enum atlas_r8_bridge_action);
 /* Independent admission fence. It must not blindly reset an
  * outstanding master or depend on this transition's success. */
 void (*revoke)(void *);
};
struct atlas_r8_bridge_session {
 struct atlas_r8_bridge_ops ops;
 enum atlas_r8_bridge_scope scope;
 __u32 initialized,fenced;
};
/* Zero initialized once by the exclusive qualified provider. All calls
 * serialized. This policy alone does not qualify that provider. */
int atlas_r8_bridge_begin(struct atlas_r8_bridge_session *,const struct atlas_r8_bridge_ops *);
int atlas_r8_bridge_step(struct atlas_r8_bridge_session *,enum atlas_r8_bridge_scope);
#endif
