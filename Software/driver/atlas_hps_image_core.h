#ifndef ATLAS_HPS_IMAGE_CORE_H
#define ATLAS_HPS_IMAGE_CORE_H
#include "atlas_hps_lifetime_core.h"
#define ATLAS_RBF_MAX (16u*1024u*1024u)
struct atlas_image_ops {
    void *context;
    int (*sha256)(void *,const __u8 *,size_t,__u8[32]);
    int (*program)(void *,const __u8 *,size_t);
    int (*safe)(void *); /* exact 1 = independent live reset/drain/isolation */
    int (*operating)(void *); /* exact 1 = fresh actual state, else fail */
};
struct atlas_image_core {__u8 pin[32];size_t size;__u32 phase;};
/* Private immutable buffer supplied by kernel wrapper. No actual
 * buffer acquisition, manager, lock or reset control in portable policy. */
int atlas_image_init(struct atlas_image_core *,const __u8[32],size_t);
int atlas_image_program(struct atlas_image_core *,const struct atlas_image_ops *,const __u8 *,size_t);
int atlas_image_observe(struct atlas_image_core *,const struct atlas_image_ops *,__u8[32]);
/* Raw board evidence may not furnish image status or bytes. The
 * qualified manager policy is the sole source of this witness. */
int atlas_image_merge_witness(struct atlas_image_core *,const struct atlas_image_ops *,
    struct atlas_lifetime_evidence *,int include_image);
void atlas_image_fence(struct atlas_image_core *);
#endif
