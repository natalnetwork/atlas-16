#ifndef ATLAS_NATIVE_OFFICE_RESULT_CLIENT_H
#define ATLAS_NATIVE_OFFICE_RESULT_CLIENT_H
#include "atlas_native_office_dialog_choice.h"
/* Source-only AOR1 client. observe must qualify the exact installed ROM,
 * boot/reset epoch, independent expected result context and joint drains.
 * A result is a historical observation, not a file grant or native ACK. */
typedef struct {
    uint64_t boot,generation;
    uint32_t serial,ticket;
    uint16_t owner;
    uint8_t profile,mode,bank,save,live,host_drained,cpu_drained,host_fresh,cpu_fresh;
} atlas_office_result_context;
typedef struct {
    void *context;
    int (*read32)(void *,unsigned,uint32_t *);
    int (*write32)(void *,unsigned,uint32_t);
    int (*observe)(void *,const uint8_t rom_sha256[32],atlas_office_result_context *);
} atlas_office_result_io;
typedef struct atlas_office_result_client atlas_office_result_client;
/* Only exact ADPH1 isolated source fixture; no deployed address. */
atlas_office_result_client *atlas_office_result_client_create_hot_fixture(const atlas_office_result_io *,unsigned poll_limit);
atlas_office_result_client *atlas_office_result_client_create_aon1_fixture(const atlas_office_result_io *,unsigned poll_limit);
/* Exact serial and ticket mandatory; 1 observed, 0 no qualified result,
 * -1 poisoned/ambiguous. Transport ACK only, never native result ACK. */
int atlas_office_result_client_query(atlas_office_result_client *,uint32_t serial,uint32_t ticket,atlas_office_dialog_result *);
void atlas_office_result_client_destroy(atlas_office_result_client *);
#endif
