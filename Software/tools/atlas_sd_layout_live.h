#ifndef ATLAS_SD_LAYOUT_LIVE_H
#define ATLAS_SD_LAYOUT_LIVE_H
#include "atlas_sd_layout.h"
/* The independent boot provisioner must supply its trusted whole-disk
 * read-only descriptor, device identity and current kernel disk sequence.
 * Does not establish which card actually booted, open arbitrary device
 * paths, mount, alter media, or confer write/admission authority.
 * Double-observes the raw MBR and complete canonical kernel inventory. */
int atlas_sd_layout_capture(int,struct atlas_sd_device,uint64_t,
                            struct atlas_sd_layout_result *);
/* Internal read-only canonical sysfs inventory adapter, not guest API. */
int atlas_sd_layout_inventory(struct atlas_sd_device,uint64_t,
                              uint64_t,struct atlas_sd_layout_evidence *);
#endif
