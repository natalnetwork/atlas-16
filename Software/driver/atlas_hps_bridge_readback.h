#ifndef ATLAS_HPS_BRIDGE_READBACK_H
#define ATLAS_HPS_BRIDGE_READBACK_H
#include <linux/types.h>
#ifdef __KERNEL__
#include <linux/stddef.h>
#else
#include <stddef.h>
#endif
enum atlas_bridge_role {AB_LW=1,AB_H2F=2,AB_F2H=3,AB_F2S=4};
enum {
    AB_RESET_RAW=1u, AB_REMAP_SHADOW=2u, AB_PORT_BITS=4u, AB_HANDOFF=8u,
    AB_F2S_MASK=0x3fffu
};
struct atlas_bridge_readback {
    __u32 role,flags,reset_status,remap_mask,remap_shadow;
    __u32 handoff_at_probe,handoff_now,enabled_ports;
};
/* Register observation only: not physical isolation, reset, drain,
 * watchdog, authorization, or claim that a shadow is real readback. */
enum atlas_f2s_control {AB_F2S_INVALID,AB_F2S_ALL_PORT_BITS_ZERO,AB_F2S_EXPECTED_PORT_BITS,AB_F2S_OTHER_PORT_BITS};
enum atlas_f2s_control atlas_f2s_classify(const struct atlas_bridge_readback *,__u32 independently_pinned_handoff);
int atlas_bridge_validate_inventory(const struct atlas_bridge_readback *,size_t,__u32 independently_pinned_handoff);
/* R8 uses only the lightweight HPS->FPGA aperture and nine F2SDRAM
 * ports; keep full HPS->FPGA and FPGA->HPS in reset. Classification
 * is register evidence only, never drain/clock/remap/authority proof. */
enum atlas_r8_bridge_scope {AB_R8_INVALID,AB_R8_OTHER,AB_R8_ISOLATED_BITS,AB_R8_LW_ONLY_BITS,AB_R8_LW_DDR_BITS};
enum atlas_r8_bridge_scope atlas_r8_bridge_scope(const struct atlas_bridge_readback *,size_t,__u32);

#ifdef __KERNEL__
struct fpga_bridge;
/* Implemented only in separately patched target bridge drivers.
 * The caller must own the actual bridge lifecycle. No reset writes. */
int atlas_target_hps_bridge_readback(struct fpga_bridge *,struct atlas_bridge_readback *);
int atlas_target_f2s_bridge_readback(struct fpga_bridge *,struct atlas_bridge_readback *);
#endif
#endif
