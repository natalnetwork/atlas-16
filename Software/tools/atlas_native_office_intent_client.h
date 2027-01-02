#ifndef ATLAS_NATIVE_OFFICE_INTENT_CLIENT_H
#define ATLAS_NATIVE_OFFICE_INTENT_CLIENT_H
#include <stdint.h>
/* Relative AOI1 register interface; no physical address, storage grant,
 * CPU acknowledgment or file operation. Own one client per independently
 * verified coordinated reset generation. */
typedef struct {
    uint64_t boot,generation;
    uint16_t owner;
    uint8_t profile,mode,bank,live,host_drained,cpu_drained,host_fresh,cpu_fresh;
} atlas_office_intent_context;
typedef struct {
    uint64_t boot,generation;
    uint32_t serial;
    uint16_t owner,key_sequence;
    uint8_t profile,mode,bank,save;
} atlas_office_intent_notice;
typedef struct {
    void *context;
    int (*read32)(void *,unsigned,uint32_t *);
    int (*write32)(void *,unsigned,uint32_t);
    /* Independently prove the exact ROM, current protected app context,
     * actual joint drain/reset freshness, not values inferred from AOI1. */
    int (*observe)(void *,const uint8_t rom_sha256[32],atlas_office_intent_context *);
} atlas_office_intent_io;
typedef struct atlas_office_intent_client atlas_office_intent_client;
enum { ATLAS_INTENT_ERROR=-1,ATLAS_INTENT_NONE=0,ATLAS_INTENT_OBSERVED=1 };
atlas_office_intent_client *atlas_office_intent_client_create(const atlas_office_intent_io *,unsigned poll_limit);
/* Explicit source-only ordinary dialog fixture pin. */
atlas_office_intent_client *atlas_office_intent_client_create_hot_fixture(const atlas_office_intent_io *,unsigned poll_limit);
atlas_office_intent_client *atlas_office_intent_client_create_aon1_fixture(const atlas_office_intent_io *,unsigned poll_limit);
/* expected serial zero => discovery. Positive result is historical
 * user interest only; later file choice and independent grant remain
 * mandatory, even if a second exact observation is requested. */
int atlas_office_intent_client_query(atlas_office_intent_client *,uint32_t expected_serial,atlas_office_intent_notice *);
void atlas_office_intent_client_destroy(atlas_office_intent_client *);
#endif
