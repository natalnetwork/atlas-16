#ifndef ATLAS_SD_BOOT_RECEIPT_H
#define ATLAS_SD_BOOT_RECEIPT_H
#include <stddef.h>
#include <stdint.h>
/* Source-only future boot/card receipt. No I/O, no authentication and
 * no grant. Facts must be observed at the actual pinned boot source;
 * this portable state machine does not establish that provenance. */
#define ASBR_WIRE_BYTES 128u
enum { ASBR_KERNEL_PIN=1u,ASBR_DTB_PIN=2u,ASBR_MEDIA_QUIESCENT=4u,
       ASBR_FRESH_CHALLENGE=8u,ASBR_REQUIRED=15u };
struct asbr_observation {
    uint32_t controller,partition,sector_bytes,is_sd;
    uint64_t sectors;
    uint32_t cid[4]; /* U-Boot raw CID response words, not host byte order */
};
struct asbr_state {
    unsigned next,failed,used;
    struct asbr_observation pinned;
};
struct asbr_card {
    uint8_t cid[16];
    uint64_t sectors;
};
/* Observe exactly kernel-before, kernel-after, DTB-before, DTB-after (0..3). */
int asbr_observe(struct asbr_state *,unsigned,const struct asbr_observation *);
int asbr_make(struct asbr_state *,uint8_t *,size_t,const uint8_t[16],const uint8_t[32],const uint8_t[32],unsigned);
int asbr_validate(const uint8_t *,size_t,const uint8_t[16],const uint8_t[32],const uint8_t[32],struct asbr_card *);
#endif
