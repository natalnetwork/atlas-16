// SPDX-License-Identifier: GPL-2.0-only
/* Source candidate: actual full RBF load through the exclusive Linux
 * Cyclone V manager. No probe, firmware pathname, raw MMIO or user ABI.
 * Physical reset/isolation/drain/continuity are separately mandatory. */
#include <crypto/hash.h>
#include <linux/err.h>
#include <linux/kconfig.h>
#include <linux/mm.h> /* kvmalloc/kvfree declarations in Linux 5.15 */
#include <linux/sched/task.h>
#include <linux/slab.h>
#include <linux/string.h>
#include "atlas_hps_socfpga_image.h"

bool atlas_socfpga_worker(const struct atlas_socfpga_image *s)
{return s&&s->manager&&s->worker==current&&(current->flags&PF_KTHREAD);}
void atlas_socfpga_fence(struct atlas_socfpga_image *s)
{if(s){atlas_image_fence(&s->policy);s->configured=false;}}

#if IS_BUILTIN(CONFIG_FPGA) && IS_ENABLED(CONFIG_OF) && !defined(MODULE)
static int image_sha(void *unused,const __u8 *data,size_t size,__u8 out[32])
{
    struct crypto_shash *tfm;struct shash_desc *desc;int rc;
    (void)unused;
    if(!size||size>ATLAS_RBF_MAX)return -EINVAL;
    tfm=crypto_alloc_shash("sha256",0,0);
    if(IS_ERR(tfm))return PTR_ERR(tfm);
    desc=kmalloc(sizeof *desc+crypto_shash_descsize(tfm),GFP_KERNEL);
    if(!desc){crypto_free_shash(tfm);return -ENOMEM;}
    desc->tfm=tfm;rc=crypto_shash_digest(desc,data,(unsigned int)size,out);
    kfree(desc);crypto_free_shash(tfm);return rc;
}
static int manager_program(void *context,const __u8 *data,size_t size)
{
    struct atlas_socfpga_image *s=context;struct fpga_image_info *info=s->load_info;
    if(!atlas_socfpga_worker(s)||!info)return -EPERM;
    /* Full raw RBF via the owned manager, not external configuration,
     * partial reconfiguration, a filename, SG from userspace or raw IO.
     * Allocate info before verification and the immediate pre-load guard. */
    info->flags=0;info->buf=(const char *)data;info->count=size;
    return fpga_mgr_load(s->manager,info);
}
static int manager_operating(void *context)
{
    struct atlas_socfpga_image *s=context;struct fpga_manager *m=s->manager;
    /* m->state is a cached framework state, not independent hardware
     * evidence. The audited Cyclone V provider must have a real state
     * callback. A provider with an error status cannot attest operating. */
    return m&&m->mops&&m->mops->state&&m->mops->state(m)==FPGA_MGR_STATE_OPERATING&&
        (!m->mops->status||!m->mops->status(m));
}
static int manager_safe(void *context)
{
    struct atlas_socfpga_image *s=context;
    return s->check_safe&&s->check_safe(s->safe_context)==1;
}
static struct atlas_image_ops manager_ops(struct atlas_socfpga_image *s)
{return (struct atlas_image_ops){s,image_sha,manager_program,manager_safe,manager_operating};}
int atlas_socfpga_acquire(struct atlas_socfpga_image *s,struct device *dev,struct device_node *node,const __u8 pin[32],size_t size)
{
    struct fpga_manager *m;int rc;
    if(!s||s->manager||s->lw_diag_hold||!dev||!node||!(current->flags&PF_KTHREAD)||
       !of_device_is_compatible(node,"altr,socfpga-fpga-mgr"))return -EINVAL;
    if(atlas_image_init(&s->policy,pin,size))return -EINVAL;
    m=of_fpga_mgr_get(node);
    if(IS_ERR(m)){rc=PTR_ERR(m);goto clear;}
    if(m->dev.of_node!=node||!m->mops||!m->mops->state||!m->mops->write_init||
       !m->mops->write||!m->mops->write_complete){rc=-ENODEV;goto put;}
    rc=fpga_mgr_lock(m);if(rc)goto put;
    /* Hold mutex for the whole event, not just load. Dedicated worker
     * must survive until retirement; no arbitrary process unlock. */
    get_task_struct(current);s->worker=current;s->manager=m;s->dev=dev;return 0;
put:
    fpga_mgr_put(m);
clear:
    memset(s,0,sizeof *s);return rc;
}
int atlas_socfpga_program(struct atlas_socfpga_image *s,const __u8 *bytes,size_t size,int (*check_safe)(void *),void *context)
{
    __u8 *private;struct atlas_image_ops ops;int rc;
    if(!atlas_socfpga_worker(s)||s->lw_diag_hold||s->configured||!check_safe||!bytes||!size||size>ATLAS_RBF_MAX||
       size!=s->policy.size){atlas_socfpga_fence(s);return -EINVAL;}
    private=kvmalloc(size,GFP_KERNEL);if(!private){atlas_socfpga_fence(s);return -ENOMEM;}
    /* The same kernel-owned, aligned copy is hashed, passed to the manager,
     * rehashed and freed. A changed caller buffer cannot change the image
     * once this copy has been made and checked against the trusted pin. */
    memcpy(private,bytes,size);
    s->load_info=fpga_image_info_alloc(s->dev);
    if(!s->load_info){kvfree(private);atlas_socfpga_fence(s);return -ENOMEM;}
    s->check_safe=check_safe;s->safe_context=context;ops=manager_ops(s);
    rc=atlas_image_program(&s->policy,&ops,private,size);
    s->check_safe=NULL;s->safe_context=NULL;fpga_image_info_free(s->load_info);s->load_info=NULL;kvfree(private);
    if(rc){atlas_socfpga_fence(s);return -EIO;}
    s->configured=true;return 0;
}
int atlas_socfpga_witness(struct atlas_socfpga_image *s,struct atlas_lifetime_evidence *e,int include_image)
{
    struct atlas_image_ops ops=manager_ops(s);
    if(atlas_image_merge_witness(&s->policy,&ops,e,include_image)){
        atlas_socfpga_fence(s);return -EIO;
    }
    return 0;
}
void atlas_socfpga_release(struct atlas_socfpga_image *s)
{
    if(!atlas_socfpga_worker(s)||s->lw_diag_hold)return;
    fpga_mgr_unlock(s->manager);fpga_mgr_put(s->manager);put_task_struct(s->worker);
    memset(s,0,sizeof *s);
}
#else
/* Generic compile-only module or kernel lacking the target FPGA
 * framework: no claim can succeed. Never emulate manager authority. */
int atlas_socfpga_acquire(struct atlas_socfpga_image *s,struct device *dev,struct device_node *node,const __u8 pin[32],size_t size)
{(void)s;(void)dev;(void)node;(void)pin;(void)size;return -EOPNOTSUPP;}
int atlas_socfpga_program(struct atlas_socfpga_image *s,const __u8 *bytes,size_t size,int (*check_safe)(void *),void *context)
{(void)bytes;(void)size;(void)check_safe;(void)context;atlas_socfpga_fence(s);return -EOPNOTSUPP;}
int atlas_socfpga_witness(struct atlas_socfpga_image *s,struct atlas_lifetime_evidence *e,int include_image)
{(void)s;(void)include_image;if(e)memset(e,0,sizeof *e);return -EOPNOTSUPP;}
void atlas_socfpga_release(struct atlas_socfpga_image *s){(void)s;}
#endif
