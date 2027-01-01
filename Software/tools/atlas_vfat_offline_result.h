#ifndef ATLAS_VFAT_OFFLINE_RESULT_H
#define ATLAS_VFAT_OFFLINE_RESULT_H
#include <stddef.h>
#include <stdint.h>
/* Strict interpretation of an independently pinned dosfstools 4.2
 * read-only checker, fixed C locale and /proc/self/fd/3. No authority
 * by itself: reject warnings, nonzero exits, unknown or incomplete
 * output, inconsistent geometry and malformed counts. */
int atlas_vfat_offline_result(const char *,size_t,int,uint32_t,uint32_t *,uint32_t *);
#endif
