#ifndef ATLAS_NE2000_LANE_SERVICE_H
#define ATLAS_NE2000_LANE_SERVICE_H
#include "atlas_ne2000_packet_runner.h"
/* One serialized owner for all five lane token namespaces in a freshly
 * established session. No live I/O or authorization provisioning. A trusted
 * external provider must enforce continuity on each bus callback. */
typedef enum {ATLAS_NE_LANE_IDLE=0,ATLAS_NE_LANE_COMMAND,ATLAS_NE_LANE_VIEW,
              ATLAS_NE_LANE_DONE,ATLAS_NE_LANE_FAULT} atlas_ne_lane_state;
typedef struct {
    bool accepted;                  /* definitive lane verdict, not Ethernet success */
    uint8_t verdict;                /* command code 1/2; view 0 */
    uint32_t words[3];              /* released validated view only */
} atlas_ne_lane_result;
typedef struct {
    atlas_ne_lane_state state;
    uint64_t generation,session,highwater[5],token,expected_key;
    uint16_t expected_index;
    uint32_t remaining,words[4];
    uint8_t lane,phase,index,word_count,verdict;
    atlas_ne_packet_runner runner;
    atlas_ne_lane_result result;
} atlas_ne_lane_service;
/* Caller zero-initializes and establishes a genuinely fresh session once.
 * Do not reset the object to reuse tokens in an active session. */
bool atlas_ne_lane_init(atlas_ne_lane_service*,uint64_t generation,uint64_t session);
/* Word command: lane 0 RX (4 words), lane 1 TX (3 words). Result code 2 is
 * a known peer rejection and is explicitly ACKed; code 3 faults. */
bool atlas_ne_lane_command(atlas_ne_lane_service*,unsigned lane,const uint32_t*,unsigned count,uint32_t budget);
/* View 2: exact RX sequence; view 3: expected_key=0 to discover descriptor
 * or nonzero to demand exact ticket; view 4: exact TX ticket/index.
 * No RELEASE until the complete current payload passes identity/bounds. */
bool atlas_ne_lane_view(atlas_ne_lane_service*,unsigned lane,uint64_t expected_key,uint16_t expected_index,uint32_t budget);
atlas_ne_lane_state atlas_ne_lane_step(atlas_ne_lane_service*,const atlas_ne_bus*,uint64_t generation,uint64_t session);
bool atlas_ne_lane_get(const atlas_ne_lane_service*,atlas_ne_lane_result*);
#endif
