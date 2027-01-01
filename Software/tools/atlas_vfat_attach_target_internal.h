#ifndef ATLAS_VFAT_ATTACH_TARGET_INTERNAL_H
#define ATLAS_VFAT_ATTACH_TARGET_INTERNAL_H
#include "atlas_vfat_attach_target.h"
/* Only staged owner uses this borrowed exact target FD in one explicit
 * move_mount call. No ownership transfer or duplication. */
int atlas_vfat_attach_target_borrow(atlas_vfat_attach_target *);
/* After separately attempted attachment, verify same ancestor chain and
 * original covered directory, exact mounted root from the given mount FD.
 * No mount syscall here. Sticky failure. */
int atlas_vfat_attach_target_observe_mounted(atlas_vfat_attach_target *,int);
/* After ordinary unmount, prove original pinned empty directory visible
 * again, same namespace/ancestors. Monotonic, no new attach permission. */
int atlas_vfat_attach_target_observe_uncovered(atlas_vfat_attach_target *);
#endif
