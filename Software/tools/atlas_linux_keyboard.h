#ifndef ATLAS_LINUX_KEYBOARD_H
#define ATLAS_LINUX_KEYBOARD_H
#include "atlas_keyboard_input.h"
typedef struct {int fd;atlas_keyboard_input input;} atlas_linux_keyboard;
#define ATLAS_LINUX_KEYBOARD_INIT { .fd=-1,.input=ATLAS_KEYBOARD_INPUT_INIT }
/* Explicit device node only; neither scanning nor exclusive EVIOCGRAB. */
bool atlas_linux_keyboard_path(const char *);
int atlas_linux_keyboard_open(atlas_linux_keyboard *,const char *,atlas_keyboard_emit,void *);
/* One bounded read; 0 processed/no input, -1 closed or error. */
int atlas_linux_keyboard_poll(atlas_linux_keyboard *);
int atlas_linux_keyboard_close(atlas_linux_keyboard *);
#endif
