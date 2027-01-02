#ifndef ATLAS_APP_STATE_CODEC_H
#define ATLAS_APP_STATE_CODEC_H
#include <stddef.h>
#include <stdint.h>

/* Pure typed conversion of an already coherent, immutable committed
 * state. Not a capture, authentication, MMIO, or file-write API.
 * The executable bytes must be independently provided; exact SHA-256
 * selects one supported schema, not the snapshot's provenance.
 */
enum atlas_app_state_status {
    AASC_OK=0,AASC_ARGUMENT=1,AASC_IMAGE=2,AASC_HASH=3,AASC_LAYOUT=4,
    AASC_RANGE=5,AASC_RELATION=6,AASC_CACHE=7
};
enum atlas_app_state_kind {AASC_SHEET=1,AASC_DATABASE=2};
typedef struct {
    uint8_t status,kind,length,reserved;
    uint8_t data[62];
} atlas_app_state_result;
/* Bytewise little-endian state image of 64 local words then app heap.
 * On failure all fields except status are zero, no partial output.
 * Neither input is modified. Result is returned by value, no
 * caller-supplied output pointer or output aliasing.
 */
atlas_app_state_result atlas_app_state_encode(const void *image,size_t image_size,
                                             const void *state,size_t state_size);

/* Canonical file -> candidate typed state. No publication, capture or
 * authority to write guest memory. Scratch/locals are zeroed; formulas
 * are independently re-evaluated. Exact known image selects the
 * profile and literal pool. On failure all bytes except status zero. */
typedef struct {
    uint8_t status,kind;
    uint16_t length;
    uint8_t data[298];
} atlas_app_restore_result;
atlas_app_restore_result atlas_app_state_decode(const void *image,size_t image_size,
                                               const void *payload,size_t payload_size);
#endif
