#ifndef ATLAS_HPS_LIFETIME_CORE_H
#define ATLAS_HPS_LIFETIME_CORE_H
#include "atlas_hps_transport_core.h"

/* These are provider observations, NOT receipt flags or a userspace ABI.
 * Each bit must be independently established; CONTINUOUS is sticky loss
 * detection and DRAINED must include masters that could predate reset. */
enum {
    ALW_EXCLUSIVE=1u, ALW_MAP=2u, ALW_CONTINUOUS=4u,
    ALW_ISOLATED=8u, ALW_ASSERTED=16u, ALW_DRAINED=32u,
    ALW_IMAGE=64u, ALW_RELEASED=128u, ALW_BRIDGE=256u,
    ALW_WATCHDOG=512u, ALW_VIRGIN=1024u,
    ALW_RESET=ALW_EXCLUSIVE|ALW_MAP|ALW_CONTINUOUS|ALW_ISOLATED|ALW_ASSERTED|ALW_DRAINED,
    ALW_CONFIG=ALW_RESET|ALW_IMAGE,
    ALW_LIVE=ALW_EXCLUSIVE|ALW_MAP|ALW_CONTINUOUS|ALW_IMAGE|ALW_RELEASED|ALW_BRIDGE|ALW_WATCHDOG,
    ALW_WITHDRAW=ALW_EXCLUSIVE|ALW_MAP|ALW_ISOLATED|ALW_ASSERTED|ALW_DRAINED
};
enum atlas_lifetime_phase {AL_IDLE, AL_CLAIMED, AL_ASSERTED, AL_CONFIGURED, AL_LIVE, AL_FENCED};
struct atlas_lifetime_evidence {
    __u32 flags;
    __u8 bitstream[32],qsys_map[32];
};
struct atlas_lifetime_provider {
    void *context;
    int (*observe)(void *,struct atlas_lifetime_evidence *);
    int (*read32)(void *,__u32,__u32,__u32 *);
    int (*write32)(void *,__u32,__u32,__u32);
    void (*revoke)(void *);
};
struct atlas_lifetime_ticket {const void *owner;__u64 event;};
/* Private state; zero initialize once at kernel boot. All calls (including
 * callbacks) serialized by the owning kernel anchor. Never copy or reset
 * after init. Random bytes are supplied by kernel RNG in production. */
struct atlas_lifetime_core {
    __u8 boot[16];
    __u64 last_event;
    struct atlas_lifetime_provider provider;
    struct atlas_kio_receipt receipt;
    __u32 phase,bound,nonfresh,initialized;
};
int atlas_lifetime_init(struct atlas_lifetime_core *,const __u8 boot[16]);
int atlas_lifetime_claim(struct atlas_lifetime_core *,const struct atlas_lifetime_provider *,
    const __u8 image[32],const __u8 map[32],const __u8 session[16],struct atlas_lifetime_ticket *);
int atlas_lifetime_step(struct atlas_lifetime_core *,const struct atlas_lifetime_ticket *,enum atlas_lifetime_phase);
/* Re-observe actual isolation/reset immediately before effectful load. */
int atlas_lifetime_verify_asserted(struct atlas_lifetime_core *,const struct atlas_lifetime_ticket *);
int atlas_lifetime_bind(struct atlas_lifetime_core *,const struct atlas_lifetime_ticket *,struct atlas_kio_pins *);
int atlas_lifetime_observe(struct atlas_lifetime_core *,const struct atlas_lifetime_ticket *,struct atlas_kio_snapshot *);
int atlas_lifetime_read(struct atlas_lifetime_core *,const struct atlas_lifetime_ticket *,__u32,__u32,__u32 *);
int atlas_lifetime_write(struct atlas_lifetime_core *,const struct atlas_lifetime_ticket *,__u32,__u32,__u32);
void atlas_lifetime_fence(struct atlas_lifetime_core *,const struct atlas_lifetime_ticket *);
int atlas_lifetime_detach(struct atlas_lifetime_core *,const struct atlas_lifetime_ticket *);
int atlas_lifetime_retire(struct atlas_lifetime_core *,const struct atlas_lifetime_ticket *);
#endif
