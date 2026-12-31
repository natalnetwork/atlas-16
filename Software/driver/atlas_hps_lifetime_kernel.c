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
#include "atlas_hps_socfpga_image.h"

static DEFINE_MUTEX(anchor_lock);
static struct atlas_lifetime_core anchor; /* never reinitialized */
static struct platform_device *anchor_pdev;
static struct module *anchor_owner;
static __u8 anchor_map[ATLAS_KIO_MAP_SIZE];
static __u32 anchor_admin_profile;
static struct atlas_socfpga_image anchor_image;
static struct atlas_lifetime_provider physical;

/* A board callback can witness reset, bridges, continuity and actual
 * map, NOT the loaded image identity. Only the manager owned and
 * programmed by this anchor may contribute that evidence. */
static int platform_witness(void *context,struct atlas_lifetime_evidence *e)
{
    if(physical.observe(context,e))return -1;
    return atlas_socfpga_witness(&anchor_image,e,anchor.phase!=AL_FENCED&&anchor_image.configured);
}
static void platform_revoke(void *context)
{
    atlas_socfpga_fence(&anchor_image);
    physical.revoke(context);
}

int atlas_kio_kernel_claim(const struct atlas_kio_kernel_claim *cfg,struct atlas_lifetime_ticket *out)
{
    __u8 session[16],boot[16],map[ATLAS_KIO_MAP_SIZE];__u32 profile=0;int rc;
    bool module_ref=false,device_ref=false;
    struct atlas_lifetime_provider wrapped;
    struct atlas_kio_kernel_claim claim;
    if(!out)return -EINVAL;
    memset(out,0,sizeof *out);
#ifdef MODULE
    /* Cannot maintain an event ledger for a whole boot if unloadable. */
    return -EOPNOTSUPP;
#endif
    if(!cfg)return -EINVAL;
    claim=*cfg;cfg=&claim;
    if(!cfg->pdev||!cfg->manager_node||!cfg->reviewed_map||cfg->reviewed_map_size!=sizeof map||
       !cfg->provider.context||!cfg->provider.observe||!cfg->provider.read32||
       !cfg->provider.write32||!cfg->provider.revoke)return -EINVAL;
    /* Use claim/map snapshots, not a mutable provider request. */
    memcpy(map,cfg->reviewed_map,sizeof map);
    rc=atlas_kio_platform_resources_validate_profile(cfg->pdev,map,sizeof map,cfg->qsys_map,&profile);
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
    rc=atlas_socfpga_acquire(&anchor_image,&cfg->pdev->dev,cfg->manager_node,cfg->bitstream,cfg->rbf_size);
    if(rc)goto out;
    physical=cfg->provider;wrapped=physical;wrapped.observe=platform_witness;wrapped.revoke=platform_revoke;
    if(atlas_lifetime_claim(&anchor,&wrapped,cfg->bitstream,cfg->qsys_map,session,out)){
        atlas_socfpga_release(&anchor_image);memset(&physical,0,sizeof physical);rc=-EINVAL;goto out;
    }
    anchor_pdev=cfg->pdev;anchor_owner=cfg->owner;
    memcpy(anchor_map,map,sizeof map);anchor_admin_profile=profile;rc=0;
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
    int rc=-1;
    mutex_lock(&anchor_lock);
    if(atlas_socfpga_worker(&anchor_image)&&(phase==AL_ASSERTED||phase==AL_LIVE))
        rc=atlas_lifetime_step(&anchor,t,phase);
    mutex_unlock(&anchor_lock);return rc?-EPERM:0;
}
EXPORT_SYMBOL_GPL(atlas_kio_kernel_step);
static int program_guard(void *context)
{
    const struct atlas_lifetime_ticket *t=context;
    return atlas_lifetime_verify_asserted(&anchor,t)==0;
}
int atlas_kio_kernel_program(const struct atlas_lifetime_ticket *t,const __u8 *bytes,size_t size)
{
    int rc=-EPERM;struct atlas_lifetime_ticket pinned;
    if(!t)return -EINVAL;
    pinned=*t;t=&pinned;
    mutex_lock(&anchor_lock);
    if(!atlas_socfpga_worker(&anchor_image)||atlas_lifetime_verify_asserted(&anchor,t))goto out;
    rc=atlas_socfpga_program(&anchor_image,bytes,size,program_guard,&pinned);
    if(rc||atlas_lifetime_step(&anchor,t,AL_CONFIGURED)){
        atlas_lifetime_fence(&anchor,t);rc=-EIO;
    }
out:
    mutex_unlock(&anchor_lock);return rc;
}
EXPORT_SYMBOL_GPL(atlas_kio_kernel_program);
void atlas_kio_kernel_fence(const struct atlas_lifetime_ticket *t)
{
    mutex_lock(&anchor_lock);atlas_lifetime_fence(&anchor,t);mutex_unlock(&anchor_lock);
}
EXPORT_SYMBOL_GPL(atlas_kio_kernel_fence);
int atlas_kio_kernel_bind(const struct atlas_lifetime_ticket *t,struct atlas_kio_kernel_binding *b)
{
    int rc=-EPERM;__u32 profile=0;
    if(!b)return -EINVAL;
    memset(b,0,sizeof *b);
    mutex_lock(&anchor_lock);
    if(atlas_lifetime_bind(&anchor,t,&b->pins))goto out;
    /* Recheck the still-owned actual platform descriptors; don't accept a
     * second pdev, user-supplied map or receipt at char-device registration. */
    rc=atlas_kio_platform_resources_validate_profile(anchor_pdev,anchor_map,sizeof anchor_map,b->pins.qsys_map,&profile);
    if(rc||profile!=anchor_admin_profile){
        rc=-EINVAL;
        atlas_lifetime_fence(&anchor,t);(void)atlas_lifetime_detach(&anchor,t);
        memset(b,0,sizeof *b);goto out;
    }
    b->admin_profile=profile;b->pdev=anchor_pdev;b->owner=anchor_owner;b->context=anchor.provider.context;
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
    rc=-1;
    if(atlas_socfpga_worker(&anchor_image))rc=atlas_lifetime_retire(&anchor,t);
    if(!rc){
        atlas_socfpga_release(&anchor_image);memset(&physical,0,sizeof physical);
        pdev=anchor_pdev;owner=anchor_owner;anchor_pdev=NULL;anchor_owner=NULL;
        memset(anchor_map,0,sizeof anchor_map);anchor_admin_profile=0;
    }
    mutex_unlock(&anchor_lock);
    /* Reference-release callbacks must not run under the anchor lock. */
    if(pdev)put_device(&pdev->dev);
    if(pdev)module_put(owner);
    return rc?-EBUSY:0;
}
EXPORT_SYMBOL_GPL(atlas_kio_kernel_retire);
