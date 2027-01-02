#ifndef ATLAS_ATC1_LOADER_H
#define ATLAS_ATC1_LOADER_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#define ATLAS_ATC1_WORDS 32768u
#define ATLAS_ATC1_CAPABILITY UINT32_C(0x41544331)
enum atlas_atc1_phase {ATC1_EMPTY,ATC1_WRITING,ATC1_VERIFYING,ATC1_HASHED,
                      ATC1_COMMITTED,ATC1_RUNNING,ATC1_FAILED};
enum atlas_atc1_opcode {ATC1_HALT=1,ATC1_BEGIN=2,ATC1_WRITE_WORD=3,
                       ATC1_CHECK_WORD=4,ATC1_COMMIT=5,ATC1_RUN=6};
enum atlas_atc1_flag {
 ATC1_LEASE=1u,ATC1_CLASSIC=2u,ATC1_REQ_READY=4u,ATC1_RSP_VALID=8u,
 ATC1_HOLD=16u,ATC1_BLOCKED=32u,ATC1_IMAGE_READY=64u,ATC1_LOAD_ACTIVE=128u,
 ATC1_VERIFY_PENDING=256u,ATC1_LOADER_FAULT=512u,ATC1_VERIFIED_PIN=1024u
};
typedef struct {
 uint32_t capability,epoch,sequence,phase,pages,written,verified,flags;
 uint64_t lease_id;
 uint8_t trusted_digest[32],verified_digest[32];
} atlas_atc1_snapshot;
typedef struct {
 uint32_t opcode,epoch,sequence,pages,address;
 uint16_t word;
 uint8_t digest[32];
} atlas_atc1_request;
typedef struct {uint32_t epoch,sequence,code;uint16_t word;} atlas_atc1_response;
typedef struct {
 void *context;
 int (*observe)(void *,atlas_atc1_snapshot *);
 /* Submit once; return pending reply, do not acknowledge it. */
 int (*submit)(void *,const atlas_atc1_request *,atlas_atc1_response *);
 int (*read_reply)(void *,atlas_atc1_response *);
 int (*acknowledge)(void *,const atlas_atc1_response *);
 int (*heartbeat)(void *);
 void (*revoke)(void *);
} atlas_atc1_io;
typedef struct {
 uint64_t lease_id;
 uint32_t epoch,sequence,words;
 uint8_t digest[32];
 bool running;
} atlas_atc1_receipt;
enum atlas_atc1_result {ATC1_OK,ATC1_BAD_INPUT,ATC1_REVOKE_REQUESTED};
/* Independent supervisor must supply lease ID and authorized digest,
 * never an untrusted image manifest. No aperture addresses, mapping,
 * reset, grant, or retry. On success caller retains the lease. On
 * ambiguity, terminal revoke is requested once, not certified. */
enum atlas_atc1_result atlas_atc1_load(const atlas_atc1_io *,uint64_t,
 const uint8_t *,size_t,const uint8_t expected[32],bool,atlas_atc1_receipt *);
#endif
