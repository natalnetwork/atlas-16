// SPDX-License-Identifier: GPL-2.0-only
/* Atlas16 exclusive Linux character-device wrapper. The actual board
 * configuration/reset/resource provider is intentionally not registered
 * by this module. With no qualified provider there is no device node. */
#include <linux/compat.h>
#include <linux/cred.h>
#include <linux/fs.h>
#include <linux/kref.h>
#include <linux/miscdevice.h>
#include <linux/module.h>
#include <linux/mutex.h>
#include <linux/pid.h>
#include <linux/platform_device.h>
#include <linux/sched/signal.h>
#include <linux/slab.h>
#include <linux/uaccess.h>
#include <linux/user_namespace.h>
#include "atlas_hps_transport_chrdev.h"
#include "atlas_hps_continuity_policy.h"
#include "atlas_hps_resource_map.h"

struct atlas_kio_chrdev {
    struct miscdevice misc;
    struct mutex lock;
    struct kref refs;
    struct atlas_kio_core core;
    struct atlas_continuity_policy continuity;
    struct module *provider_owner;
    struct atlas_lifetime_ticket ticket;
    void *provider_context;
    int (*authorize)(void *,const struct cred *);
    struct file *owner_file;
    struct pid *owner_tgid;
    const struct cred *owner_cred;
    bool offline;
};
static int kernel_error(int code)
{
    switch(code){
    case ATLAS_KIO_OK:return 0;
    case ATLAS_KIO_INVALID:return -EINVAL;
    case ATLAS_KIO_DENIED:return -EPERM;
    case ATLAS_KIO_NOTTY:return -ENOTTY;
    case ATLAS_KIO_USER_FAULT:return -EFAULT;
    default:return -EIO; /* potentially accepted, never retry */
    }
}
static void free_registration(struct kref *ref)
{kfree(container_of(ref,struct atlas_kio_chrdev,refs));}
static bool authorized(struct atlas_kio_chrdev *d)
{
    /* Namespace-root is not physical hardware authority. In addition,
     * the provider verifies its dedicated service credential/policy. */
    return current_user_ns()==&init_user_ns&&
        d->authorize(d->provider_context,current_cred())==1;
}
static int atlas_kio_open(struct inode *inode,struct file *file)
{
    struct miscdevice *misc=file->private_data;
    struct atlas_kio_chrdev *d=container_of(misc,struct atlas_kio_chrdev,misc);
    int rc;
    mutex_lock(&d->lock);
    if(d->offline){rc=-ENODEV;goto out;}
    if(d->owner_file){rc=-EBUSY;goto out;}
    /* A provider module cannot disappear while an open file can call it. */
    if(!try_module_get(d->provider_owner)){rc=-ENODEV;goto out;}
    if(!authorized(d)){rc=-EPERM;goto put_module;}
    rc=nonseekable_open(inode,file);
    if(rc)goto put_module;
    rc=kernel_error(atlas_kio_core_open(&d->core,file));
    if(rc)goto put_module;
    d->owner_file=file;d->owner_tgid=get_task_pid(current,PIDTYPE_TGID);
    d->owner_cred=get_current_cred();
    kref_get(&d->refs);file->private_data=d;
    goto out;
put_module:
    module_put(d->provider_owner);
out:
    mutex_unlock(&d->lock);return rc;
}
struct user_copy_context {void __user *arg;};
static int copy_input(void *context,void *dst,size_t size)
{
    struct user_copy_context *u=context;
    /* Do not sleep on a malicious userfaultfd while holding the device
     * lifecycle mutex. Trusted client must prefault its small ABI buffer. */
    return copy_from_user_nofault(dst,u->arg,size)!=0;
}
static int copy_output(void *context,const void *src,size_t size)
{
    struct user_copy_context *u=context;
    return copy_to_user_nofault(u->arg,src,size)!=0;
}
static long atlas_kio_ioctl(struct file *file,unsigned int command,unsigned long arg)
{
    struct atlas_kio_chrdev *d=file->private_data;
    struct user_copy_context u={(void __user *)arg};
    const struct atlas_kio_copy copy={&u,copy_input,copy_output};
    int rc;
    mutex_lock(&d->lock);
    if(d->offline){rc=-ENODEV;goto out;}
    /* A passed/inherited FD, PID reuse or credential change cannot
     * transmit commands. Threads of the pinned credential/TGID are
     * serialized. Kernel file identity never comes from user data. */
    if(d->owner_file!=file||task_tgid(current)!=d->owner_tgid){rc=-EPERM;goto out;}
    /* Loss of the actual owner's credential/provider policy is sticky,
     * unlike a foreign process's denied attempt to use a passed FD. */
    rc=kernel_error(atlas_kio_core_user_call(&d->core,file,
        current_cred()==d->owner_cred&&authorized(d),command,&copy));
out:
    mutex_unlock(&d->lock);return rc;
}
static int atlas_kio_release(struct inode *inode,struct file *file)
{
    struct atlas_kio_chrdev *d=file->private_data;
    (void)inode;
    mutex_lock(&d->lock);
    if(d->owner_file==file){
        if(!d->offline)atlas_kio_core_close(&d->core,file);
        put_pid(d->owner_tgid);put_cred(d->owner_cred);
        d->owner_file=NULL;d->owner_tgid=NULL;d->owner_cred=NULL;
    }
    mutex_unlock(&d->lock);
    module_put(d->provider_owner);
    kref_put(&d->refs,free_registration);return 0;
}
static const struct file_operations atlas_kio_fops={
    .owner=THIS_MODULE,.open=atlas_kio_open,.release=atlas_kio_release,
    .unlocked_ioctl=atlas_kio_ioctl,
#ifdef CONFIG_COMPAT
    .compat_ioctl=compat_ptr_ioctl,
#endif
    /* No mmap, read, write, arbitrary seek or reset interface. */
};
/* The actual receipt is minted by the boot-lived anchor, not by a
 * provider's registration callback. Relative I/O also passes through
 * the anchor mutex so a stale ticket cannot touch a new event. */
static int anchor_observe(void *context,struct atlas_kio_snapshot *s)
{
    struct atlas_kio_chrdev *d=context;return atlas_kio_kernel_observe(&d->ticket,s);
}
static int anchor_read(void *context,__u32 p,__u32 w,__u32 *v)
{
    struct atlas_kio_chrdev *d=context;return atlas_kio_kernel_read(&d->ticket,p,w,v);
}
static int anchor_write(void *context,__u32 p,__u32 w,__u32 v)
{
    struct atlas_kio_chrdev *d=context;return atlas_kio_kernel_write(&d->ticket,p,w,v);
}
static void anchor_fence(void *context)
{
    struct atlas_kio_chrdev *d=context;atlas_kio_kernel_fence(&d->ticket);
}
int atlas_kio_chrdev_register(const struct atlas_kio_registration *cfg,struct atlas_kio_chrdev **out)
{
    struct atlas_kio_chrdev *d;struct atlas_kio_kernel_binding binding;int rc;
    if(!out)return -EINVAL;
    *out=NULL;
    if(!cfg||!cfg->authorize)return -EINVAL;
    d=kzalloc(sizeof *d,GFP_KERNEL);if(!d)return -ENOMEM;
    d->ticket=cfg->ticket;
    /* Bind only once, after witnessed reset/config/release, and enforce
     * the reviewed QMR1/QMR2 against the same actual owned pdev before misc
     * registration. No provider-supplied receipt, pdev or map here. */
    rc=atlas_kio_kernel_bind(&d->ticket,&binding);
    if(rc){kfree(d);return rc;}
    {
        const struct atlas_kio_backend backend={d,anchor_observe,anchor_read,anchor_write,anchor_fence};
        rc=kernel_error(atlas_kio_core_init_profile(&d->core,&binding.pins,&backend,binding.admin_profile,
            binding.admin_profile>=ATLAS_KIO_ADMIN_V4?&d->continuity:NULL));
    }
    if(rc)goto detach;
    d->provider_owner=binding.owner;d->provider_context=binding.context;d->authorize=cfg->authorize;
    mutex_init(&d->lock);kref_init(&d->refs);
    d->misc.minor=MISC_DYNAMIC_MINOR;d->misc.name="atlas16-transport";
    d->misc.fops=&atlas_kio_fops;d->misc.mode=0600;d->misc.parent=&binding.pdev->dev;
    rc=misc_register(&d->misc);
    if(rc){atlas_kio_core_shutdown(&d->core);goto detach;}
    *out=d;return 0;
detach:
    atlas_kio_kernel_detach(&d->ticket);kfree(d);return rc;
}
EXPORT_SYMBOL_GPL(atlas_kio_chrdev_register);
void atlas_kio_chrdev_unregister(struct atlas_kio_chrdev *d)
{
    if(!d)return;
    /* Do not take device lock during misc_deregister: misc_open invokes
     * the driver's open with misc mutex held. Once removed, the initial
     * registration reference keeps the object alive until this function
     * returns; existing descriptors hold their own references. */
    misc_deregister(&d->misc);
    mutex_lock(&d->lock);d->offline=true;atlas_kio_core_shutdown(&d->core);
    mutex_unlock(&d->lock);
    atlas_kio_kernel_detach(&d->ticket);
    kref_put(&d->refs,free_registration);
}
EXPORT_SYMBOL_GPL(atlas_kio_chrdev_unregister);
static int __init atlas_kio_init(void){return 0;}
static void __exit atlas_kio_exit(void){}
module_init(atlas_kio_init);module_exit(atlas_kio_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Atlas16 protected relative transport wrapper (no physical provider)");
