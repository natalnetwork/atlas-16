#ifndef ATLAS_VFAT_INTERCHANGE_H
#define ATLAS_VFAT_INTERCHANGE_H
#include "atlas_file_store.h"
#include "atlas_vfat_exchange.h"
/* Host-only explicit file exchange. No guest authority, automatic mount,
 * arbitrary host paths, or direct internal generation writes. */
enum atlas_interchange_phase {AVI_COMPLETE,AVI_SOURCE_FAILED,AVI_DEST_FAILED};
struct atlas_interchange_export {
    int phase;
    atlas_fwr_result source;
    struct atlas_vfat_exchange_result destination;
    uint32_t length;
    uint8_t digest[32];
};
/* Export exactly the selected current AtlasFS receipt to a new external
 * name. Source remains immutable. On uncertainty no retry; digest and
 * length describe the exact captured source for independent resolution. */
int atlas_vfat_interchange_export(atlas_store *,const atlas_fwr_receipt *,const char *,
    atlas_vfat_exchange *,const char *,struct atlas_interchange_export *);
/* Explicit replace uses the same immutable internal receipt/source SHA
 * capture, plus independently expected complete destination bytes.
 * Never a guest authorization or automatic retry/recovery. */
int atlas_vfat_interchange_export_replace(atlas_store *,const atlas_fwr_receipt *,const char *,
    atlas_vfat_exchange *,const char *,const void *,size_t,struct atlas_interchange_export *);
/* Capture and hash the selected external file. Optional independent
 * expected SHA-256. No modification of internal AtlasFS or change to
 * guest/transport authority. A later authorized native FWR transaction
 * must commit the exact payload/digest in its own current generation. */
struct atlas_vfat_exchange_result atlas_vfat_interchange_prepare_import(atlas_vfat_exchange *,const char *,
    const uint8_t expected[32],void *,size_t,size_t *,uint8_t digest[32]);
#endif
