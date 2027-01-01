#ifndef ATLAS_VFAT_INTENT_REPLACE_H
#define ATLAS_VFAT_INTENT_REPLACE_H
#include "atlas_vfat_intent.h"
/* Independently qualified privileged volume provider. Must observe the
 * exact FD and return a nonzero stable receipt; actual provider is not
 * yet qualified on the board. A guest value or FAT serial alone is not
 * a provider. All caller buffers and contexts have serialized lifetime. */
typedef int (*atlas_vfat_volume_observe_fn)(void *,int,uint8_t[32]);
struct atlas_vfat_intent_replace_result {
    int intent_code;struct atlas_vfat_exchange_result exchange;
    int intent_persisted,replacement_started;
};
struct atlas_vfat_intent_observation {
    int intent_code;struct atlas_vfat_exchange_result exchange;
    struct atlas_vfat_recovery_report report;
};
/* Explicit trusted replacement; success only after durable intent and
 * already verified replacement. New transaction directory is required.
 * Existing/uncertain evidence never authorizes replay or repair. */
int atlas_vfat_intent_replace_guarded(atlas_vfat_exchange *,const char *,const void *,size_t,const void *,size_t,
    int,atlas_vfat_exchange_guard_fn,void *,const uint8_t[16],atlas_vfat_volume_observe_fn,void *,
    struct atlas_vfat_intent_replace_result *);
/* Observes the same independently identified external volume against a
 * retained record; does not execute, repair, clear or release anything. */
int atlas_vfat_intent_inspect_guarded(int,atlas_vfat_exchange_guard_fn,void *,atlas_vfat_volume_observe_fn,void *,
    int,atlas_vfat_exchange_guard_fn,void *,const uint8_t[16],struct atlas_vfat_intent_observation *);
/* Durable NOREPLACE creation is a separate wire and API. Observed new
 * content may predate the attempt; never interpret as proof of commit. */
struct atlas_vfat_intent_create_result {
    int intent_code;struct atlas_vfat_exchange_result exchange;
    int intent_persisted,creation_started;
};
enum atlas_vfat_new_observation_state {AVXN_CONFLICT,AVXN_ABSENT,AVXN_STAGED,AVXN_NEW_PRESENT};
struct atlas_vfat_new_observation {
    int intent_code;struct atlas_vfat_exchange_result exchange;
    /* state uses AVXN_*; match is only AVXR_MATCH_NEW, never MATCH_OLD. */
    struct atlas_vfat_recovery_report report;
};
int atlas_vfat_intent_create_new_guarded(atlas_vfat_exchange *,const char *,const void *,size_t,
    int,atlas_vfat_exchange_guard_fn,void *,const uint8_t[16],atlas_vfat_volume_observe_fn,void *,struct atlas_vfat_intent_create_result *);
int atlas_vfat_intent_inspect_new_guarded(int,atlas_vfat_exchange_guard_fn,void *,atlas_vfat_volume_observe_fn,void *,
    int,atlas_vfat_exchange_guard_fn,void *,const uint8_t[16],struct atlas_vfat_new_observation *);
#endif
