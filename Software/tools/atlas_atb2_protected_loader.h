#ifndef ATLAS_ATB2_PROTECTED_LOADER_H
#define ATLAS_ATB2_PROTECTED_LOADER_H
#include "atlas_atb2_loader.h"
#include "atlas_hps_device_client.h"
/* Explicit AFSM5; claims a virgin loader via the same protected client.
 * The caller retains the exclusive KIO session and returned admin handle,
 * continues its heartbeat immediately, and may enter manager only via
 * the independent continuity policy. No target access by this library. */
enum atlas_atb2_result atlas_atb2_load_protected(atlas_kio_client *,const uint8_t *,size_t,
 const uint8_t expected[32],bool run,atlas_atb2_receipt *,atlas_file_admin **);
#endif
