#ifndef ATLAS_KEYBOARD_INPUT_H
#define ATLAS_KEYBOARD_INPUT_H
#include <stdbool.h>
#include <stdint.h>
#include <linux/input-event-codes.h>
/* Typed single-key Hack/Atlas input state; a caller-owned trusted transport
 * is required. No /dev/mem, physical device discovery, grab or MMIO here. */
#define ATLAS_KBD_BITMAP_BYTES ((KEY_MAX)/8u+1u)
typedef int (*atlas_keyboard_emit)(void *,uint16_t);
typedef struct {
    atlas_keyboard_emit emit;void *context;
    uint64_t order[KEY_MAX+1],sequence;
    uint8_t held[ATLAS_KBD_BITMAP_BYTES],suppress[ATLAS_KBD_BITMAP_BYTES];
    uint16_t published;
    bool attached,caps,dropped,resync_required,faulted;
} atlas_keyboard_input;
#define ATLAS_KEYBOARD_INPUT_INIT {0}
/* Snapshot actual held keys and Caps LED before attach; held characters
 * are suppressed until released. This prevents startup replay. US layout
 * is explicit; other layouts remain a separate feature. */
int atlas_keyboard_attach(atlas_keyboard_input *,atlas_keyboard_emit,void *,const uint8_t keys[ATLAS_KBD_BITMAP_BYTES],bool caps);
/* Returns 0 processed, 2 fresh evdev snapshot required, -1 terminal error. */
int atlas_keyboard_event(atlas_keyboard_input *,uint16_t type,uint16_t code,int32_t value);
int atlas_keyboard_resync(atlas_keyboard_input *,const uint8_t keys[ATLAS_KBD_BITMAP_BYTES],bool caps);
int atlas_keyboard_disconnect(atlas_keyboard_input *);
#endif
