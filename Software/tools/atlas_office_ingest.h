#ifndef ATLAS_OFFICE_INGEST_H
#define ATLAS_OFFICE_INGEST_H
#include "atlas_app_state_capture.h"

/* Host reference for a future bounded private code witness + typed
 * projection transport. No native sender, device, guest API, MMIO,
 * file path or new authority. The independently authenticated
 * provider selects one profile and supplies immutable coherent source
 * bytes under its exclusive owner/version/generation lease.
 */
enum atlas_office_profile {
    AOI_SHEET01=1,AOI_DB01=2,AOI_DB02=3
};
typedef struct atlas_office_ingest atlas_office_ingest;
uint16_t atlas_office_ingest_open(const atlas_fwr_ingress *,const atlas_fwr_receipt *,
    uint8_t profile,atlas_office_ingest **);
/* Exact sequential bytes: complete fixed image, then complete LE state
 * projection. Maximum chunk 512; no source addresses in this API. */
uint16_t atlas_office_ingest_append(atlas_office_ingest *,const atlas_fwr_ingress *,
    const atlas_fwr_receipt *,uint32_t offset,const void *,size_t);
atlas_app_capture_result atlas_office_ingest_seal(atlas_office_ingest *,
    const atlas_fwr_ingress *,const atlas_fwr_receipt *);
/* Only canonical typed output; code/state witness cannot be read. */
uint16_t atlas_office_ingest_read(atlas_office_ingest *,const atlas_fwr_ingress *,
    const atlas_fwr_receipt *,uint64_t ticket,uint32_t offset,void *,size_t);
uint16_t atlas_office_ingest_release(atlas_office_ingest *,const atlas_fwr_ingress *,
    const atlas_fwr_receipt *,uint64_t ticket);
void atlas_office_ingest_close(atlas_office_ingest *);
#endif
