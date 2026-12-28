#ifndef ATLAS_FULL_MMIO_POLICY_H
#define ATLAS_FULL_MMIO_POLICY_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
/* Physical mapping adapter allowlist, separate from guest proof checks.
 * Extended words only after protected ROM load and explicit exchange mode. */
bool atlas_full_read_allowed(bool interactive,unsigned addr);
bool atlas_full_write_allowed(bool interactive,size_t rom_words,unsigned addr,uint32_t value);
#endif
