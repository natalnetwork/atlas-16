#ifndef ATLAS_NE2000_HOST_DRIVER_H
#define ATLAS_NE2000_HOST_DRIVER_H
/* MIT. Portable protected-relative transport only: no physical MMIO,
 * privilege management, peer proof, sockets, retry or Linux daemon.
 * Each exchange must perform one full-word request and consume its
 * response. The trusted ingress provider, not this code, authorizes.
 */
#include <stdbool.h>
#include <stdint.h>
typedef enum {
    ATLAS_NE_BUS_OK=0, ATLAS_NE_BUS_REFUSED=1, ATLAS_NE_BUS_UNCERTAIN=2
} atlas_ne_bus_result;
typedef struct {
    void *context;
    atlas_ne_bus_result (*exchange)(void *context,bool write,uint8_t offset,
        uint32_t write_data,uint32_t *read_data);
} atlas_ne_bus;
typedef enum {
    ATLAS_NE_OK=0, ATLAS_NE_REFUSED=1, ATLAS_NE_UNCERTAIN=2, ATLAS_NE_INVALID=3
} atlas_ne_result;
typedef struct {
    uint32_t data; uint16_t index; uint8_t op;
    uint64_t token,session; uint8_t lane;
} atlas_ne_packet_request;
typedef struct {
    uint32_t data; uint16_t index; uint8_t op;
    uint64_t token,session; uint8_t lane,result; bool accepted;
} atlas_ne_packet_response;
typedef struct {
    uint8_t state; bool has_request,response_valid;
    atlas_ne_packet_request request;
    atlas_ne_packet_response response;
} atlas_ne_packet_view;
typedef struct { uint64_t epoch,id,argument; uint8_t op; } atlas_ne_admin_key;
typedef struct {
    atlas_ne_admin_key key; uint64_t next_epoch,session,ticket;
    uint8_t result,status;
} atlas_ne_admin_reply;
typedef struct {
    uint64_t lifetime,generation,last_id;
    uint8_t state; bool response_valid,ingress_locked;
    atlas_ne_admin_key key; atlas_ne_admin_reply response;
} atlas_ne_admin_view;
atlas_ne_result atlas_ne_packet_encode(const atlas_ne_packet_request*,uint32_t words[6]);
atlas_ne_result atlas_ne_packet_decode(const uint32_t words[6],atlas_ne_packet_request*);
atlas_ne_result atlas_ne_packet_response_decode(const uint32_t words[6],atlas_ne_packet_response*);
atlas_ne_result atlas_ne_admin_key_decode(const uint32_t words[7],atlas_ne_admin_key*);
atlas_ne_result atlas_ne_admin_reply_decode(const uint32_t words[13],atlas_ne_admin_reply*);
atlas_ne_result atlas_ne_probe(const atlas_ne_bus*,bool admin);
atlas_ne_result atlas_ne_packet_submit(const atlas_ne_bus*,const atlas_ne_packet_request*);
atlas_ne_result atlas_ne_packet_capture(const atlas_ne_bus*,atlas_ne_packet_view*);
atlas_ne_result atlas_ne_packet_ack(const atlas_ne_bus*,const atlas_ne_packet_view*);
/* Local LOST bookkeeping only; adapter requires greater accepted session,
 * actual drain, no response and protected ingress. Not external recovery. */
atlas_ne_result atlas_ne_packet_recover_local(const atlas_ne_bus*);
atlas_ne_result atlas_ne_admin_offer(const atlas_ne_bus*,uint64_t epoch,uint64_t argument,uint64_t expected_last,uint8_t op);
atlas_ne_result atlas_ne_admin_capture(const atlas_ne_bus*,atlas_ne_admin_view*);
atlas_ne_result atlas_ne_admin_retire(const atlas_ne_bus*,const atlas_ne_admin_view*);
#endif
