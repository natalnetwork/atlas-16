#ifndef ATLAS_OFFICE_OPEN_WIRE_H
#define ATLAS_OFFICE_OPEN_WIRE_H
#include "atlas_office_ingest.h"

/* Private ADC1/ADR1 version 3: read-only typed Office restore direction.
 * Existing 564/124 sizes, five bounded 60-byte chunks. No generic
 * native address/file name in a packet, no guest minting of authority.
 * Caller obtains canonical file bytes from an independently guarded
 * read of the exact current receipt and pins executable/ROM/profile. */
enum atlas_office_open_scope { AOO_NONE,AOO_CHUNK,AOO_COMMIT,AOO_DELIVERED,AOO_DRAINING };
enum atlas_office_open_phase { AOO_EMPTY,AOO_SEND,AOO_COMPLETE,AOO_COMMIT_REPLY,AOO_REVOKED,AOO_CONSUMED };
typedef struct {
    atlas_fwr_ingress ingress;
    atlas_fwr_receipt receipt;
    uint8_t rom[32];
    uint32_t transport_epoch,version,offset,candidate_crc;
    uint16_t session,freeze_epoch,total,count;
    uint8_t profile,scope,mode,old_bank,current_bank,exclusive,receiving,scrubbed,crc_verified;
} atlas_office_open_observed;
typedef struct {
    void *context;
    int (*observe)(void *,atlas_office_open_observed *);
} atlas_office_open_provider;
typedef struct {
    uint32_t version,candidate_crc;
    uint16_t session,freeze_epoch,length;
    uint8_t kind,old_bank,current_bank;
} atlas_office_open_result;
typedef struct atlas_office_open_wire atlas_office_open_wire;
/* Exact accepted image and canonical payload must match the fixed profile.
 * Returned object is an immutable typed candidate, not native authority. */
uint16_t atlas_office_open_wire_prepare(const atlas_fwr_ingress *,const atlas_fwr_receipt *,uint32_t epoch,
    uint8_t profile,const uint8_t rom[32],const void *image,size_t image_size,const void *payload,size_t payload_size,
    const atlas_office_open_provider *,atlas_office_open_wire **);
int atlas_office_open_wire_exchange(atlas_office_open_wire *,const void *,size_t,void *,size_t);
/* Outer supervisor proves exact mailbox idle before taking actual native
 * delivered state. No bytes, pointer or storage result are returned. */
uint16_t atlas_office_open_wire_take(atlas_office_open_wire *,atlas_office_open_result *);
int atlas_office_open_wire_phase_get(const atlas_office_open_wire *);
void atlas_office_open_wire_revoke(atlas_office_open_wire *);
void atlas_office_open_wire_close(atlas_office_open_wire *);
#endif
