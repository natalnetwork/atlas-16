#ifndef ATLAS_VFAT_ATTACH_TARGET_H
#define ATLAS_VFAT_ATTACH_TARGET_H
/* Fixed trusted target of a future staged attachment. Never accepts a
 * guest-selected path, opens media, attaches or exports a descriptor.
 * Isolated trusted admin namespace required (not hostile-root proof). */
#define ATLAS_VFAT_ATTACH_RUN "run"
#define ATLAS_VFAT_ATTACH_PARENT "atlas16"
#define ATLAS_VFAT_ATTACH_LEAF "exchange"
#define ATLAS_VFAT_ATTACH_TARGET_PATH "/" ATLAS_VFAT_ATTACH_RUN "/" ATLAS_VFAT_ATTACH_PARENT "/" ATLAS_VFAT_ATTACH_LEAF
typedef struct atlas_vfat_attach_target atlas_vfat_attach_target;
enum atlas_vfat_attach_target_code {
    AVAT_OK, AVAT_INVALID, AVAT_UNSAFE, AVAT_CHANGED, AVAT_UNAVAILABLE, AVAT_NOT_EMPTY
};
/* Caller independently pins the existing, root-controlled empty target
 * with a CLOEXEC directory FD. Own pin and full canonical ancestor chain
 * are checked against it. Target is not already a mount root. */
int atlas_vfat_attach_target_open(int,atlas_vfat_attach_target **);
/* Same root/ancestor chain/target/namespace and emptiness; sticky loss.
 * No receipt, attachment, mount permission or write authority. */
int atlas_vfat_attach_target_check(atlas_vfat_attach_target *);
void atlas_vfat_attach_target_close(atlas_vfat_attach_target *);
#endif
