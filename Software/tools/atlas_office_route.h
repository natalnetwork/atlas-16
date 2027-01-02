#ifndef ATLAS_OFFICE_ROUTE_H
#define ATLAS_OFFICE_ROUTE_H
#include "atlas_office_wire.h"
#include "atlas_file_supervisor.h"
/* Job-only private ADC1 v2 route on the existing supervisor. Trusted
 * setup pins one profile/ROM/provider; no guest name, grant or mode
 * selection, no actual HPS/device/media access. The route remains alive
 * until the attached supervisor has been destroyed. */
typedef struct atlas_office_route atlas_office_route;
typedef struct {
    uint64_t id;
    atlas_fwr_ingress ingress;
    atlas_fwr_receipt prior;
    uint32_t epoch,version;
    uint16_t session,freeze_epoch;
    uint8_t profile;
    char name[17];
    uint8_t replace;
    atlas_fwr_result result;
} atlas_office_job_record;
atlas_office_route *atlas_office_route_create(uint8_t profile,const uint8_t rom[32],const atlas_office_wire_provider *);
int atlas_office_route_set_finish(atlas_office_route *,void *,int (*)(void *));
int atlas_office_route_attach(atlas_office_route *,atlas_sup *);
uint16_t atlas_office_job_select(atlas_office_route *,uint64_t id,const atlas_fwr_ingress *,const atlas_fwr_receipt *,
    uint32_t epoch,uint32_t version,uint16_t session,uint16_t freeze_epoch,const char *,int replace);
uint16_t atlas_office_job_run(atlas_office_route *,uint64_t id,uint64_t now_ms);
uint16_t atlas_office_job_result(atlas_office_route *,uint64_t id,atlas_office_job_record *);
int atlas_office_job_ack(atlas_office_route *,uint64_t id);
void atlas_office_route_destroy(atlas_office_route *);
#endif
