/* MIT: exact source-only companion validation; no actual mapping. */
#include "atlas_boot_sector_resource.h"
#ifdef __KERNEL__
#include <linux/string.h>
#else
#include <string.h>
#endif
static __u32 le32(const __u8 *p){return (__u32)p[0]|((__u32)p[1]<<8)|((__u32)p[2]<<16)|((__u32)p[3]<<24);}
static int zero(const __u8 *p,size_t n){__u8 x=0;for(size_t i=0;i<n;++i)x|=p[i];return x==0;}
int atlas_boot_sector_resource_validate(const __u8 *qmr,size_t qmr_len,
    const __u8 qmr_sha[32],const struct atlas_kio_resource *resources,size_t count,
    const __u8 *qsr,size_t qsr_len,const __u8 qsr_sha[32],
    const struct atlas_kio_resource *sector,atlas_kio_sha256 sha,void *context)
{
    static const __u8 header[8]={'Q','S','R','1',1,6,5,0};
    __u32 profile=0;__u8 digest[32];
    if(!qsr||qsr_len!=ATLAS_BOOT_SECTOR_RECEIPT_BYTES||!qsr_sha||zero(qsr_sha,32)||!sector||!sha)return -1;
    if(atlas_kio_map_validate_profile(qmr,qmr_len,qmr_sha,sha,context,resources,count,&profile)||profile!=ATLAS_KIO_ADMIN_V5)return -1;
    if(sha(context,qsr,qsr_len,digest)||memcmp(digest,qsr_sha,32)||memcmp(qsr,header,8))return -1;
    if(le32(qsr+8)!=0xff200000u||le32(qsr+12)!=0x200000u||
       le32(qsr+16)!=ATLAS_BOOT_SECTOR_RELATIVE||le32(qsr+20)!=0xff200000u+ATLAS_BOOT_SECTOR_RELATIVE||
       le32(qsr+24)!=ATLAS_BOOT_SECTOR_SPAN||le32(qsr+28)!=0x7ffu||
       le32(qsr+32)!=ATLAS_BOOT_SECTOR_READ_MASK||le32(qsr+36)!=ATLAS_BOOT_SECTOR_WRITE_MASK||!zero(qsr+40,8))return -1;
    /* Companion cannot outlive or substitute the exact protected map and
     * its independently pinned generated-inventory and shell hashes. */
    if(memcmp(qsr+48,qmr_sha,32)||memcmp(qsr+80,qmr+96,32)||memcmp(qsr+112,qmr+128,32))return -1;
    if(sector->port!=ATLAS_BOOT_SECTOR_RESOURCE_PORT||sector->base!=0xff200000u+ATLAS_BOOT_SECTOR_RELATIVE||sector->span!=ATLAS_BOOT_SECTOR_SPAN)return -1;
    for(size_t i=0;i<count;i++)if(!(sector->base+sector->span<=resources[i].base||resources[i].base+resources[i].span<=sector->base))return -1;
    return 0;
}
