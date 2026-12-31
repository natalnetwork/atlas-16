#ifndef ATLAS_FILE_HPS_GRANT_H
#define ATLAS_FILE_HPS_GRANT_H
#include "atlas_file_hps_link.h"
/* Separate relative AFGE port. Trusted serialized supervisor thread
 * only; caller owns privileged ordered access, independent live mount
 * witness and atlas_sup. No device mappings or guest input authority.
 * Startup finish is required before bind. Never retry a lost GO/ACK. */
typedef struct atlas_file_hps_grant atlas_file_hps_grant;
atlas_file_hps_grant *atlas_file_hps_grant_create(const atlas_file_hps_io *,unsigned poll_limit);
void atlas_file_hps_grant_destroy(atlas_file_hps_grant *);
int atlas_file_hps_grant_bind(atlas_file_hps_grant *,atlas_sup *,
 const atlas_fwr_ingress *,const atlas_fwr_receipt *,uint64_t now_ms,uint32_t *epoch,uint16_t *fwr_code);
int atlas_file_hps_grant_pump(atlas_file_hps_grant *,atlas_sup *,uint64_t now_ms);
/* Current actual AFGE status only; no callback recursion, no offer.
 * Caller separately verifies live identity/mount before and after. */
int atlas_file_hps_grant_active(atlas_file_hps_grant *);
int atlas_file_hps_grant_finish(atlas_file_hps_grant *,atlas_sup *);
/* Job variant: retain the durable supervisor journal until AFGE STOP
 * and drain have independently succeeded. If AFGE is ambiguous, fence
 * AFSB without finish; no storage replay or journal release. */
int atlas_file_hps_grant_finish_job(atlas_file_hps_grant *,atlas_sup *);
#endif
