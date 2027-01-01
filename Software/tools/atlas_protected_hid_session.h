#ifndef ATLAS_PROTECTED_HID_SESSION_H
#define ATLAS_PROTECTED_HID_SESSION_H
#include "atlas_atb2_protected_loader.h"
#include "atlas_keyboard_input.h"
#include "atlas_protected_mouse_input.h"
/* One serialized, already-authorized KIO session. Sources are explicit
 * caller-selected event devices (or independent test fixtures). All
 * callbacks are bounded and nonblocking except wait_ms; no discovery,
 * no storage-owner acquisition, no device mapping, no restart/retry.
 * close_sources must dispose even a partially opened source, may emit
 * neutral samples on the normal path, and must not retain emit pointers. */
typedef struct {
 void *context;
 int (*monotonic_ms)(void *,uint64_t *);
 int (*wait_ms)(void *,unsigned);
 int (*stop_requested)(void *); /* 0 continue, 1 stop, negative failure */
 int (*open_sources)(void *,atlas_keyboard_emit,atlas_protected_mouse_emit,void *);
 int (*poll_sources)(void *);
 int (*close_sources)(void *);
} atlas_hid_session_ops;
enum atlas_hid_session_result {
 ATLAS_HID_SESSION_BAD_INPUT=1,
 ATLAS_HID_SESSION_SHUTDOWN_REQUESTED=2,
 ATLAS_HID_SESSION_FAILURE_REVOKE_REQUESTED=3
};
/* A terminal result never certifies physical drain or successful eject.
 * Caller owns kio/fd; successful lifecycle requests its withdrawal too.
 * No physical access authorization is implied by this API. */
enum atlas_hid_session_result atlas_protected_hid_session_run(atlas_kio_client *,
 const uint8_t *,size_t,const uint8_t[32],const atlas_hid_session_ops *);
#endif
