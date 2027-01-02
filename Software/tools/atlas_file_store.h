#ifndef ATLAS_FILE_STORE_H
#define ATLAS_FILE_STORE_H
#include "atlas_file_durable.h"
/* Linux local POSIX regular-image backend compatible with canonical
 * AtlasFS v1 GenerationStore. No disk block-device open, no guest path,
 * no initial volume creation or physical media/FAT32 approval.
 * Trusted dedicated pre-provisioned directory; all operations share its
 * cooperative .atlas-lock. Generation names are validated/immutable. */
typedef struct atlas_store atlas_store;
enum atlas_store_hook_kind { AS_CHECKPOINT, AS_READ, AS_WRITE };
/* Trusted test instrumentation only. Returns injected errno, or 0.
 * For sector transfers, attempt is 1..configured retries; absent LBA
 * UINT32_MAX. Never invoke backend itself from a hook. */
typedef int (*atlas_store_hook)(void *,unsigned kind,unsigned phase,uint32_t lba,unsigned attempt);
uint16_t atlas_store_open(const char *trusted_directory,unsigned retries,
    const uint16_t *blocked_read,size_t read_count,const uint16_t *blocked_write,size_t write_count,
    atlas_store_hook,void *,atlas_store **);
/* Privileged path-free entry. Duplicates (does not consume) the supplied
 * directory FD. Guard must verify that exact FD, original named mount
 * and live identity; nonzero errno denies. The guard context must
 * outlive the store. No guest can provide this callback. */
typedef int (*atlas_store_guard)(void *,int root_fd);
uint16_t atlas_store_open_guarded(int root_fd,unsigned retries,
    const uint16_t *blocked_read,size_t read_count,const uint16_t *blocked_write,size_t write_count,
    atlas_store_hook,void *,atlas_store_guard,void *,atlas_store **);
void atlas_store_close(atlas_store *);
/* Trusted read-only export of a file from the exact current, SHA-verified
 * generation. Requires a guarded store; no arbitrary image path, retained
 * stale generation, or guest permission. No partial data on error. */
uint16_t atlas_store_read_file(atlas_store *,const atlas_fwr_receipt *,
    const char *,void *,size_t,size_t *,atlas_fwr_result *);
/* Trusted bounded catalog of the exact current generation. Separate
 * read-only guarded API: zero output on error; no unguarded directory
 * or guest path accepted. No storage mutation. */
uint16_t atlas_store_catalog(atlas_store *,const atlas_fwr_receipt *,atlas_fwr_catalog *);
/* Typed callbacks for the durable RPC. Do not expose directly to guest. */
int atlas_store_backend(atlas_store *,atlas_durable_backend *);
#endif
