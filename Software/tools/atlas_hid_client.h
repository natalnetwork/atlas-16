#ifndef ATLAS_HID_CLIENT_H
#define ATLAS_HID_CLIENT_H
#include <stdbool.h>
#include <stdint.h>
/* All functions serialized by the one protected host session. This IO
 * must be provided by the verified AFSM-only kernel transport, never raw
 * MMIO or a guessed device. No retry after an ambiguous command. */
typedef struct {
    void *context;
    int (*read32)(void *,unsigned,uint32_t *);
    int (*write32)(void *,unsigned,uint32_t);
    void (*emergency)(void *);
} atlas_hid_io;
typedef struct {atlas_hid_io io;uint32_t next;bool live,dead;} atlas_hid_client;
#define ATLAS_HID_CLIENT_INIT {0}
/* 0 success, 1 not yet ready (no writes), -1 terminal invalid/fault. */
int atlas_hid_client_open(atlas_hid_client *,const atlas_hid_io *);
int atlas_hid_client_keyboard(void *,uint16_t key);
int atlas_hid_client_mouse(void *,uint16_t x,uint16_t y,uint16_t buttons);
void atlas_hid_client_close(atlas_hid_client *);
#endif
