#include "atlas_boot_media_session.h"

static void local_close(atlas_boot_media_session *m)
{
    m->guard.faulted=true;
    m->service.faulted=true;
    m->service.armed=false;
    if(m->owns_disk){atlas_image_close(&m->disk);m->owns_disk=false;}
}
static atlas_service_result fault(atlas_boot_media_session *m,atlas_service_result result)
{
    local_close(m);m->stage=ATLAS_BOOT_MEDIA_FAULTED;m->last_result=result;
    return result;
}
atlas_service_result atlas_boot_media_begin(atlas_boot_media_session *m,
    atlas_sector_bus lower,void *context,atlas_boot_sector_fence fence,
    uint64_t epoch,uint32_t session,const char *path,const uint8_t expected[32])
{
    if(!m||m->stage!=ATLAS_BOOT_MEDIA_NEW||m->owns_disk||m->disk.fd!=-1)
        return ATLAS_SERVICE_PROTOCOL_ERROR;
    if(!fence||!epoch||!session||!lower.read||!lower.write)
        return fault(m,ATLAS_SERVICE_PROTOCOL_ERROR);
    if(!fence(context,epoch))return fault(m,ATLAS_SERVICE_LINK_ERROR);
    m->image_attempted=true;
    m->image_status=atlas_boot_disk_open(&m->disk,path,expected);
    if(m->image_status!=ATLAS_BOOT_DISK_OK)return fault(m,ATLAS_SERVICE_PROTOCOL_ERROR);
    m->owns_disk=true;
    /* The long snapshot copy may outlive its admission observation. */
    if(atlas_boot_sector_guard_open(&m->guard,lower,context,fence,epoch))
        return fault(m,ATLAS_SERVICE_LINK_ERROR);
    atlas_service_result r=atlas_sector_service_arm_readonly(&m->service,
        atlas_boot_sector_guard_bus(&m->guard),&m->disk,session);
    if(r!=ATLAS_SERVICE_ARMED)return fault(m,r);
    if(!fence(context,epoch))return fault(m,ATLAS_SERVICE_LINK_ERROR);
    m->stage=ATLAS_BOOT_MEDIA_RUNNING;m->last_result=r;return r;
}
atlas_service_result atlas_boot_media_poll(atlas_boot_media_session *m)
{
    if(!m)return ATLAS_SERVICE_PROTOCOL_ERROR;
    if(m->stage==ATLAS_BOOT_MEDIA_FAULTED)return m->last_result;
    if(m->stage!=ATLAS_BOOT_MEDIA_RUNNING||!m->owns_disk)return ATLAS_SERVICE_PROTOCOL_ERROR;
    if(!m->guard.fence(m->guard.fence_context,m->guard.epoch))
        return fault(m,ATLAS_SERVICE_LINK_ERROR);
    atlas_service_result r=atlas_sector_service_poll(&m->service);
    /* Only these two expected guest input errors can leave a boot-media
     * session alive. An uncertain tag, link, reset or internal read/seal
     * error retires the local service, including a generic STALE result
     * that does not always make the generic service's own fault sticky. */
    if(r!=ATLAS_SERVICE_IDLE&&r!=ATLAS_SERVICE_COMPLETE&&
       !(r==ATLAS_SERVICE_MEDIA_ERROR&&(m->service.media_status==ATLAS_IMAGE_BOUNDS||m->service.media_status==ATLAS_IMAGE_READ_ONLY)))
        return fault(m,r);
    if(!m->guard.fence(m->guard.fence_context,m->guard.epoch))
        return fault(m,ATLAS_SERVICE_LINK_ERROR);
    m->last_result=r;return r;
}
void atlas_boot_media_stop(atlas_boot_media_session *m)
{
    if(!m||m->stage==ATLAS_BOOT_MEDIA_FAULTED||m->stage==ATLAS_BOOT_MEDIA_STOPPED)return;
    local_close(m);m->stage=ATLAS_BOOT_MEDIA_STOPPED;m->last_result=ATLAS_SERVICE_PROTOCOL_ERROR;
}
