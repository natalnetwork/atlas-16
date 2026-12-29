#ifndef ATLAS_NE2000_LIFETIME_H
#define ATLAS_NE2000_LIFETIME_H
#include <stdint.h>
/* Source-only Linux provisioning helper. Directory FD must designate
 * a dedicated private directory on a trusted durable non-rollback
 * filesystem, exclusively tied to this physical board. No MMIO,
 * authority grants, peer reset proof, or live networking. */
typedef enum {ATLAS_NE_LIFE_OK=0,ATLAS_NE_LIFE_INVALID,ATLAS_NE_LIFE_BUSY,
    ATLAS_NE_LIFE_IO,ATLAS_NE_LIFE_UNCERTAIN,ATLAS_NE_LIFE_EXHAUSTED} atlas_ne_lifetime_result;
/* Explicit one-time provisioning only for a genuinely fresh ledger.
 * last_reserved is the known trusted previous high water; a lost or
 * restored ledger must NEVER be initialized as zero to circumvent it. */
atlas_ne_lifetime_result atlas_ne_lifetime_provision(int directory_fd,uint64_t last_reserved);
/* Allocate and durably reserve a nonzero lifetime. Output stays zero
 * on every failure, including uncertainty after attempted rename.
 * Do not release hardware reset from a failed allocation. */
atlas_ne_lifetime_result atlas_ne_lifetime_allocate(int directory_fd,uint64_t *lifetime);
#endif
