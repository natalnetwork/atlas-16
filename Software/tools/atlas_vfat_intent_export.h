#ifndef ATLAS_VFAT_INTENT_EXPORT_H
#define ATLAS_VFAT_INTENT_EXPORT_H
#include "atlas_vfat_intent_replace.h"
#include "atlas_vfat_interchange.h"
/* Host-only explicit export of a fully verified exact immutable AtlasFS
 * source generation, using the new internal intent gate. This is not a
 * guest-visible call or physical media authorization. */
struct atlas_vfat_intent_export_result {
    int phase;atlas_fwr_result source;struct atlas_vfat_intent_replace_result destination;
    uint32_t length;uint8_t digest[32];
};
int atlas_vfat_intent_export_replace(atlas_store *,const atlas_fwr_receipt *,const char *,atlas_vfat_exchange *,const char *,const void *,size_t,
    int,atlas_vfat_exchange_guard_fn,void *,const uint8_t[16],atlas_vfat_volume_observe_fn,void *,struct atlas_vfat_intent_export_result *);
struct atlas_vfat_intent_new_export_result {
    int phase;atlas_fwr_result source;struct atlas_vfat_intent_create_result destination;
    uint32_t length;uint8_t digest[32];
};
int atlas_vfat_intent_export_create(atlas_store *,const atlas_fwr_receipt *,const char *,atlas_vfat_exchange *,const char *,
    int,atlas_vfat_exchange_guard_fn,void *,const uint8_t[16],atlas_vfat_volume_observe_fn,void *,struct atlas_vfat_intent_new_export_result *);
#endif
