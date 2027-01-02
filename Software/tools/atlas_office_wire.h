#ifndef ATLAS_OFFICE_WIRE_H
#define ATLAS_OFFICE_WIRE_H
#include "atlas_office_ingest.h"

/* Private ADC1/ADR1 version 2, existing AFSB 564/124 frame sizes.
 * No public FWR opcodes, native memory addresses or physical access.
 * The provider independently verifies exact ROM, native role, profile,
 * protected source lifetime, current owner, ingress and receipt. */
enum atlas_office_wire_scope {
    AOW_NONE,AOW_CAPTURE,AOW_RELEASE,AOW_DELIVERED,AOW_DRAINING
};
enum atlas_office_wire_phase {
    AOW_EMPTY,AOW_RECEIVE,AOW_SEALED,AOW_RELEASE_REPLY,AOW_REVOKED
};
typedef struct {
    atlas_fwr_ingress ingress;
    atlas_fwr_receipt receipt;
    uint8_t rom[32];
    uint32_t transport_epoch,version,offset;
    uint16_t session,freeze_epoch,total,count;
    uint8_t profile,scope,mode,bank,marker,frozen,exclusive,scrubbed;
} atlas_office_wire_observed;
typedef struct {
    void *context;
    int (*observe)(void *,atlas_office_wire_observed *);
} atlas_office_wire_provider;
typedef struct {
    uint32_t version;
    uint16_t session,freeze_epoch;
    uint8_t kind,length;
    uint8_t digest[32],data[62];
} atlas_office_wire_result;
typedef struct atlas_office_wire atlas_office_wire;
uint16_t atlas_office_wire_open(const atlas_fwr_ingress *,const atlas_fwr_receipt *,
    uint32_t transport_epoch,uint8_t profile,const uint8_t rom[32],
    const atlas_office_wire_provider *,atlas_office_wire **);
/* 0: canonical ADR1 v2 reply. Failure permanently revokes and does
 * not alter the caller's output. Callback/route is serialized. */
int atlas_office_wire_exchange(atlas_office_wire *,const void *,size_t,void *,size_t);
/* Only exact independently observed delivery after source scrub
 * unlocks the typed canonical result. Raw witness never returned.
 * An outer supervisor must prove exact AFSB idle before calling. */
uint16_t atlas_office_wire_take(atlas_office_wire *,atlas_office_wire_result *);
int atlas_office_wire_phase_get(const atlas_office_wire *);
void atlas_office_wire_revoke(atlas_office_wire *);
void atlas_office_wire_close(atlas_office_wire *);
#endif
