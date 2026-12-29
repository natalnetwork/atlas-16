#ifndef ATLAS_NE2000_PACKET_RUNNER_H
#define ATLAS_NE2000_PACKET_RUNNER_H
#include "atlas_ne2000_host_driver.h"
/* Offline portable operation runner; no authorization, timeout clock, MMIO,
 * socket or supervisor. Caller must hold a continuous exclusive ingress
 * lease and provide its nonzero immutable generation/session on EVERY step.
 * Bus provider enforces actual authorization on each transaction.
 */
typedef enum {
    ATLAS_NE_RUN_IDLE=0, ATLAS_NE_RUN_BEGIN, ATLAS_NE_RUN_WAIT,
    ATLAS_NE_RUN_ACK, ATLAS_NE_RUN_ACK_CHECK, ATLAS_NE_RUN_DONE, ATLAS_NE_RUN_FAULT
} atlas_ne_run_state;
typedef struct {
    atlas_ne_run_state state;
    uint64_t generation, session;
    uint32_t steps_remaining;
    atlas_ne_packet_request request;
    atlas_ne_packet_view reply;
    atlas_ne_result error;
} atlas_ne_packet_runner;
/* Zero-initialize once in a trusted, freshly acquired ownership context.
 * Successful DONE may start a subsequent request in that same context;
 * FAULT is sticky, never a request replay or implicit recovery.
 */
bool atlas_ne_runner_begin(atlas_ne_packet_runner*,uint64_t generation,uint64_t session,
                           const atlas_ne_packet_request*,uint32_t step_budget);
atlas_ne_run_state atlas_ne_runner_step(atlas_ne_packet_runner*,const atlas_ne_bus*,
                                        uint64_t generation,uint64_t session);
bool atlas_ne_runner_result(const atlas_ne_packet_runner*,atlas_ne_packet_response*);
#endif
