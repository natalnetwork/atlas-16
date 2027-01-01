#ifndef ATLAS_ATB2_LOADER_H
#define ATLAS_ATB2_LOADER_H
#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>
#define ATLAS_ATB2_WORDS 90112u
/* Exclusive, authenticated, full-width and ordered ATB2 plus the separate
 * AFSM lease heartbeat. No physical map, discovery, reset, or retries. */
typedef struct {
 void *context;
 int (*read32)(void *,unsigned,uint32_t *);
 int (*write32)(void *,unsigned,uint32_t);
 int (*heartbeat)(void *);
 void (*revoke)(void *);
} atlas_atb2_io;
typedef struct {uint32_t epoch,next_sequence,words;uint8_t digest[32];bool running;} atlas_atb2_receipt;
enum atlas_atb2_result {ATB2_OK=0,ATB2_BAD_INPUT=1,ATB2_REVOKE_REQUESTED=2};
/* Image and pin are copied/validated before any device access. Pin must
 * originate independently from the authenticated clock/bitstream profile.
 * Eight pages only. RUN is explicit; failure after accessing transport
 * requests terminal revoke, never certifies physical hold/drain. */
enum atlas_atb2_result atlas_atb2_load(const atlas_atb2_io *,const uint8_t *,size_t,
 const uint8_t expected[32],bool run,atlas_atb2_receipt *);
#endif
