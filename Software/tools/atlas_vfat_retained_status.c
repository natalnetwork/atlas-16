#include "atlas_vfat_retained_status_internal.h"
#include "atlas_vfat_intent.h"
#include <openssl/crypto.h>
int atlas_vfat_retained_status_observe_guarded(int root,atlas_vfat_exchange_guard_fn guard,void *context,
                                       struct atlas_vfat_retained_status *out){
    if(!out)return AVI_INTENT_INVALID;
    *out=(struct atlas_vfat_retained_status){
        AVRS_VERSION,AVI_INTENT_INVALID,0,AVRS_OUTCOME_UNKNOWN|AVRS_DO_NOT_RETRY};
    if(!guard||!context||root<0)return AVI_INTENT_INVALID;
    struct atlas_vfat_intent_summary s={0};
    int rc=atlas_vfat_intent_summary_guarded(root,guard,context,&s);
    if(!rc&&guard(context,root))rc=AVI_INTENT_LOST;
    if(!rc&&(s.profile!=AVI_PROFILE_CREATE&&s.profile!=AVI_PROFILE_REPLACE))rc=AVI_INTENT_CORRUPT;
    out->code=(uint32_t)rc;
    if(!rc){out->profile=s.profile;out->flags|=AVRS_RETAINED_PRESENT;}
    OPENSSL_cleanse(&s,sizeof s);
    return rc;
}
int atlas_vfat_retained_status_observe(atlas_mount_witness *w,int root,
                                       struct atlas_vfat_retained_status *out){
    return atlas_vfat_retained_status_observe_guarded(root,atlas_mount_witness_guard,w,out);
}
