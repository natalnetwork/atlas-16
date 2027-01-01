# In-tree qualified integration must select the built-in boolean option.
# Out-of-tree module build is for compilation only: claim fails closed.
ifneq ($(KBUILD_EXTMOD),)
obj-m += atlas16_hps_transport.o
else
obj-$(CONFIG_ATLAS16_HPS_TRANSPORT) += atlas16_hps_transport.o
endif
atlas16_hps_transport-y := atlas_hps_transport_core.o atlas_hps_transport_chrdev.o
atlas16_hps_transport-y += atlas_hps_resource_map.o atlas_hps_resource_kernel.o
atlas16_hps_transport-y += atlas_hps_lifetime_core.o atlas_hps_lifetime_kernel.o
atlas16_hps_transport-y += atlas_hps_image_core.o atlas_hps_socfpga_image.o
# Linux 5.15 uses older default C dialect; isolated cores use C11.
CFLAGS_atlas_hps_transport_core.o += -std=gnu11
CFLAGS_atlas_hps_resource_map.o += -std=gnu11
CFLAGS_atlas_hps_lifetime_core.o += -std=gnu11
CFLAGS_atlas_hps_image_core.o += -std=gnu11
atlas16_hps_transport-y += atlas_hps_bridge_readback.o atlas_hps_bridge_owner.o
CFLAGS_atlas_hps_bridge_readback.o += -std=gnu11
# Kernel-private v4 handshake; no physical caller or user register exposure.
atlas16_hps_transport-y += atlas_hps_continuity_policy.o
CFLAGS_atlas_hps_continuity_policy.o += -std=gnu11

# R8 ordered bridge transitions; no automatic registration or caller.
atlas16_hps_transport-y += atlas_hps_r8_bridge_transition.o
CFLAGS_atlas_hps_r8_bridge_transition.o += -std=gnu11
# R8 exact window lease, no automatic claim or register access.
atlas16_hps_transport-y += atlas_hps_r8_window_lease.o atlas_hps_r8_window_kernel.o
CFLAGS_atlas_hps_r8_window_lease.o += -std=gnu11
# Explicit diagnostic only; default builds remain inert.
atlas16_hps_transport-$(CONFIG_ATLAS16_ISOLATION_BOOT_OBSERVER) += atlas_hps_isolation_boot_observer.o

# Passive raw FPGA-manager state classifier, no device operation.
atlas16_hps_transport-y += atlas_hps_manager_readback.o
CFLAGS_atlas_hps_manager_readback.o += -std=gnu11
