#include "atlas_vfat_intent_diagnostics.h"
const char *atlas_vfat_intent_description(int code){
    switch(code){
        case AVI_INTENT_OK:return "Internal transaction intent saved or independently observed; not media authorization.";
        case AVI_INTENT_INVALID:return "Invalid private transaction directory, identifier, file name or bounded file size.";
        case AVI_INTENT_BUSY:return "Transaction directory is locked by another operation; leave it unchanged.";
        case AVI_INTENT_LOST:return "The trusted transaction directory or volume identity was lost; preserve evidence.";
        case AVI_INTENT_IO:return "Internal intent storage access or hash computation failed; external replacement is blocked.";
        case AVI_INTENT_EXISTS:return "An existing transaction record or directory entry prevents new intent creation; do not retry it.";
        case AVI_INTENT_CORRUPT:return "Transaction record is incomplete, damaged or structurally invalid; leave it unchanged.";
        case AVI_INTENT_MISMATCH:return "Expected transaction or independently observed volume identity does not match the retained record.";
        case AVI_INTENT_UNCERTAIN:return "Internal intent persistence is uncertain; preserve even a partial record and do not retry.";
        case AVI_INTENT_NOT_FOUND:return "No retained transaction record was found; do not infer that an earlier replacement never occurred.";
        default:return "Unknown intent result; stop and retain all available evidence.";
    }
}
const char *atlas_vfat_recovery_state_description(int state){
    switch(state){
        case AVXR_UNRECOGNIZED:return "Observed file state is unrecognized; do not modify target, stage or backup automatically.";
        case AVXR_OLD_ONLY:return "Only the target matches expected old content; this is not proof of transaction commit or rollback.";
        case AVXR_NEW_STAGED:return "Target matches old content and a staged file matches new content; leave both unchanged.";
        case AVXR_OLD_BACKUP:return "Target is absent; the staged new file and verified old backup remain. Do not repair automatically.";
        case AVXR_NEW_WITH_BACKUP:return "Target matches new content and the old backup remains; do not delete the backup automatically.";
        case AVXR_NEW_ONLY:return "Only the target matches expected new content; this is not proof of transaction commit or physical durability.";
        case AVXR_CONTENT_EQUIVALENT:return "Target content is identical to both expectations; the operation history cannot be inferred.";
        default:return "Unknown recovery observation; preserve every remaining entry.";
    }
}
const char *atlas_vfat_intent_replace_description(const struct atlas_vfat_intent_replace_result *r){
    if(!r||(r->intent_persisted!=0&&r->intent_persisted!=1)||(r->replacement_started!=0&&r->replacement_started!=1)||
       (r->replacement_started&&!r->intent_persisted)||(r->intent_code!=AVI_INTENT_OK&&r->intent_persisted)||
       (r->exchange.code==AVX_OK&&(!r->intent_persisted||!r->replacement_started)))
        return "Inconsistent replacement result; stop, preserve evidence and do not retry.";
    if(!r->replacement_started){
        if(r->intent_code==AVI_INTENT_UNCERTAIN)return "No external replacement started: internal record persistence uncertain. Preserve it; do not retry.";
        if(r->intent_persisted)return "No external replacement started: a retained intent exists but its live identity check failed. Do not retry.";
        return "No external replacement started: durable intent verification was blocked. See the intent code; preserve existing evidence.";
    }
    if(r->exchange.code==AVX_OK)return "Replacement and final readback verified; retain intent evidence. Physical media durability is not independently proven.";
    if(r->exchange.code==AVX_VERIFY)return "Expected old file content mismatch. Replacement refused; retain transaction evidence and inspect independently.";
    if(r->exchange.code==AVX_UNKNOWN||r->exchange.code==AVX_RECOVERY||r->exchange.code==AVX_LOST)
        return "External replacement state is uncertain or the live identity was lost. Preserve remaining files; do not retry or repair automatically.";
    return "Replacement failed after admission. Inspect the retained record and file state; do not retry automatically.";
}
const char *atlas_vfat_intent_observation_description(const struct atlas_vfat_intent_observation *r){
    if(!r||r->intent_code!=AVI_INTENT_OK||r->exchange.code!=AVX_OK)return "No recovery conclusion: identity, retained record or read-only content inspection failed. Leave the volume unchanged.";
    return atlas_vfat_recovery_state_description((int)r->report.state);
}

const char *atlas_vfat_new_state_description(int state){
    switch(state){
    case AVXN_CONFLICT:return "Creation evidence contains an unknown, competing or backup entry. Preserve all files; do not retry or repair automatically.";
    case AVXN_ABSENT:return "Target, stage and backup are absent. This is not proof that no earlier creation occurred.";
    case AVXN_STAGED:return "Target is absent and the stage matches the expected new content. Do not publish it automatically.";
    case AVXN_NEW_PRESENT:return "Only the target matches expected new content. It may have existed before the attempt; this is not proof of commit.";
    default:return "Unknown creation observation; preserve every remaining entry.";
    }
}
const char *atlas_vfat_intent_create_description(const struct atlas_vfat_intent_create_result *r){
    if(!r||(r->intent_persisted!=0&&r->intent_persisted!=1)||(r->creation_started!=0&&r->creation_started!=1)||
       (r->creation_started&&!r->intent_persisted)||(r->intent_code!=AVI_INTENT_OK&&r->intent_persisted)||
       (r->exchange.code==AVX_OK&&(!r->intent_persisted||!r->creation_started)))
        return "Inconsistent creation result; stop, preserve evidence and do not retry.";
    if(!r->creation_started){
        if(r->intent_code==AVI_INTENT_UNCERTAIN)return "No external creation started: internal record persistence uncertain. Preserve it; do not retry.";
        return "No external creation started: durable intent or live identity verification was blocked. Preserve existing evidence.";
    }
    if(r->exchange.code==AVX_OK)return "No-replace creation and final readback verified; retain intent evidence. Physical media durability is not independently proven.";
    if(r->exchange.code==AVX_EXISTS)return "Target already exists or a competitor won publication; it was not overwritten. Inspect retained evidence; do not retry automatically.";
    if(r->exchange.code==AVX_UNKNOWN||r->exchange.code==AVX_RECOVERY||r->exchange.code==AVX_LOST)
        return "External creation state is uncertain or the live identity was lost. Preserve remaining files; do not retry or repair automatically.";
    return "Creation failed after admission. Inspect the retained record and file state; do not retry automatically.";
}
const char *atlas_vfat_new_observation_description(const struct atlas_vfat_new_observation *r){
    if(!r||r->intent_code!=AVI_INTENT_OK||r->exchange.code!=AVX_OK)return "No creation recovery conclusion: identity, retained record or read-only content inspection failed. Leave the volume unchanged.";
    return atlas_vfat_new_state_description((int)r->report.state);
}

/* Unlike a guarded media observation, this only describes internal evidence.
 * Explicitly distinguish an absent record from an absent external write. */
const char *atlas_vfat_intent_summary_description(int code){
    switch(code){
        case AVI_INTENT_OK:return "Retained intent record readable; external outcome unknown, not a media identity match. Preserve evidence and do not retry.";
        case AVI_INTENT_INVALID:return "Invalid internal diagnostic directory or request; do not retry the external operation.";
        case AVI_INTENT_BUSY:return "Internal evidence directory is locked; preserve it and do not retry the external operation.";
        case AVI_INTENT_LOST:return "Trusted internal evidence directory identity lost; preserve it and do not retry.";
        case AVI_INTENT_IO:return "Internal evidence read failed; external outcome unknown. Preserve it and do not retry.";
        case AVI_INTENT_EXISTS:return "Unexpected existing record; preserve evidence and do not retry.";
        case AVI_INTENT_CORRUPT:return "Retained record damaged or malformed; preserve evidence and do not retry.";
        case AVI_INTENT_MISMATCH:return "Evidence identity mismatch; preserve evidence and do not retry.";
        case AVI_INTENT_UNCERTAIN:return "Evidence state uncertain; preserve even partial records and do not retry.";
        case AVI_INTENT_NOT_FOUND:return "No internal intent found; not proof that no external write occurred. Do not retry.";
        default:return "Unknown internal evidence result; preserve evidence and do not retry.";
    }
}
