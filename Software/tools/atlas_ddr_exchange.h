#ifndef ATLAS_DDR_EXCHANGE_H
#define ATLAS_DDR_EXCHANGE_H
#include "atlas_ddr_full_host.h"
#include "atlas_sector_service.h"

/* Single-owner simulation-ready host media binding. Does not map hardware.
 * Session and service lifetimes must overlap; no concurrent calls, no direct
 * callbacks around this API, no reset/reload from another owner. */
typedef struct {
    atlas_ddr_full_session *guest;
    uint64_t epoch;
    atlas_disk_image image;
    atlas_sector_service service;
    bool closed;
} atlas_ddr_exchange;
#define ATLAS_DDR_EXCHANGE_INIT { .image=ATLAS_DISK_IMAGE_INIT }

atlas_service_result atlas_ddr_exchange_arm(atlas_ddr_exchange *exchange,
    atlas_ddr_full_session *guest,const char *snapshot,uint32_t token);
atlas_service_result atlas_ddr_exchange_poll(atlas_ddr_exchange *exchange);
/* Released key, printable ASCII, Enter/Backspace and explicit Esc140. */
int atlas_ddr_exchange_key(atlas_ddr_exchange *exchange,uint16_t key);
/* Coherent native pointer packet, logical coordinates 0..853/0..479;
 * bits 0..3 buttons, 15 connected. Native signature required. */
int atlas_ddr_exchange_mouse(atlas_ddr_exchange *exchange,uint16_t x,uint16_t y,uint16_t buttons);
void atlas_ddr_exchange_close(atlas_ddr_exchange *exchange);
#endif
