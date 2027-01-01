#ifndef ATLAS_VFAT_EXCHANGE_INTERNAL_H
#define ATLAS_VFAT_EXCHANGE_INTERNAL_H
#include "atlas_vfat_exchange.h"
/* Private composition boundary. The original exact FD guard remains
 * mandatory. Extra trusted observations can only further restrict it. */
struct atlas_vfat_exchange_result atlas_vfat_exchange_observe_extra(atlas_vfat_exchange *,int separate_root,
    atlas_vfat_exchange_guard_fn,void *);
struct atlas_vfat_exchange_result atlas_vfat_exchange_replace_extra(atlas_vfat_exchange *,const char *,const void *,size_t,
    const void *,size_t,atlas_vfat_exchange_guard_fn,void *);
struct atlas_vfat_exchange_result atlas_vfat_exchange_create_extra(atlas_vfat_exchange *,const char *,const void *,size_t,
    atlas_vfat_exchange_guard_fn,void *);
#endif
