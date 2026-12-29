#ifndef ATLAS_NE2000_BULK_SERVICE_H
#define ATLAS_NE2000_BULK_SERVICE_H
#include "atlas_ne2000_bus_guard.h"
#include "atlas_ne2000_frame_service.h"
/* Typed host interface for the actual separate authorized bulk lanes.
 * No physical MMIO, credential/lease allocation, supervisor control,
 * peer-proof generation, socket or external link side effect here.
 * All callbacks must be bounded and independently authorize the
 * actual accepting/request and consuming/reader edges for this ID. */
typedef enum {ATLAS_NE_BULK_STAGE=0,ATLAS_NE_BULK_CONTROL,ATLAS_NE_BULK_TX} atlas_ne_bulk_lane;
typedef struct {atlas_ne_lease_id id;bool authorized,stage_stopped;} atlas_ne_bulk_observation;
typedef struct {
    atlas_ne_bulk_lane lane;
    uint8_t op;
    uint64_t key;
    uint16_t length,index;
    uint32_t data;
    uint8_t be;
    bool ok;
} atlas_ne_bulk_request;
typedef struct {
    atlas_ne_lease_id id; /* exact reader identity, hardware qualifies echo */
    atlas_ne_bulk_lane lane;
    uint8_t op,status;
    uint64_t key;
    uint16_t length,index;
    uint32_t data;
    uint8_t be,code,transport;
    bool ok,local_error,descriptor_valid,word_fault,release_ready,complete_ready,last;
    uint64_t descriptor_ticket;
    uint16_t descriptor_length;
} atlas_ne_bulk_reply;
typedef struct {
    void *context;
    bool (*observe)(void*,atlas_ne_bulk_observation*);
    atlas_ne_bus_result (*offer)(void*,const atlas_ne_lease_id*,const atlas_ne_bulk_request*);
    atlas_ne_bus_result (*peek)(void*,const atlas_ne_lease_id*,atlas_ne_bulk_lane,atlas_ne_bulk_reply*);
    atlas_ne_bus_result (*consume)(void*,const atlas_ne_lease_id*,const atlas_ne_bulk_reply*);
} atlas_ne_bulk_provider;
/* OK offer = actual request edge; OK peek = exact held response, no
 * consumption; OK consume = exact accepted ready edge. A definitive
 * REFUSED has no effect; UNCERTAIN never retries. Provider must compare
 * held response again at consume and preserve all three identities.
 * stage_stopped denotes trusted complete stage run/stop proof, not
 * raw remote ready or a request to stop. Caller/supervisor arranges it. */
typedef enum {
    ATLAS_NE_BULK_IDLE=0,ATLAS_NE_BULK_RX_BEGIN,ATLAS_NE_BULK_RX_WORD,
    ATLAS_NE_BULK_RX_SEAL,ATLAS_NE_BULK_RX_STOP,ATLAS_NE_BULK_RX_LAUNCH,
    ATLAS_NE_BULK_RX_DONE,ATLAS_NE_BULK_TX_QUERY,ATLAS_NE_BULK_TX_WORD,
    ATLAS_NE_BULK_TX_RELEASE,ATLAS_NE_BULK_TX_HANDOFF,ATLAS_NE_BULK_TX_COMPLETE,
    ATLAS_NE_BULK_TX_DONE,ATLAS_NE_BULK_FAULT
} atlas_ne_bulk_state;
typedef enum {ATLAS_NE_BULK_NONE=0,ATLAS_NE_BULK_AUTHORITY,ATLAS_NE_BULK_NO_ACCEPT,
    ATLAS_NE_BULK_TRANSPORT,ATLAS_NE_BULK_PROTOCOL,ATLAS_NE_BULK_DEADLINE,
    ATLAS_NE_BULK_REJECTED,ATLAS_NE_BULK_REENTRANT} atlas_ne_bulk_fault;
typedef struct {uint64_t frame;uint16_t length;bool local_error;uint8_t code,transport;} atlas_ne_bulk_rx_result;
typedef struct {atlas_ne_tx_disposition disposition;atlas_ne_tx_descriptor descriptor;} atlas_ne_bulk_tx_result;
typedef struct {
    atlas_ne_bulk_provider provider;
    atlas_ne_lease_id id;
    atlas_ne_bulk_state state;
    atlas_ne_bulk_fault fault;
    bool initialized,busy,handoff_copied,rx_stage_blocked;
    uint64_t rx_high,tx_high;
    uint32_t remaining;
    uint16_t length,index;
    uint8_t frame[ATLAS_NE_MAX_FRAME];
    atlas_ne_bulk_rx_result rx;
    atlas_ne_bulk_tx_result tx;
    atlas_ne_tx_outcome outcome;
} atlas_ne_bulk_service;
/* Zero-initialize once in freshly provisioned exclusive owner context.
 * No reset/rebind or replay after fault. No public HPS register address. */
bool atlas_ne_bulk_init(atlas_ne_bulk_service*,const atlas_ne_bulk_provider*,atlas_ne_lease_id);
bool atlas_ne_bulk_queue_rx(atlas_ne_bulk_service*,const uint8_t*,uint16_t,uint32_t);
bool atlas_ne_bulk_start_tx(atlas_ne_bulk_service*,uint32_t);
atlas_ne_bulk_state atlas_ne_bulk_step(atlas_ne_bulk_service*);
bool atlas_ne_bulk_get_rx(atlas_ne_bulk_service*,atlas_ne_bulk_rx_result*);
bool atlas_ne_bulk_get_tx(atlas_ne_bulk_service*,atlas_ne_bulk_tx_result*);
/* Copy exactly once after actual TX RELEASE; caller may report exactly
 * one definitive local outcome, or uncertainty (sticky, no completion). */
bool atlas_ne_bulk_copy_tx(atlas_ne_bulk_service*,uint8_t*,uint16_t,atlas_ne_tx_descriptor*);
bool atlas_ne_bulk_record_tx(atlas_ne_bulk_service*,uint64_t,atlas_ne_tx_outcome);
#endif
