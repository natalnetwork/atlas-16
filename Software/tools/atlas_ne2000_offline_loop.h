#ifndef ATLAS_NE2000_OFFLINE_LOOP_H
#define ATLAS_NE2000_OFFLINE_LOOP_H
#include "atlas_ne2000_frame_service.h"
/* Offline in-memory diagnostic loopback; no physical wire/sockets.
 * TRANSFERRED means only queue-to-RX-service ownership, not actual RX success. One
 * immutable accepted frame may wait while its local TX completion retires.
 * Callers serialize all operations under the same externally held lease. */
typedef enum {ATLAS_NE_LOOP_REFUSED=0,ATLAS_NE_LOOP_QUEUED,ATLAS_NE_LOOP_TRANSFERRED,
              ATLAS_NE_LOOP_BUSY,ATLAS_NE_LOOP_EMPTY,ATLAS_NE_LOOP_FAULT} atlas_ne_loop_result;
typedef struct {
    uint64_t generation,session,high_ticket,ticket;
    uint16_t length;
    bool occupied,faulted;
    uint8_t bytes[ATLAS_NE_MAX_FRAME];
} atlas_ne_offline_loop;
bool atlas_ne_loop_init(atlas_ne_offline_loop*,uint64_t generation,uint64_t session);
/* Prefer this start guard for the serialized producer. It does not start a
 * second TX while the one diagnostic receive queue is occupied. */
bool atlas_ne_loop_start_tx(atlas_ne_offline_loop*,atlas_ne_frame_service*,uint64_t generation,uint64_t session,uint32_t budget);
atlas_ne_loop_result atlas_ne_loop_from_tx(atlas_ne_offline_loop*,atlas_ne_frame_service*,uint64_t generation,uint64_t session);
atlas_ne_loop_result atlas_ne_loop_to_rx(atlas_ne_offline_loop*,atlas_ne_frame_service*,uint64_t generation,uint64_t session,uint32_t budget);
#endif
