#ifndef ATLAS_FILE_HPS_LINK_H
#define ATLAS_FILE_HPS_LINK_H
#include "atlas_file_supervisor.h"
/* Relative 32-bit word register adapter. The caller supplies bounded,
 * ordered trusted full-width access and a separate live owner witness.
 * No physical address or /dev/mem mapping here. */
typedef struct {
 void *context;
 int (*read32)(void *,unsigned,uint32_t *);
 int (*write32)(void *,unsigned,uint32_t);
 int (*live)(void *,const atlas_fwr_ingress *,const atlas_fwr_receipt *);
} atlas_file_hps_io;
typedef struct atlas_file_hps_link atlas_file_hps_link;
atlas_file_hps_link *atlas_file_hps_link_create(const atlas_file_hps_io *,unsigned poll_limit);
void atlas_file_hps_link_destroy(atlas_file_hps_link *);
int atlas_file_hps_link_transport(atlas_file_hps_link *,atlas_sup_transport *);
/* Configure the distinct AFSB whole-frame relative window. No
 * automatic fallback or retry on a mismatched hardware capability. */
int atlas_file_hps_link_bulk_transport(atlas_file_hps_link *,atlas_sup_transport *,atlas_sup_bulk *);
#endif
