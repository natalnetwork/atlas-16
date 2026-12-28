#ifndef ATLAS_MOUSE_INPUT_H
#define ATLAS_MOUSE_INPUT_H
#include <stdbool.h>
#include <stdint.h>
/* Single chosen relative evdev device, no raw MMIO, no device scanning.
 * Publish a whole sample at SYN_REPORT. Sink failure is terminal. */
typedef int (*atlas_mouse_emit)(void *,uint16_t,uint16_t,uint16_t);
typedef struct {
    atlas_mouse_emit emit;
    void *context;
    uint16_t x,y,buttons,committed_x,committed_y,committed_buttons;
    bool attached,dirty,dropped,resync_required,faulted;
} atlas_mouse_input;
#define ATLAS_MOUSE_INPUT_INIT { .x=427,.y=240,.committed_x=427,.committed_y=240 }
/* Caller passes current four-button state from EVIOCGKEY, not guessed zero. */
int atlas_mouse_attach(atlas_mouse_input *,atlas_mouse_emit,void *,uint16_t);
/* 0 processed, 2 resynchronization needed, -1 closed/failed input. */
int atlas_mouse_event(atlas_mouse_input *,uint16_t type,uint16_t code,int32_t value);
/* Only after discarded SYN_DROPPED interval reaches SYN_REPORT, caller
 * reacquires true EVIOCGKEY state. No synthetic release/press. */
int atlas_mouse_resync(atlas_mouse_input *,uint16_t buttons);
int atlas_mouse_disconnect(atlas_mouse_input *);
#endif
