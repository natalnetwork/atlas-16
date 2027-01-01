#ifndef ATLAS_PROTECTED_MOUSE_INPUT_H
#define ATLAS_PROTECTED_MOUSE_INPUT_H
#include <stdbool.h>
#include <stdint.h>
#include <linux/input-event-codes.h>
/* Native 854x480 typed pointer. Relative evdev only; no global grab or
 * raw bus. Output a single coherent sample on SYN_REPORT. */
typedef int (*atlas_protected_mouse_emit)(void *,uint16_t,uint16_t,uint16_t);
typedef struct {
 atlas_protected_mouse_emit emit;void *context;
 uint16_t x,y,buttons,pending_x,pending_y,pending_buttons,suppress;
 bool attached,dropped,resync_required,faulted;
} atlas_protected_mouse_input;
#define ATLAS_PROTECTED_MOUSE_INPUT_INIT {0}
int atlas_protected_mouse_attach(atlas_protected_mouse_input *,atlas_protected_mouse_emit,void *,uint16_t held);
int atlas_protected_mouse_event(atlas_protected_mouse_input *,uint16_t type,uint16_t code,int32_t value);
int atlas_protected_mouse_resync(atlas_protected_mouse_input *,uint16_t held);
int atlas_protected_mouse_disconnect(atlas_protected_mouse_input *);
#endif
