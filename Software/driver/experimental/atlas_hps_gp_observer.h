#ifndef ATLAS_HPS_GP_OBSERVER_H
#define ATLAS_HPS_GP_OBSERVER_H
#include <linux/types.h>
#define ATLAS_GP_MAX_POLLS 100u
#define ATLAS_GP_FLAG_MASK 0x007fffffu
#define ATLAS_GP_ACK 0x00800000u
#define ATLAS_GP_SIGNATURE 0xa9000000u
/* Observation only: callbacks are supplied only by owned hard FPGA manager.
 * safe must return exactly one for verified USER mode, exact image, and
 * isolated bridges. It is required before and after each hardware callback.
 * pause uses independent HPS time (bounded 1-2 ms). No provider authority. */
struct atlas_gp_ops {
 void *context;
 int (*safe)(void *);
 int (*read_gpo)(void *,__u32 *);
 int (*read_gpi)(void *,__u32 *);
 int (*write_gpo)(void *,__u32);
 int (*pause)(void *);
};
struct atlas_gp_result { __u32 flags[3]; unsigned samples; };
int atlas_gp_observe(const struct atlas_gp_ops *,struct atlas_gp_result *);
#endif
