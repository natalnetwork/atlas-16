#ifndef ATLAS_HPS_TRANSPORT_CORE_H
#define ATLAS_HPS_TRANSPORT_CORE_H
#include "atlas_hps_transport_uapi.h"
#ifdef __KERNEL__
#include <linux/stddef.h>
#else
#include <stddef.h>
#endif
/* Protected kernel-only flags, not available as user-supplied values.
 * Reset-event provenance originates in the actual configuration owner;
 * neither an AFSM bit nor this object mints it. */
enum {
    ATLAS_KIO_EXCLUSIVE=1u,ATLAS_KIO_IMAGE_PINNED=2u,ATLAS_KIO_MAP_PINNED=4u,
    ATLAS_KIO_RESET_PROVEN=8u,ATLAS_KIO_BRIDGE_LIVE=16u,ATLAS_KIO_WATCHDOG_LIVE=32u,
    ATLAS_KIO_BOOT_PINNED=64u,ATLAS_KIO_FRESH_RESET=128u,
    ATLAS_KIO_REQUIRED=127u
};
enum atlas_kio_result {ATLAS_KIO_OK,ATLAS_KIO_INVALID,ATLAS_KIO_DENIED,ATLAS_KIO_FAULT,ATLAS_KIO_NOTTY,ATLAS_KIO_USER_FAULT};
struct atlas_kio_pins {__u8 kernel_boot[16],bitstream[32],qsys_map[32];};
struct atlas_kio_snapshot {struct atlas_kio_receipt receipt;__u32 flags;};
struct atlas_kio_backend {
    void *context;
    int (*observe)(void *,struct atlas_kio_snapshot *);
    /* Real provider exclusively owns the mapped exact resources. One
     * bounded, ordered full-word call; a failure is ambiguous, not retry. */
    int (*read32)(void *,__u32 port,__u32 word,__u32 *);
    int (*write32)(void *,__u32 port,__u32 word,__u32 value);
    /* Independent emergency escape path; request only, not drain proof. */
    void (*revoke)(void *);
};
struct atlas_continuity_policy;
struct atlas_kio_core {
    struct atlas_kio_pins pins;
    struct atlas_kio_backend backend;
    struct atlas_kio_receipt receipt;
    const void *file_token;
    __u32 state,seen_nonfresh,profile;
    struct atlas_continuity_policy *continuity; /* private, exclusive per-event storage */
};
/* Kernel wrapper must own an exclusive lifecycle and its mutex across
 * every call, check process credentials on each operation, and pass the
 * actual kernel-owned file token (never taken from the ioctl request).
 * Buffers passed to dispatch are exact, aligned kernel copies. It never
 * touches user pointers. Copy-out failure requires reply_lost().
 * A new core is legal only after newly witnessed coordinated reset. */
int atlas_kio_core_init(struct atlas_kio_core *,const struct atlas_kio_pins *,const struct atlas_kio_backend *);
/* Profile is derived by the trusted registration from its exact pinned
 * resource map, NOT a user argument or live version autodetection.
 * V4 requires fresh zero-initialized policy storage owned by this core. */
int atlas_kio_core_init_profile(struct atlas_kio_core *,const struct atlas_kio_pins *,const struct atlas_kio_backend *,__u32 profile,struct atlas_continuity_policy *);
int atlas_kio_core_open(struct atlas_kio_core *,const void *file_token);
int atlas_kio_core_dispatch(struct atlas_kio_core *,const void *file_token,unsigned long ioctl_cmd,void *buffer,size_t size);
/* The wrapper supplies validated credential/process admission and user
 * copy callbacks. Output-copy failure after a possibly effectful read
 * (e.g. data FIFO cursor) permanently fences; never retry the ioctl. */
struct atlas_kio_copy {
    void *context;
    int (*from_user)(void *,void *,size_t);
    int (*to_user)(void *,const void *,size_t);
};
int atlas_kio_core_user_call(struct atlas_kio_core *,const void *file_token,int authorized,
    unsigned long ioctl_cmd,const struct atlas_kio_copy *);
/* Removal even before a first open requests independent revoke once. */
void atlas_kio_core_shutdown(struct atlas_kio_core *);
void atlas_kio_core_reply_lost(struct atlas_kio_core *,const void *file_token);
void atlas_kio_core_close(struct atlas_kio_core *,const void *file_token);
#endif
