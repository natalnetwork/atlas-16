#ifndef ATLAS_HPS_LIFETIME_KERNEL_H
#define ATLAS_HPS_LIFETIME_KERNEL_H
#ifdef __KERNEL__
#include <linux/module.h>
#include <linux/platform_device.h>
#include "atlas_hps_lifetime_core.h"

/* Only a separately qualified board configuration owner may call this.
 * The owner has already acquired exclusive actual manager, bridge, reset
 * and resource control. QMR1 is reviewed and independently pinned to the
 * fitted configuration; provider callbacks are kernel code, not user data.
 * The owner, pdev and callback context must stay valid through retirement.
 * Callbacks are bounded, sleepable, nonreentrant (anchor mutex held).
 * An independent physical fail-safe must not wait on this mutex. */
struct atlas_kio_kernel_claim {
    struct atlas_lifetime_provider provider;
    struct module *owner;
    struct platform_device *pdev;
    const __u8 *reviewed_map;
    size_t reviewed_map_size;
    __u8 bitstream[32],qsys_map[32];
};
int atlas_kio_kernel_claim(const struct atlas_kio_kernel_claim *,struct atlas_lifetime_ticket *);
int atlas_kio_kernel_step(const struct atlas_lifetime_ticket *,enum atlas_lifetime_phase);
void atlas_kio_kernel_fence(const struct atlas_lifetime_ticket *);
int atlas_kio_kernel_retire(const struct atlas_lifetime_ticket *);
/* Get boot anchor identity for a trusted platform boot-profile producer;
 * never seed it from the caller or from a device receipt. */
int atlas_kio_kernel_boot_identity(__u8 boot[16]);

/* Internal transport adapter only, deliberately not exported. Device
 * registration is through atlas_kio_chrdev_register. */
struct atlas_kio_kernel_binding {
    struct atlas_kio_pins pins;
    struct platform_device *pdev;
    struct module *owner;
    void *context;
};
int atlas_kio_kernel_bind(const struct atlas_lifetime_ticket *,struct atlas_kio_kernel_binding *);
int atlas_kio_kernel_observe(const struct atlas_lifetime_ticket *,struct atlas_kio_snapshot *);
int atlas_kio_kernel_read(const struct atlas_lifetime_ticket *,__u32,__u32,__u32 *);
int atlas_kio_kernel_write(const struct atlas_lifetime_ticket *,__u32,__u32,__u32);
void atlas_kio_kernel_detach(const struct atlas_lifetime_ticket *);
#endif
#endif
