#ifndef ATLAS_NE2000_AUTHORITY_MONITOR_H
#define ATLAS_NE2000_AUTHORITY_MONITOR_H
#include "atlas_ne2000_authority_observer.h"
/* Retain a protected view exclusively for this lease. Each observe
 * checks one actual status word. Exact packet edge tagging is still
 * independently required. A monitor cannot be rebound/reset. */
typedef struct {
    atlas_ne_bus bus;
    atlas_ne_lease_id id;
    bool initialized,active,busy,held;
    uint8_t held_status;
    atlas_ne_observer_fault fault;
} atlas_ne_authority_monitor;
/* Fresh zeroed context. A definitive inactive/invalid capture is held
 * but not bound; caller may explicitly release it, never auto-retry. */
bool atlas_ne_authority_monitor_bind(atlas_ne_authority_monitor*,const atlas_ne_bus*);
bool atlas_ne_authority_monitor_observe(atlas_ne_authority_monitor*,atlas_ne_lease_observation*);
/* Explicit irrevocable local release, only after known coherent access.
 * Faulted transport may not release: an external observer fence is needed. */
bool atlas_ne_authority_monitor_release(atlas_ne_authority_monitor*);
void atlas_ne_authority_monitor_abandon(atlas_ne_authority_monitor*);
#endif
