#ifndef ATLAS_LINUX_PROTECTED_MOUSE_H
#define ATLAS_LINUX_PROTECTED_MOUSE_H
#include "atlas_protected_mouse_input.h"
typedef struct {int fd;atlas_protected_mouse_input input;} atlas_linux_protected_mouse;
#define ATLAS_LINUX_PROTECTED_MOUSE_INIT { .fd=-1,.input=ATLAS_PROTECTED_MOUSE_INPUT_INIT }
bool atlas_linux_protected_mouse_path(const char *);
int atlas_linux_protected_mouse_open(atlas_linux_protected_mouse *,const char *,atlas_protected_mouse_emit,void *);
int atlas_linux_protected_mouse_poll(atlas_linux_protected_mouse *);
int atlas_linux_protected_mouse_close(atlas_linux_protected_mouse *);
#endif
