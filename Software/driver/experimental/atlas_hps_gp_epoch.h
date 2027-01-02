#ifndef ATLAS_HPS_GP_EPOCH_H
#define ATLAS_HPS_GP_EPOCH_H
#include "atlas_hps_gp_observer.h"
/* Exact physically observed R9 isolated reset-held diagnostic profile.
 * It is not the full quiescent/drained/provider-ready profile. */
#define ATLAS_GP_HELD_PROFILE 0x000006fbu
struct atlas_gp_epoch {
    struct atlas_gp_ops ops;
    unsigned begun,lost,last_request;
};
/* Zero-init only for a newly configured image under a separately
 * qualified same-thread manager/bridge owner. No copy/restart/retry.
 * GP observations alone confer no authority for bridge or memory I/O. */
int atlas_gp_epoch_begin(struct atlas_gp_epoch *,const struct atlas_gp_ops *);
/* Revalidate prior ACK, toggle fresh requests 3 times, verify exact
 * status and guards. Same callbacks/context, which must enforce the
 * independently expected scope at every hardware callback. Any loss
 * is sticky; never automatically issue a bridge, reset or retry. */
int atlas_gp_epoch_next(struct atlas_gp_epoch *,const struct atlas_gp_ops *);
#endif
