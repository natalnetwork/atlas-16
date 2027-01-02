#include "atlas_app_state_capture.h"
#include <openssl/crypto.h>

atlas_app_capture_result atlas_app_state_capture_seal(atlas_doc_capture *s,
    const atlas_fwr_ingress *g,const atlas_fwr_receipt *r,
    const void *image,size_t image_size,const void *state,size_t state_size)
{
    atlas_app_capture_result out={0};
    out.code=atlas_doc_capture_check_live(s,g,r);
    if(out.code!=FWR_OK)return out;
    atlas_app_state_result typed=atlas_app_state_encode(image,image_size,state,state_size);
    if(typed.status!=AASC_OK){
        out.codec_status=typed.status;
        if(typed.status==AASC_HASH){
            /* Host crypto failure, not a malformed worksheet. Like a
             * capture seal failure, it cannot leave this lifetime usable.
             */
            out.code=FWR_HASH_FAULT;atlas_doc_capture_revoke(s);
        } else out.code=FWR_INVALID_REQUEST;
        OPENSSL_cleanse(&typed,sizeof typed);return out;
    }
    uint64_t ticket=0;
    out.code=atlas_doc_capture_begin(s,g,r,typed.length,&ticket);
    if(out.code!=FWR_OK){OPENSSL_cleanse(&typed,sizeof typed);return out;}
    out.code=atlas_doc_capture_append(s,g,r,ticket,0,typed.data,typed.length);
    atlas_doc_seal seal={0};
    if(out.code==FWR_OK)out.code=atlas_doc_capture_seal(s,g,r,ticket,&seal);
    if(out.code==FWR_OK){out.kind=typed.kind;out.seal=seal;}
    else {
        /* No partial snapshot remains eligible: release the new ticket,
         * or permanently revoke if a live authority/cleanup failure
         * prevents the normal release. Do not release on begin failure.
         */
        if(atlas_doc_capture_release(s,g,r,ticket)!=FWR_OK)atlas_doc_capture_revoke(s);
    }
    OPENSSL_cleanse(&typed,sizeof typed);
    return out;
}
