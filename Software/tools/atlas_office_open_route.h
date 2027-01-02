#ifndef ATLAS_OFFICE_OPEN_ROUTE_H
#define ATLAS_OFFICE_OPEN_ROUTE_H
#include "atlas_office_open_wire.h"
#include "atlas_file_supervisor.h"
#include "atlas_file_store.h"
/* Private read-only inverse route. Store is an already guarded, dedicated
 * regular-image backend; executable image is exactly pinned per profile.
 * Owner supplies target name through trusted job, not ADC1. No native
 * caller, board access or persistence mutation is implied. */
typedef struct atlas_office_open_route atlas_office_open_route;
typedef struct {
    uint64_t id;
    atlas_fwr_ingress ingress;
    atlas_fwr_receipt prior;
    uint32_t epoch,version;
    uint16_t session,freeze_epoch;
    uint8_t profile;
    char name[17];
    atlas_fwr_result result;
    atlas_office_open_result delivery;
} atlas_office_open_job_record;
atlas_office_open_route *atlas_office_open_route_create(uint8_t,const uint8_t rom[32],
    const void *image,size_t image_size,atlas_store *,const atlas_office_open_provider *);
int atlas_office_open_route_set_finish(atlas_office_open_route *,void *,int (*)(void *));
int atlas_office_open_route_attach(atlas_office_open_route *,atlas_sup *);
/* Read-only exact route identity check for trusted one-shot dispatcher.
 * No binding, grant, file read or job creation. */
int atlas_office_open_route_matches(const atlas_office_open_route *,uint8_t profile,const uint8_t rom[32],
    const atlas_fwr_ingress *,const atlas_fwr_receipt *,uint32_t epoch);
uint16_t atlas_office_open_job_select(atlas_office_open_route *,uint64_t,const atlas_fwr_ingress *,
    const atlas_fwr_receipt *,uint32_t epoch,uint32_t version,uint16_t session,uint16_t freeze,const char *);
uint16_t atlas_office_open_job_run(atlas_office_open_route *,uint64_t);
uint16_t atlas_office_open_job_result(atlas_office_open_route *,uint64_t,atlas_office_open_job_record *);
int atlas_office_open_job_ack(atlas_office_open_route *,uint64_t);
void atlas_office_open_route_destroy(atlas_office_open_route *);
#endif
