#ifndef ATLAS_NATIVE_OFFICE_OPEN_WITNESS_CLIENT_H
#define ATLAS_NATIVE_OFFICE_OPEN_WITNESS_CLIENT_H
#include "atlas_office_open_wire.h"
#include "atlas_file_supervisor.h"
/* Source-only private AOW3 observation, not a physical address/register
 * map. Own one client per coordinated fresh witness reset, or use the managed lifecycle below. The supplied
 * I/O must independently prove the exact protected ROM, current profile,
 * and the installed grant epoch; the caller owns callback lifetimes. */
typedef struct {
    void *context;
    int (*read32)(void *,unsigned,uint32_t *);
    int (*write32)(void *,unsigned,uint32_t);
    int (*code_live)(void *,const uint8_t expected_rom[32],uint8_t profile,uint32_t epoch);
} atlas_office_open_witness_io;
typedef struct atlas_office_open_witness_client atlas_office_open_witness_client;
/* Independent reset identity and both actual drain/withdrawal proofs.
 * The CPU-side witness and HPS-side query endpoint must be coordinated. */
typedef struct {
    uint64_t reset_generation;
    uint8_t host_drained,cpu_drained,withdrawn,fresh_reset;
} atlas_office_open_witness_lifetime;
typedef struct {
    void *context;
    int (*observe)(void *,atlas_office_open_witness_lifetime *);
} atlas_office_open_witness_lifetime_io;
atlas_office_open_witness_client *atlas_office_open_witness_client_create(const atlas_office_open_witness_io *,
    const atlas_sup_transport *,const atlas_fwr_ingress *,const atlas_fwr_receipt *,uint32_t epoch,uint8_t profile,unsigned poll_limit);
atlas_office_open_witness_client *atlas_office_open_witness_client_create_managed(const atlas_office_open_witness_io *,
    const atlas_sup_transport *,const atlas_office_open_witness_lifetime_io *,const atlas_fwr_ingress *,const atlas_fwr_receipt *,uint32_t epoch,uint8_t profile,unsigned poll_limit);
/* Separate exact ADPH1 source-only fixture pin, not a target build,
 * arbitrary hash override or proof of ordinary dialog dispatch. */
atlas_office_open_witness_client *atlas_office_open_witness_client_create_hot_fixture(const atlas_office_open_witness_io *,
    const atlas_sup_transport *,const atlas_fwr_ingress *,const atlas_fwr_receipt *,uint32_t epoch,uint8_t profile,unsigned poll_limit);
atlas_office_open_witness_client *atlas_office_open_witness_client_create_aon1_fixture(const atlas_office_open_witness_io *,
    const atlas_sup_transport *,const atlas_fwr_ingress *,const atlas_fwr_receipt *,uint32_t epoch,uint8_t profile,unsigned poll_limit);
atlas_office_open_witness_client *atlas_office_open_witness_client_create_managed_hot_fixture(const atlas_office_open_witness_io *,
    const atlas_sup_transport *,const atlas_office_open_witness_lifetime_io *,const atlas_fwr_ingress *,const atlas_fwr_receipt *,uint32_t epoch,uint8_t profile,unsigned poll_limit);
/* Exact AON1 source-only lifetime fixture; not release authorization. */
atlas_office_open_witness_client *atlas_office_open_witness_client_create_managed_aon1_fixture(const atlas_office_open_witness_io *,
    const atlas_sup_transport *,const atlas_office_open_witness_lifetime_io *,const atlas_fwr_ingress *,const atlas_fwr_receipt *,uint32_t epoch,uint8_t profile,unsigned poll_limit);
/* Rebind only while both grants are withdrawn and independently drained;
 * same boot, strictly newer lease and epoch, same reset identity. Nonce
 * high-water survives and a poisoned client cannot be revived. */
int atlas_office_open_witness_client_rebind(atlas_office_open_witness_client *,const atlas_fwr_ingress *,const atlas_fwr_receipt *,uint32_t epoch);
int atlas_office_open_witness_client_provider(atlas_office_open_witness_client *,atlas_office_open_provider *);
void atlas_office_open_witness_client_destroy(atlas_office_open_witness_client *);
#endif
