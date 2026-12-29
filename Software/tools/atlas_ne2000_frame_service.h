#ifndef ATLAS_NE2000_FRAME_SERVICE_H
#define ATLAS_NE2000_FRAME_SERVICE_H
#include "atlas_ne2000_lane_service.h"
#define ATLAS_NE_MIN_FRAME 60u
#define ATLAS_NE_MAX_FRAME 1514u
/* One serialized frame service per freshly established, uniquely owned
 * session. Owns the sole command/view token counters; no physical access. */
typedef enum {ATLAS_NE_FRAME_IDLE=0,ATLAS_NE_FRAME_RX_BEGIN,ATLAS_NE_FRAME_RX_BYTE,
              ATLAS_NE_FRAME_RX_COMMIT,ATLAS_NE_FRAME_RX_RESULT,ATLAS_NE_FRAME_RX_ACK,
              ATLAS_NE_FRAME_RX_DONE,ATLAS_NE_FRAME_TX_DESCRIPTOR,ATLAS_NE_FRAME_TX_READ,
              ATLAS_NE_FRAME_TX_BYTE,ATLAS_NE_FRAME_TX_RELEASE,ATLAS_NE_FRAME_TX_HANDOFF,
              ATLAS_NE_FRAME_TX_COMPLETE,ATLAS_NE_FRAME_TX_DONE,ATLAS_NE_FRAME_FAULT} atlas_ne_frame_state;
typedef enum {ATLAS_NE_RX_REJECTED=0,ATLAS_NE_RX_TERMINAL=1} atlas_ne_rx_disposition;
typedef struct {
    atlas_ne_rx_disposition disposition;
    uint64_t sequence;
    uint8_t code,reason;             /* real NIC result if TERMINAL */
    bool commit_accepted;
} atlas_ne_rx_result;
typedef enum {ATLAS_NE_TX_NO_DESCRIPTOR=0,ATLAS_NE_TX_LOCAL_SUCCESS,ATLAS_NE_TX_LOCAL_FAILURE} atlas_ne_tx_disposition;
typedef enum {ATLAS_NE_TX_DEFINITE_SUCCESS=0,ATLAS_NE_TX_DEFINITE_FAILURE,ATLAS_NE_TX_UNCERTAIN} atlas_ne_tx_outcome;
typedef struct {uint64_t ticket;uint16_t length;} atlas_ne_tx_descriptor;
typedef struct {atlas_ne_tx_disposition disposition;atlas_ne_tx_descriptor descriptor;} atlas_ne_tx_result;
typedef struct {
    atlas_ne_lane_service lanes;
    atlas_ne_frame_state state;
    uint64_t generation,session,rx_sequence;
    uint32_t remaining;
    uint16_t length,index;
    uint8_t frame[ATLAS_NE_MAX_FRAME];
    atlas_ne_rx_result rx_result;
    atlas_ne_tx_result tx_result;
    atlas_ne_tx_outcome tx_outcome;
} atlas_ne_frame_service;
bool atlas_ne_frame_init(atlas_ne_frame_service*,uint64_t generation,uint64_t session);
/* Copies one FCS-free Ethernet frame of 60..1514 bytes. No retry; result
 * is available only after exact RX result ACK or known descriptor rejection. */
bool atlas_ne_frame_queue_rx(atlas_ne_frame_service*,const uint8_t*,uint16_t length,uint32_t step_budget);
/* TX only gathers and releases immutable local snapshot. No socket/sink is
 * invoked; a separate trusted provider must fence any external side effect.
 * It may copy the handoff and record exactly one definitive result, or
 * UNCERTAIN (sticky fail closed, no completion). */
bool atlas_ne_frame_start_tx(atlas_ne_frame_service*,uint32_t step_budget);
bool atlas_ne_frame_copy_tx(const atlas_ne_frame_service*,uint64_t generation,uint64_t session,
                            uint8_t*destination,uint16_t capacity,atlas_ne_tx_descriptor*);
bool atlas_ne_frame_record_tx(atlas_ne_frame_service*,uint64_t generation,uint64_t session,uint64_t ticket,atlas_ne_tx_outcome);
bool atlas_ne_frame_get_tx(const atlas_ne_frame_service*,atlas_ne_tx_result*);
atlas_ne_frame_state atlas_ne_frame_step(atlas_ne_frame_service*,const atlas_ne_bus*,uint64_t generation,uint64_t session);
bool atlas_ne_frame_get_rx(const atlas_ne_frame_service*,atlas_ne_rx_result*);
#endif
