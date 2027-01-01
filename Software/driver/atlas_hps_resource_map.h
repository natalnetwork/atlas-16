#ifndef ATLAS_HPS_RESOURCE_MAP_H
#define ATLAS_HPS_RESOURCE_MAP_H
#include "atlas_hps_transport_uapi.h"
#ifdef __KERNEL__
#include <linux/stddef.h>
#else
#include <stddef.h>
#endif
#define ATLAS_KIO_MAP_SIZE 160u
#define ATLAS_KIO_MAP_WINDOWS 5u
#define ATLAS_KIO_ADMIN_V3 3u
#define ATLAS_KIO_ADMIN_V4 4u
#define ATLAS_KIO_ADMIN_V5 5u
struct atlas_kio_resource {__u32 port;__u64 base,span;};
/* Normalize only the exact five named memory resources, never ignore an
 * extra IRQ or unrelated window. No claim, mapping or MMIO here. */
struct atlas_kio_platform_descriptor {const char *name;__u64 start,end;__u32 is_mem;};
int atlas_kio_platform_plan(const struct atlas_kio_platform_descriptor *,size_t,
    struct atlas_kio_resource [ATLAS_KIO_MAP_WINDOWS]);
typedef int (*atlas_kio_sha256)(void *,const __u8 *,size_t,__u8[32]);
/* Source-only QMR1 review data never authorizes hardware access. Pin
 * loaded image and exact review artifact independently in protected
 * configuration; compare all resources before claiming/mapping any. */
int atlas_kio_map_validate(const __u8 *,size_t,const __u8 expected_sha[32],atlas_kio_sha256,void *,
    const struct atlas_kio_resource *,size_t);
/* Return the profile from the exact pinned map header, never from a
 * caller-provided version or live register auto-detection. Old validator
 * remains explicitly QMR1/v3 only. */
int atlas_kio_map_validate_profile(const __u8 *,size_t,const __u8 expected_sha[32],atlas_kio_sha256,void *,
    const struct atlas_kio_resource *,size_t,__u32 *profile);
#ifdef __KERNEL__
struct platform_device;
/* Kernel-only: actual named platform resources, exact count, kernel
 * SHA-256. No request_mem_region, ioremap or actual reset operation. */
int atlas_kio_platform_resources_validate(struct platform_device *,const __u8 *,size_t,const __u8 expected_sha[32]);
int atlas_kio_platform_resources_validate_profile(struct platform_device *,const __u8 *,size_t,const __u8 expected_sha[32],__u32 *profile);
#endif
#endif
