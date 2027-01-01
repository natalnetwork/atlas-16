/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef ATLAS_HPS_R8_WINDOW_KERNEL_H
#define ATLAS_HPS_R8_WINDOW_KERNEL_H
#ifdef __KERNEL__
#include "atlas_hps_r8_window_lease.h"
#include <linux/platform_device.h>
#include <linux/sched.h>
/* Only an independently qualified, serialized, built-in board worker may
 * call this adapter. No platform driver registration or register I/O. */
struct atlas_r8_window_authority {
 void *context;
 int (*eligible)(void *); /* exact image, scope, quiescence, ownership */
};
struct atlas_r8_window_kernel {
 struct atlas_r8_window_lease lease;
 struct atlas_r8_window_authority authority;
 struct platform_device *pdev;
 struct task_struct *worker;
};
int atlas_r8_window_kernel_open(struct atlas_r8_window_kernel *,struct platform_device *,const __u8 *,size_t,const struct atlas_r8_window_authority *);
int atlas_r8_window_kernel_close(struct atlas_r8_window_kernel *);
#endif
#endif
