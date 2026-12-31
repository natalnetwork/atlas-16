// SPDX-License-Identifier: GPL-2.0-only
/* Validate actual Linux platform resource descriptors, not map them. */
#include <crypto/hash.h>
#include <linux/err.h>
#include <linux/ioport.h>
#include <linux/module.h>
#include <linux/platform_device.h>
#include <linux/slab.h>
#include <linux/string.h>
#include "atlas_hps_resource_map.h"

static int map_sha(void *unused,const __u8 *data,size_t size,__u8 out[32])
{
    struct crypto_shash *tfm;struct shash_desc *desc;int rc;
    (void)unused;
    if(size!=ATLAS_KIO_MAP_SIZE)return -EINVAL;
    tfm=crypto_alloc_shash("sha256",0,0);
    if(IS_ERR(tfm))return PTR_ERR(tfm);
    desc=kmalloc(sizeof *desc+crypto_shash_descsize(tfm),GFP_KERNEL);
    if(!desc){crypto_free_shash(tfm);return -ENOMEM;}
    desc->tfm=tfm;rc=crypto_shash_digest(desc,data,(unsigned int)size,out);
    kfree(desc);crypto_free_shash(tfm);return rc;
}
int atlas_kio_platform_resources_validate_profile(struct platform_device *pdev,const __u8 *map,size_t len,const __u8 expected_sha[32],__u32 *profile)
{
    static const char *const names[]={"atb2","afsm","afsb","afge","adw1"};
    struct atlas_kio_resource actual[ATLAS_KIO_MAP_WINDOWS];
    unsigned int count=0,i,j;
    if(!profile)return -EINVAL;
    *profile=0;
    if(!pdev)return -EINVAL;
    for(i=0;i<pdev->num_resources;++i){
        struct resource *r=&pdev->resource[i];
        if(resource_type(r)!=IORESOURCE_MEM)continue;
        if(count>=ATLAS_KIO_MAP_WINDOWS||!r->name||r->end<r->start||r->end>0xffffffffu)return -EINVAL;
        for(j=0;j<ATLAS_KIO_MAP_WINDOWS;++j)if(!strcmp(r->name,names[j]))break;
        if(j==ATLAS_KIO_MAP_WINDOWS)return -EINVAL;
        actual[count++]=(struct atlas_kio_resource){j+1,r->start,(__u64)r->end-r->start+1};
    }
    if(count!=ATLAS_KIO_MAP_WINDOWS)return -EINVAL;
    return atlas_kio_map_validate_profile(map,len,expected_sha,map_sha,NULL,actual,count,profile)?-EINVAL:0;
}
int atlas_kio_platform_resources_validate(struct platform_device *pdev,const __u8 *map,size_t len,const __u8 expected_sha[32])
{
    __u32 profile=0;
    return atlas_kio_platform_resources_validate_profile(pdev,map,len,expected_sha,&profile)||profile!=ATLAS_KIO_ADMIN_V3?-EINVAL:0;
}
EXPORT_SYMBOL_GPL(atlas_kio_platform_resources_validate);
EXPORT_SYMBOL_GPL(atlas_kio_platform_resources_validate_profile);
