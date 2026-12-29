#ifndef ATLAS_NE2000_BUS_GUARD_H
#define ATLAS_NE2000_BUS_GUARD_H
#include "atlas_ne2000_host_driver.h"
/* Portable boundary to an independently trusted ordinary HPS provider.
 * The provider must gate actual hardware at the accepted transfer edge
 * and bind both request and response to this exact lease. No real MMIO,
 * authentication, session/lease allocator, privilege or reset here. */
typedef struct {uint64_t lifetime,lease,session;} atlas_ne_lease_id;
typedef struct {atlas_ne_lease_id id;bool authorized;} atlas_ne_lease_observation;
typedef struct {
    void *context;
    bool (*observe)(void*,atlas_ne_lease_observation*);
    atlas_ne_bus_result (*transfer)(void*,const atlas_ne_lease_id*,bool write,uint8_t offset,uint32_t write_data,uint32_t *read_data);
} atlas_ne_bus_provider;
typedef enum {ATLAS_NE_GUARD_NONE=0,ATLAS_NE_GUARD_AUTHORITY,ATLAS_NE_GUARD_CLOSED,
              ATLAS_NE_GUARD_REENTRANT,ATLAS_NE_GUARD_PROVIDER} atlas_ne_guard_reason;
typedef struct {
    atlas_ne_bus_provider provider;
    atlas_ne_lease_id id;
    bool initialized,active,busy;
    atlas_ne_guard_reason reason;
} atlas_ne_bus_guard;
/* Bind once in a genuinely fresh, exclusive trusted owner context. An
 * unsuccessful authority observation here is sticky. Caller serializes
 * all access; no reuse/reset to repair a retired or ambiguous context. */
bool atlas_ne_bus_guard_bind(atlas_ne_bus_guard*,const atlas_ne_bus_provider*,atlas_ne_lease_id);
atlas_ne_bus atlas_ne_bus_guard_view(atlas_ne_bus_guard*);
void atlas_ne_bus_guard_close(atlas_ne_bus_guard*);
#endif
