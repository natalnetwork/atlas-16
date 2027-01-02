#ifndef ATLAS_SD_BOOT_CARD_H
#define ATLAS_SD_BOOT_CARD_H
#include "atlas_sd_layout.h"
#include <stdint.h>
/* Linux SD-card consistency evidence, not a source of boot authorization.
 * Expected CID must come from an independent trusted bootloader witness.
 * CID alone is not unique, authenticated or proof this disk booted.
 * No block-device paths opened or writes/mounts/guest grants. */
int atlas_sd_cid_parse(const unsigned char *,size_t,uint8_t[16]);
int atlas_sd_cid_match(int,struct atlas_sd_device,uint64_t,const uint8_t[16]);
/* Canonical layout returned only after two independent CID matches. */
int atlas_sd_boot_card_layout_match(int,struct atlas_sd_device,uint64_t,const uint8_t[16],struct atlas_sd_layout_result *);
#endif
