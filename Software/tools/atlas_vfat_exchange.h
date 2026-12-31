#ifndef ATLAS_VFAT_EXCHANGE_H
#define ATLAS_VFAT_EXCHANGE_H
#include "atlas_vfat_mount.h"
#include <stddef.h>
#include <stdint.h>
#define AVX_MAX_FILE (4u*1024u*1024u)
#define AVX_MAX_FILES 256u
/* Conservative 8.3 ASCII root exchange. Create or explicit verified
 * replacement; no raw device
 * accesses, mount commands, or guest-controlled root paths.
 * A trusted administrator must arrange exclusive service use of the
 * admitted filesystem; unrelated host writers are not supported. */
typedef struct atlas_vfat_exchange atlas_vfat_exchange;
typedef int (*atlas_vfat_exchange_guard_fn)(void *,int);
enum atlas_vfat_exchange_code {
    AVX_OK, AVX_INVALID, AVX_LOST, AVX_UNSUPPORTED, AVX_NOT_FOUND, AVX_EXISTS,
    AVX_READONLY, AVX_IO, AVX_LIMIT, AVX_UNKNOWN, AVX_RECOVERY, AVX_NO_SPACE, AVX_VERIFY, AVX_BUSY
};
enum atlas_vfat_exchange_phase {
    AVX_VALIDATE, AVX_SCAN, AVX_READ, AVX_STAGE, AVX_FLUSH, AVX_READBACK,
    AVX_PUBLISH, AVX_FINAL, AVX_EJECT, AVX_BACKUP, AVX_RETIRE
};
struct atlas_vfat_exchange_result {int code,error,phase;};
struct atlas_vfat_exchange_entry {char name[13];uint32_t size;};
/* Production composition: borrowed mount must outlive the session and is
 * rechecked at operation boundaries. Caller serializes all access. */
struct atlas_vfat_exchange_result atlas_vfat_exchange_open(atlas_vfat_mount *,atlas_vfat_exchange **);
/* Low-level trusted backend boundary. Direct callers must supply independent
 * exact-FD guard and a private root, never a guest callback. Exposed for
 * host reference fixtures; a regular directory is NOT vfat qualification. */
struct atlas_vfat_exchange_result atlas_vfat_exchange_open_guarded(int,atlas_vfat_exchange_guard_fn,void *,atlas_vfat_exchange **);
struct atlas_vfat_exchange_result atlas_vfat_exchange_list(atlas_vfat_exchange *,struct atlas_vfat_exchange_entry *,size_t,size_t *);
struct atlas_vfat_exchange_result atlas_vfat_exchange_read(atlas_vfat_exchange *,const char *,void *,size_t,size_t *);
struct atlas_vfat_exchange_result atlas_vfat_exchange_create(atlas_vfat_exchange *,const char *,const void *,size_t);
/* Explicit replace: caller supplies the complete expected old bytes.
 * Both old/new lengths bounded. Two no-replace renames preserve the
 * old data in ATLASOLD.BAK until independent new readback. FAT32 is not
 * a journaled filesystem; after an ambiguous move/flush/cleanup stop,
 * retain any remaining artifacts and inspect; never replay blindly. */
struct atlas_vfat_exchange_result atlas_vfat_exchange_replace(atlas_vfat_exchange *,const char *,
    const void *,size_t,const void *,size_t);
/* Read-only recovery observation; does not open a normal exchange
 * session, authorize repair, remove artifacts or claim commit state.
 * The three fields describe independently compared complete bytes. */
enum atlas_vfat_recovery_state {
    AVXR_UNRECOGNIZED, AVXR_OLD_ONLY, AVXR_NEW_STAGED, AVXR_OLD_BACKUP,
    AVXR_NEW_WITH_BACKUP, AVXR_NEW_ONLY, AVXR_CONTENT_EQUIVALENT
};
enum atlas_vfat_recovery_match {AVXR_MATCH_OLD=1,AVXR_MATCH_NEW=2};
struct atlas_vfat_recovery_file {uint32_t present,size,match;};
struct atlas_vfat_recovery_report {
    uint32_t state;
    struct atlas_vfat_recovery_file target,stage,backup;
};
struct atlas_vfat_exchange_result atlas_vfat_recovery_inspect_guarded(int,
    atlas_vfat_exchange_guard_fn,void *,const char *,const void *,size_t,
    const void *,size_t,struct atlas_vfat_recovery_report *);
struct atlas_vfat_exchange_result atlas_vfat_recovery_inspect(atlas_vfat_mount *,
    const char *,const void *,size_t,const void *,size_t,struct atlas_vfat_recovery_report *);
/* Sync and permanently stop this session; does NOT unmount or authorize
 * physical removal. Separate privileged eject policy must verify unmount. */
struct atlas_vfat_exchange_result atlas_vfat_exchange_prepare_eject(atlas_vfat_exchange *);
void atlas_vfat_exchange_close(atlas_vfat_exchange *);
const char *atlas_vfat_exchange_description(int);
#endif
