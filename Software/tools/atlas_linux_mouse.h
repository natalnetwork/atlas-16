#ifndef ATLAS_LINUX_MOUSE_H
#define ATLAS_LINUX_MOUSE_H
#include "atlas_mouse_input.h"
/* Explicit relative mouse node only. No scanning/grabbing, keyboard
 * capture, device writes or MMIO mapping. Use protected guest sink. */
typedef struct { int fd; atlas_mouse_input input; } atlas_linux_mouse;
#define ATLAS_LINUX_MOUSE_INIT { .fd=-1,.input=ATLAS_MOUSE_INPUT_INIT }
bool atlas_linux_mouse_path(const char *path);
int atlas_linux_mouse_open(atlas_linux_mouse *,const char *path,atlas_mouse_emit,void *context);
/* Bounded nonblocking event pump: 0 OK, 1 detached, 2 dropped/reopen,
 * -1 terminal error. On drop close old queue; caller can explicitly
 * reopen same selected device to sample actual button state. */
int atlas_linux_mouse_pump(atlas_linux_mouse *,unsigned max_events);
int atlas_linux_mouse_close(atlas_linux_mouse *);
/* Host-only cleanup after uncertain transport/proof, never calls sink. */
void atlas_linux_mouse_abort(atlas_linux_mouse *);
#endif
