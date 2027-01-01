#ifndef ATLAS_VFAT_OFFLINE_RUNNER_H
#define ATLAS_VFAT_OFFLINE_RUNNER_H
#include <stdint.h>
/* Internal, trusted dedicated single-threaded preflight process only.
 * Actual already-held read-only exclusive block FD (or exact verified
 * detached read-only VFS claim, internal caller only) and approved checker
 * executable descriptor/digest; no path or guest arguments. Fail closed
 * without Linux seccomp. No mount, repair, auto-retry, or permission. */
enum atlas_vfat_offline_code {
    AVO_CLEAR_SCOPE_ONLY, AVO_INVALID, AVO_CHECKER_IDENTITY, AVO_SANDBOX,
    AVO_TIMEOUT, AVO_OUTPUT_REFUSED, AVO_CHECK_REFUSED
};
struct atlas_vfat_offline_report {uint32_t files,used_clusters;};
int atlas_vfat_offline_run(int,int,const uint8_t[32],uint32_t,unsigned,
    struct atlas_vfat_offline_report *);
#endif
