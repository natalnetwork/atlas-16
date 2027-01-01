// SPDX-License-Identifier: GPL-2.0-only
#include <linux/errno.h>
#include <linux/io.h>
#include <linux/ioport.h>
#include <linux/kconfig.h>
#include <linux/sched/task.h>
#include <linux/string.h>
#include "atlas_hps_r8_window_kernel.h"
#if IS_BUILTIN(CONFIG_ATLAS16_SOCFPGA_BRIDGE_READBACK) && !defined(MODULE)
/* Exact QMR3 map from the independently reviewed R8 fitted design. */
static const __u8 qmr3_pin[32]={
 0xf2,0xcf,0x93,0x4d,0xa6,0x86,0x78,0xcc,0x4a,0x28,0x8d,0xd6,0x2d,0x03,0x6e,0x27,
 0x4f,0x99,0xe8,0x65,0x38,0xde,0xfa,0x7a,0x53,0xc0,0x0e,0x6e,0xa5,0x35,0x27,0x2c
};
static int eligible(void *ctx)
{
 struct atlas_r8_window_kernel *k=ctx;
 if(k->worker!=current||!(current->flags&PF_KTHREAD)||!k->pdev)return -EPERM;
 return k->authority.eligible(k->authority.context);
}
static int reserve(void *ctx,const struct atlas_kio_resource *r,void **handle)
{
 (void)ctx;
 *handle=request_mem_region(r->base,r->span,"atlas16-r8");
 return *handle?0:-EBUSY;
}
static int map(void *ctx,const struct atlas_kio_resource *r,void **handle)
{
 (void)ctx;
 *handle=(void __force *)ioremap(r->base,r->span);
 return *handle?0:-ENOMEM;
}
static void unmap(void *ctx,const struct atlas_kio_resource *r,void *handle)
{(void)ctx;(void)r;iounmap((void __iomem __force *)handle);}
static void release(void *ctx,const struct atlas_kio_resource *r,void *handle)
{(void)ctx;(void)handle;release_mem_region(r->base,r->span);}
static void drop_refs(struct atlas_r8_window_kernel *k)
{
 put_device(&k->pdev->dev);put_task_struct(k->worker);
 k->pdev=NULL;k->worker=NULL;memset(&k->authority,0,sizeof k->authority);
}
int atlas_r8_window_kernel_open(struct atlas_r8_window_kernel *k,struct platform_device *pdev,const __u8 *map_data,size_t map_len,const struct atlas_r8_window_authority *authority)
{
 struct atlas_kio_platform_descriptor desc[ATLAS_KIO_MAP_WINDOWS];
 struct atlas_kio_resource actual[ATLAS_KIO_MAP_WINDOWS];
 struct atlas_r8_window_ops ops={k,eligible,reserve,map,unmap,release};
 __u32 profile=0;unsigned i;
 if(!k||k->worker||k->pdev||k->lease.attempted||!(current->flags&PF_KTHREAD)||
    !authority||!authority->context||!authority->eligible||!pdev||!map_data)return -EPERM;
 if(atlas_kio_platform_resources_validate_profile(pdev,map_data,map_len,qmr3_pin,&profile)||profile!=ATLAS_KIO_ADMIN_V5)return -EINVAL;
 for(i=0;i<ATLAS_KIO_MAP_WINDOWS;++i){
  struct resource *r=&pdev->resource[i];
  desc[i]=(struct atlas_kio_platform_descriptor){r->name,r->start,r->end,resource_type(r)==IORESOURCE_MEM};
 }
 if(atlas_kio_platform_plan(desc,ATLAS_KIO_MAP_WINDOWS,actual))return -EINVAL;
 get_device(&pdev->dev);get_task_struct(current);
 k->pdev=pdev;k->worker=current;k->authority=*authority;
 if(atlas_r8_window_open(&k->lease,actual,ATLAS_KIO_MAP_WINDOWS,&ops)){drop_refs(k);return -EIO;}
 return 0;
}
int atlas_r8_window_kernel_close(struct atlas_r8_window_kernel *k)
{
 if(!k||k->worker!=current||!k->pdev||atlas_r8_window_close(&k->lease))return -EPERM;
 drop_refs(k);return 0;
}
#else
int atlas_r8_window_kernel_open(struct atlas_r8_window_kernel *k,struct platform_device *p,const __u8 *m,size_t n,const struct atlas_r8_window_authority *a)
{(void)k;(void)p;(void)m;(void)n;(void)a;return -EOPNOTSUPP;}
int atlas_r8_window_kernel_close(struct atlas_r8_window_kernel *k){(void)k;return -EOPNOTSUPP;}
#endif
