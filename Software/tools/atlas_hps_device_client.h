#ifndef ATLAS_HPS_DEVICE_CLIENT_H
#define ATLAS_HPS_DEVICE_CLIENT_H
#include "../driver/atlas_hps_transport_uapi.h"
#include "atlas_file_admin_lifetime_bridge.h"
#include "atlas_hid_client.h"
/* Serialized trusted supervisor client. An already authorized exclusive
 * transport is injected; no device path discovery, mapping or reset.
 * Any ambiguous call permanently closes this client and requests the
 * independent kernel revoke exactly once. */
typedef int (*atlas_kio_invoke)(void *,unsigned long,void *,size_t);
struct atlas_kio_expected {uint8_t kernel_boot[16],bitstream[32],qsys_map[32];};
typedef struct atlas_kio_client atlas_kio_client;
int atlas_kio_client_create(atlas_kio_invoke,void *,const struct atlas_kio_expected *,atlas_kio_client **);
/* Thin adapter for an already-open, exclusively owned and authenticated
 * FD. The caller owns its lifetime; no retries (including EINTR). */
int atlas_kio_fd_invoke(void *fd_pointer,unsigned long,void *,size_t);
int atlas_kio_client_read32(atlas_kio_client *,unsigned port,unsigned word,uint32_t *);
int atlas_kio_client_write32(atlas_kio_client *,unsigned port,unsigned word,uint32_t);
int atlas_kio_client_admin_io(atlas_kio_client *,atlas_file_admin_io *);
int atlas_kio_client_platform_io(atlas_kio_client *,atlas_board_platform_io *);
/* Explicit independent storage/owner and code authorities remain the
 * caller's responsibility. The adapter does not invent a proof from a
 * staged identity or expected digest. Each endpoint can bind only once. */
int atlas_kio_client_file_io(atlas_kio_client *,unsigned port,void *live_context,
    int (*live)(void *,const atlas_fwr_ingress *,const atlas_fwr_receipt *),atlas_file_hps_io *);
int atlas_kio_client_hid_io(atlas_kio_client *,atlas_hid_io *);
int atlas_kio_client_document_io(atlas_kio_client *,void *code_context,
    int (*code_live)(void *,const uint8_t[32],const uint8_t[32]),atlas_doc_witness_io *);
/* Service and admin/bridge objects must be closed before client. */
void atlas_kio_client_revoke(atlas_kio_client *);
void atlas_kio_client_destroy(atlas_kio_client *);
#endif
