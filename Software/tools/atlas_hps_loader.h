#ifndef ATLAS_HPS_LOADER_H
#define ATLAS_HPS_LOADER_H

#include <stddef.h>
#include "atlas_sector_service.h" /* ordered HPS word-access callbacks */

typedef enum {
    ATLAS_LOAD_OK=0,
    ATLAS_LOAD_ARGUMENT,
    ATLAS_LOAD_LINK_ERROR,
    ATLAS_LOAD_ABI_MISMATCH,
    ATLAS_LOAD_HOLD_UNCONFIRMED,
    ATLAS_LOAD_TRANSFER_FAILED,
    ATLAS_LOAD_RELEASE_UNCONFIRMED
} atlas_load_result;

/* Caller supplies a verified ordered HPS bridge; this API maps no
 * device or physical address. No failed transfer sends RUN. Failed RUN delivery is uncertain. If
 * release=false a successful load leaves the CPU in loader hold. */
atlas_load_result atlas_hps_load_rom(atlas_sector_bus bus,const uint16_t *words,
                                     size_t count,bool release);
#endif
