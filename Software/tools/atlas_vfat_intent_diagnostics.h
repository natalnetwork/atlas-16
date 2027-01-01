#ifndef ATLAS_VFAT_INTENT_DIAGNOSTICS_H
#define ATLAS_VFAT_INTENT_DIAGNOSTICS_H
#include "atlas_vfat_intent_replace.h"
/* Stable plain-language host/operator diagnostics. No state transition,
 * no external operation, no authorization inferred from descriptions. */
const char *atlas_vfat_intent_description(int);
const char *atlas_vfat_recovery_state_description(int);
const char *atlas_vfat_intent_replace_description(const struct atlas_vfat_intent_replace_result *);
const char *atlas_vfat_intent_observation_description(const struct atlas_vfat_intent_observation *);
const char *atlas_vfat_new_state_description(int);
const char *atlas_vfat_intent_create_description(const struct atlas_vfat_intent_create_result *);
const char *atlas_vfat_new_observation_description(const struct atlas_vfat_new_observation *);
const char *atlas_vfat_intent_summary_description(int);
#endif
