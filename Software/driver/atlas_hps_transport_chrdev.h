#ifndef ATLAS_HPS_TRANSPORT_CHRDEV_H
#define ATLAS_HPS_TRANSPORT_CHRDEV_H
/* Kernel-only integration contract. Not a userspace API or a registered
 * physical platform driver. The trusted configuration owner must call
 * register only after exclusive resource and reset qualification. */
#ifdef __KERNEL__
#include <linux/cred.h>
#include <linux/module.h>
#include "atlas_hps_transport_core.h"
#include "atlas_hps_resource_map.h"
struct atlas_kio_chrdev;
struct atlas_kio_registration {
    struct atlas_kio_pins pins;
    struct platform_device *pdev;
    const __u8 *reviewed_map;
    size_t reviewed_map_size;
    struct atlas_kio_backend backend;
    struct module *owner; /* NULL for built-in provider */
    /* Additional protected service-process policy, independently
     * evaluated on every access. 1 = authorized, anything else deny. */
    int (*authorize)(void *,const struct cred *);
};
/* Provider must serialize registration/removal and keep its context
 * and callbacks alive until unregister returns. No user-controlled
 * registration or mutable device resource selection. One registration
 * describes one newly qualified reset event; never reuse it. */
int atlas_kio_chrdev_register(const struct atlas_kio_registration *,struct atlas_kio_chrdev **);
void atlas_kio_chrdev_unregister(struct atlas_kio_chrdev *);
#endif
#endif
