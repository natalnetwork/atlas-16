#ifndef ATLAS_HPS_R8_WINDOW_LEASE_H
#define ATLAS_HPS_R8_WINDOW_LEASE_H
#include "atlas_hps_resource_map.h"
/* Private exact five-window reservation/mapping contract. These handles
 * are not exposed to userspace, and no register access is provided. */
struct atlas_r8_window_ops {
 void *context;
 int (*eligible)(void *); /* independent owner/quiescence proof */
 int (*reserve)(void *,const struct atlas_kio_resource *,void **);
 int (*map)(void *,const struct atlas_kio_resource *,void **);
 void (*unmap)(void *,const struct atlas_kio_resource *,void *);
 void (*release)(void *,const struct atlas_kio_resource *,void *);
};
struct atlas_r8_window_slot {struct atlas_kio_resource resource;void *reserved,*mapping;};
struct atlas_r8_window_lease {
 struct atlas_r8_window_ops ops;
 struct atlas_r8_window_slot slots[ATLAS_KIO_MAP_WINDOWS];
 __u32 attempted,live;
};
/* One zero-initialized session, same owner, serialized calls. */
int atlas_r8_window_open(struct atlas_r8_window_lease *,const struct atlas_kio_resource *,size_t,const struct atlas_r8_window_ops *);
int atlas_r8_window_close(struct atlas_r8_window_lease *);
#endif
