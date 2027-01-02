#ifndef ATLAS_SD_INTERNAL_JOURNAL_H
#define ATLAS_SD_INTERNAL_JOURNAL_H
#include "atlas_sd_layout.h"
#include "atlas_vfat_retained_status.h"
/* Source-only composition of independently provisioned boot disk and
 * internal journal mount. Never establishes which disk booted, mounts,
 * opens a device path, formats, writes, permits external media or grants
 * guest/physical access. Caller serializes; owns original fd and mount. */
typedef struct atlas_sd_internal_journal atlas_sd_internal_journal;
int atlas_sd_internal_journal_open(int,struct atlas_sd_device,uint64_t,uint64_t,atlas_sd_internal_journal **);
/* Stronger optional SD-only scope. expected_cid must be independently
 * obtained by trusted boot provisioner; never inferred here. CID
 * consistency is not boot authority or authentication. */
int atlas_sd_internal_journal_open_card(int,struct atlas_sd_device,uint64_t,const uint8_t[16],uint64_t,atlas_sd_internal_journal **);
/* Source-only receipt composition requires an independently proven boot
 * provenance in addition to these consistency checks. Receipt is not
 * authentication, a mount grant or physical approval. */
int atlas_sd_internal_journal_open_receipt(int,struct atlas_sd_device,uint64_t,
    const uint8_t *,size_t,const uint8_t[16],const uint8_t[32],const uint8_t[32],uint64_t,atlas_sd_internal_journal **);
int atlas_sd_internal_journal_check(atlas_sd_internal_journal *);
int atlas_sd_internal_journal_status(atlas_sd_internal_journal *,struct atlas_vfat_retained_status *);
void atlas_sd_internal_journal_close(atlas_sd_internal_journal *);
#endif
