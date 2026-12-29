#ifndef ATLAS_NE2000_AUTHORITY_OBSERVER_H
#define ATLAS_NE2000_AUTHORITY_OBSERVER_H
#include "atlas_ne2000_bus_guard.h"
/* Portable client of the separate protected relative observer aperture.
 * Neither observes raw MMIO nor authorizes packet access. Caller supplies
 * exclusive bounded bus exchanges and independent observer fencing. */
typedef enum {
    ATLAS_NE_OBSERVER_NONE=0, ATLAS_NE_OBSERVER_TRANSPORT,
    ATLAS_NE_OBSERVER_PROTOCOL, ATLAS_NE_OBSERVER_REENTRANT,
    ATLAS_NE_OBSERVER_CLOSED
} atlas_ne_observer_fault;
typedef struct {
    atlas_ne_bus bus;
    bool initialized,active,busy;
    atlas_ne_observer_fault fault;
} atlas_ne_authority_observer;
/* Fresh zeroed context only; probes exact relative signature once. */
bool atlas_ne_authority_observer_init(atlas_ne_authority_observer*,const atlas_ne_bus*);
/* Success means a coherent active or inactive observation. Invalidated
 * snapshot returns false with no published data, but if release was
 * definitive this observer may safely take a fresh observation later.
 * Transport/protocol ambiguity is sticky, with no automatic cleanup. */
bool atlas_ne_authority_observer_read(atlas_ne_authority_observer*,atlas_ne_lease_observation*);
void atlas_ne_authority_observer_close(atlas_ne_authority_observer*);
#endif
