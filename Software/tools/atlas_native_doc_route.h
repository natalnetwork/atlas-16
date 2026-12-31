#ifndef ATLAS_NATIVE_DOC_ROUTE_H
#define ATLAS_NATIVE_DOC_ROUTE_H
#include "atlas_native_doc_wire.h"
#include "atlas_file_supervisor.h"
/* Host-only adapter. One serialized service thread; no physical access.
 * Route owned by caller, remains alive until supervisor destroyed. */
typedef struct atlas_native_doc_route atlas_native_doc_route;
atlas_native_doc_route *atlas_native_doc_route_create(const uint8_t expected_writer[32],const atlas_doc_wire_provider *);
int atlas_native_doc_route_attach(atlas_native_doc_route *,atlas_sup *);
uint16_t atlas_native_doc_route_take(atlas_native_doc_route *,atlas_doc_capture **,atlas_doc_seal *,uint32_t *);
void atlas_native_doc_route_destroy(atlas_native_doc_route *);
#endif
