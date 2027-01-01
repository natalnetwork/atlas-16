#ifndef ATLAS_FILE_MOUNT_WITNESS_H
#define ATLAS_FILE_MOUNT_WITNESS_H
#include <stdint.h>
/* Linux trusted private regular-image directory, not a removable-media
 * mount operation. No guest paths; caller is a serialized privileged
 * service. A lost witness is terminal until explicit new admission. */
typedef struct atlas_mount_witness atlas_mount_witness;
enum atlas_mount_witness_code {
    AMW_OK, AMW_INVALID, AMW_ACCESS, AMW_CHANGED, AMW_READONLY, AMW_UNAVAILABLE
};
int atlas_mount_witness_open(const char *trusted_absolute_directory,atlas_mount_witness **);
int atlas_mount_witness_check(atlas_mount_witness *);
/* Return owned CLOEXEC descriptor of the already pinned directory, or
 * -1. No fresh path-based backend open after admission. The service must
 * still check the witness at every admission/operation/revoke boundary. */
int atlas_mount_witness_dup_fd(atlas_mount_witness *);
/* Store callback: verify the exact supplied root FD too. Returns errno. */
int atlas_mount_witness_guard(void *,int root_fd);
/* Additional exact independently provided mount/device pin. On mismatch
 * the witness is fenced exactly as on an ordinary identity loss. */
int atlas_mount_witness_guard_scope(atlas_mount_witness *,int,uint64_t,uint32_t,uint32_t);
void atlas_mount_witness_close(atlas_mount_witness *);
const char *atlas_mount_witness_description(int);
#endif
