// SPDX-License-Identifier: GPL-2.0-only
/* Static boot anchor. A modular build is intentionally inert; the actual
 * qualified integration must select the built-in boolean Kconfig option. */
#include <linux/device.h>
#include <linux/errno.h>
#include <linux/mutex.h>
#include <linux/random.h>
#include <linux/string.h>
#include "atlas_hps_lifetime_kernel.h"
#include "atlas_hps_resource_map.h"

static DEFINE_MUTEX(anchor_lock);
static struct atlas_lifetime_core anchor; /* never reinitialized */
static struct platform_device *anchor_pdev;
static struct module *anchor_owner;
static __u8 anchor_map[ATLAS_KIO_MAP_SIZE];

int atlas_kio_kernel_claim(const struct atlas_kio_kernel_claim *cfg,struct atlas_lifetime_ticket *out)
{
    __u8 session[16],boot[16],map[ATLAS_KIO_MAP_SIZE];int rc;
    bool module_ref=false,device_ref=false;
    if(!out)return -EINVAL;
    memset(out,0,sizeof *out);
#ifdef MODULE
    /* Cannot maintain an event ledger for a whole boot if unloadable. */
    return -EOPNOTSUPP;
#endif
    if(!cfg||!cfg->pdev||!cfg->reviewed_map||cfg->reviewed_map_size!=sizeof map)return -EINVAL;
    /* Only use the copied map for both validation and later registration. */
    memcpy(map,cfg->reviewed_map,sizeof map);
    rc=atlas_kio_platform_resources_validate(cfg->pdev,map,sizeof map,cfg->qsys_map);
    if(rc)return rc;
    if(!rng_is_initialized())return -EAGAIN;
    get_random_bytes(session,sizeof session);
    mutex_lock(&anchor_lock);
    if(anchor.phase!=AL_IDLE){rc=-EBUSY;goto out;}
    if(!anchor.initialized){
        get_random_bytes(boot,sizeof boot);
        if(atlas_lifetime_init(&anchor,boot)){rc=-EAGAIN;goto out;}
    }
    if(!try_module_get(cfg->owner)){rc=-ENODEV;goto out;}
    module_ref=true;
    if(!get_device(&cfg->pdev->dev)){rc=-ENODEV;goto out;}
    device_ref=true;
    if(atlas_lifetime_claim(&anchor,&cfg->provider,cfg->bitstream,cfg->qsys_map,session,out)){
        rc=-EINVAL;goto out;
    }
    anchor_pdev=cfg->pdev;anchor_owner=cfg->owner;
    memcpy(anchor_map,map,sizeof map);rc=0;
out:
    mutex_unlock(&anchor_lock);
    if(rc){if(device_ref)put_device(&cfg->pdev->dev);if(module_ref)module_put(cfg->owner);}
    return rc;
}
EXPORT_SYMBOL_GPL(atlas_kio_kernel_claim);
int atlas_kio_kernel_boot_identity(__u8 boot[16])
{
    int rc=-ENODATA;
    if(!boot)return -EINVAL;
    memset(boot,0,16);mutex_lock(&anchor_lock);
    if(anchor.initialized){memcpy(boot,anchor.boot,16);rc=0;}
    mutex_unlock(&anchor_lock);return rc;
}
EXPORT_SYMBOL_GPL(atlas_kio_kernel_boot_identity);
int atlas_kio_kernel_step(const struct atlas_lifetime_ticket *t,enum atlas_lifetime_phase phase)
{
    int rc;mutex_lock(&anchor_lock);rc=atlas_lifetime_step(&anchor,t,phase);
    mutex_unlock(&anchor_lock);return rc?-EPERM:0;
}
EXPORT_SYMBOL_GPL(atlas_kio_kernel_step);
void atlas_kio_kernel_fence(const struct atlas_lifetime_ticket *t)
{
    mutex_lock(&anchor_lock);atlas_lifetime_fence(&anchor,t);mutex_unlock(&anchor_lock);
}
EXPORT_SYMBOL_GPL(atlas_kio_kernel_fence);
int atlas_kio_kernel_bind(const struct atlas_lifetime_ticket *t,struct atlas_kio_kernel_binding *b)
{
    int rc=-EPERM;
    if(!b)return -EINVAL;
    memset(b,0,sizeof *b);
    mutex_lock(&anchor_lock);
    if(atlas_lifetime_bind(&anchor,t,&b->pins))goto out;
    /* Recheck the still-owned actual platform descriptors; don't accept a
     * second pdev, user-supplied map or receipt at char-device registration. */
    rc=atlas_kio_platform_resources_validate(anchor_pdev,anchor_map,sizeof anchor_map,b->pins.qsys_map);
    if(rc){
        atlas_lifetime_fence(&anchor,t);(void)atlas_lifetime_detach(&anchor,t);
        memset(b,0,sizeof *b);goto out;
    }
    b->pdev=anchor_pdev;b->owner=anchor_owner;b->context=anchor.provider.context;
out:
    mutex_unlock(&anchor_lock);return rc;
}
int atlas_kio_kernel_observe(const struct atlas_lifetime_ticket *t,struct atlas_kio_snapshot *s)
{
    int rc;mutex_lock(&anchor_lock);rc=atlas_lifetime_observe(&anchor,t,s);
    mutex_unlock(&anchor_lock);return rc;
}
int atlas_kio_kernel_read(const struct atlas_lifetime_ticket *t,__u32 p,__u32 w,__u32 *v)
{
    int rc;mutex_lock(&anchor_lock);rc=atlas_lifetime_read(&anchor,t,p,w,v);
    mutex_unlock(&anchor_lock);return rc;
}
int atlas_kio_kernel_write(const struct atlas_lifetime_ticket *t,__u32 p,__u32 w,__u32 v)
{
    int rc;mutex_lock(&anchor_lock);rc=atlas_lifetime_write(&anchor,t,p,w,v);
    mutex_unlock(&anchor_lock);return rc;
}
void atlas_kio_kernel_detach(const struct atlas_lifetime_ticket *t)
{
    mutex_lock(&anchor_lock);
    atlas_lifetime_fence(&anchor,t);(void)atlas_lifetime_detach(&anchor,t);
    mutex_unlock(&anchor_lock);
}
int atlas_kio_kernel_retire(const struct atlas_lifetime_ticket *t)
{
    struct platform_device *pdev=NULL;struct module *owner=NULL;int rc;
    mutex_lock(&anchor_lock);
    rc=atlas_lifetime_retire(&anchor,t);
    if(!rc){
        pdev=anchor_pdev;owner=anchor_owner;anchor_pdev=NULL;anchor_owner=NULL;
        memset(anchor_map,0,sizeof anchor_map);
    }
    mutex_unlock(&anchor_lock);
    /* Reference-release callbacks must not run under the anchor lock. */
    if(pdev)put_device(&pdev->dev);
    if(pdev)module_put(owner);
    return rc?-EBUSY:0;
}
EXPORT_SYMBOL_GPL(atlas_kio_kernel_retire);
