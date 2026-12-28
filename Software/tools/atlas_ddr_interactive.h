#ifndef ATLAS_DDR_INTERACTIVE_H
#define ATLAS_DDR_INTERACTIVE_H
#include "atlas_ddr_full_host.h"
#include <signal.h>
/* Single-owner, read-only exchange + terminal input + explicitly chosen
 * relative device. No device mapping or authorization in this module.
 * Caller must prove the exact live boot and revoke on every return. */
int atlas_ddr_interactive_run(atlas_ddr_full_session *guest,const char *snapshot,
    const char *mouse_path,volatile sig_atomic_t *stop,bool (*still_live)(void *),void *proof_context);
#endif
