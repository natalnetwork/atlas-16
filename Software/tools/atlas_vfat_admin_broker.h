#ifndef ATLAS_VFAT_ADMIN_BROKER_H
#define ATLAS_VFAT_ADMIN_BROKER_H
#include "atlas_vfat_unmount_admin.h"
#include "atlas_file_hps_service.h"
/* Dedicated root HPS process only. Creation must occur before opening
 * service roots or admitting media; no guest entry or arbitrary namespace
 * selector. Never enter in a shared application. No automatic return
 * to the old namespace. Actual board/MMIO authority remains separate. */
typedef struct atlas_vfat_admin_broker atlas_vfat_admin_broker;
enum atlas_vfat_broker_code {
    AVAB_OK_SCOPE_ONLY, AVAB_REFUSED, AVAB_FENCED, AVAB_SERVICE_BUSY,
    AVAB_PREPARE_FAILED, AVAB_UNCERTAIN
};
struct atlas_vfat_broker_result {
    int code,scope,prepare_code,prepare_error,unmount_code,unmount_error,service_code;
};
/* Creates a new mount namespace and makes its propagation private.
 * No filesystem/device mount, unmount or write occurs here. Success
 * requires fresh distinct namespace, root/current userns, one thread,
 * fixed procfs validation. After a partial attempt terminate the process;
 * never reuse a broker or switch back to the original namespace. */
int atlas_vfat_admin_broker_enter(atlas_vfat_admin_broker **);
/* One serialized operation in this broker: native service release
 * lease -> whole-disk scope -> original exchange preparation -> one
 * normal unmount -> post-scope and native lease verification. No physical
 * remove assertion. On attempted/uncertain failure broker and service
 * are fenced until explicit inspection and new process/admission. */
struct atlas_vfat_broker_result atlas_vfat_admin_broker_release(
    atlas_vfat_admin_broker *,atlas_file_hps_service *,atlas_vfat_mount **,atlas_vfat_exchange **);
void atlas_vfat_admin_broker_close(atlas_vfat_admin_broker *);
const char *atlas_vfat_broker_description(int);
#endif
