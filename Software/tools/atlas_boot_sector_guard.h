#ifndef ATLAS_BOOT_SECTOR_GUARD_H
#define ATLAS_BOOT_SECTOR_GUARD_H
#include "atlas_sector_service.h"

/* Source-only policy adapter. The supplied fence must come from an
 * independently qualified provider bound to the exact board-boot lifetime.
 * This module cannot establish a physical provider or register mapping. */
typedef bool (*atlas_boot_sector_fence)(void *context,uint64_t epoch);
typedef struct {
    atlas_sector_bus lower;
    void *fence_context;
    atlas_boot_sector_fence fence;
    uint64_t epoch;
    uint32_t session,shadow_id,last_id;
    unsigned phase,words;
    bool initialized,faulted,guest_write,pending_index;
} atlas_boot_sector_guard;

/* A fresh zero-initialized guard only; neither failed nor previously
 * admitted guard may be reopened. Any uncertain transaction is sticky. */
int atlas_boot_sector_guard_open(atlas_boot_sector_guard *guard,atlas_sector_bus lower,
    void *fence_context,atlas_boot_sector_fence fence,uint64_t epoch);
atlas_sector_bus atlas_boot_sector_guard_bus(atlas_boot_sector_guard *guard);
#endif
