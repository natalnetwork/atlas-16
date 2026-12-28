#ifndef ATLAS_TERMINAL_INPUT_H
#define ATLAS_TERMINAL_INPUT_H
#include <stdbool.h>
#include <stdint.h>
enum { ATLAS_TERM_QUEUE=128, ATLAS_TERM_KEY_MS=40, ATLAS_TERM_ESC_MS=30 };
typedef int (*atlas_terminal_emit)(void *,uint16_t);
typedef struct {
    uint16_t queue[ATLAS_TERM_QUEUE],current;
    unsigned head,count,escape_state,escape_len;
    uint64_t deadline,escape_deadline,last_ms;
    bool faulted;
} atlas_terminal_input;
/* Bounded ASCII/Enter/Backspace/Escape parser. Unsupported CSI/SS3
 * sequences discarded instead of sending a surprising Escape. */
int atlas_terminal_feed(atlas_terminal_input *,uint8_t byte,uint64_t monotonic_ms);
/* At most one ordered guest publication per tick, with 40ms hold and
 * 40ms release between key events. Failed sink is terminal. */
int atlas_terminal_tick(atlas_terminal_input *,uint64_t monotonic_ms,atlas_terminal_emit,void *);
#endif
