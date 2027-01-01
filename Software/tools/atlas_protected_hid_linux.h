#ifndef ATLAS_PROTECTED_HID_LINUX_H
#define ATLAS_PROTECTED_HID_LINUX_H
#include "atlas_protected_hid_session.h"
/* Explicit keyboard and optional distinct relative-mouse event node; no
 * discovery or automatic reopen. KIO and pin come from independently
 * qualified exclusive ownership; this wrapper opens no transport or media.
 * No physical target use is authorized by this source-only API. */
bool atlas_protected_hid_linux_paths(const char *keyboard,const char *mouse);
enum atlas_hid_session_result atlas_protected_hid_linux_run(atlas_kio_client *,
 const uint8_t *,size_t,const uint8_t[32],const char *,const char *,
 int (*stop_requested)(void *),void *);
#endif
