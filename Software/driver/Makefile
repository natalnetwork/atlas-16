# Kernel module source candidate. No device is registered by module init.
obj-m += atlas16_hps_transport.o
atlas16_hps_transport-y := atlas_hps_transport_core.o atlas_hps_transport_chrdev.o
# Linux 5.15 uses older default C dialect; this isolated core uses C11.
CFLAGS_atlas_hps_transport_core.o += -std=gnu11
atlas16_hps_transport-y += atlas_hps_resource_map.o atlas_hps_resource_kernel.o
CFLAGS_atlas_hps_resource_map.o += -std=gnu11
