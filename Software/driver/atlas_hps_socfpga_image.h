#ifndef ATLAS_HPS_SOCFPGA_IMAGE_H
#define ATLAS_HPS_SOCFPGA_IMAGE_H
#ifdef __KERNEL__
#include <linux/device.h>
#include <linux/fpga/fpga-mgr.h>
#include <linux/of.h>
#include <linux/sched.h>
#include "atlas_hps_image_core.h"
struct atlas_socfpga_image {
    struct fpga_manager *manager;
    struct task_struct *worker;
    struct device *dev;
    struct fpga_image_info *load_info; /* ephemeral, allocated before guarded effect */
    struct atlas_image_core policy;
    bool configured;
    bool lw_diag_hold; /* retain exclusive manager ownership on uncertainty */
    int (*check_safe)(void *);
    void *safe_context;
};
/* Kernel-only internal helper. Provider's dedicated worker must acquire,
 * program and release on the same thread. No automatic hardware access. */
int atlas_socfpga_acquire(struct atlas_socfpga_image *,struct device *,struct device_node *,const __u8[32],size_t);
bool atlas_socfpga_worker(const struct atlas_socfpga_image *);
int atlas_socfpga_program(struct atlas_socfpga_image *,const __u8 *,size_t,int (*check_safe)(void *),void *);
int atlas_socfpga_witness(struct atlas_socfpga_image *,struct atlas_lifetime_evidence *,int);
void atlas_socfpga_fence(struct atlas_socfpga_image *);
void atlas_socfpga_release(struct atlas_socfpga_image *);
#endif
#endif
