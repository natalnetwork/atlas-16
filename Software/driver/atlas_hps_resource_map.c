/* MIT — immutable map artifact validation, not device access. */
#include "atlas_hps_resource_map.h"
#ifdef __KERNEL__
#include <linux/string.h>
#else
#include <string.h>
#endif
int atlas_kio_platform_plan(const struct atlas_kio_platform_descriptor *d,size_t count,
    struct atlas_kio_resource out[ATLAS_KIO_MAP_WINDOWS])
{
    static const char *const names[ATLAS_KIO_MAP_WINDOWS]={"atb2","afsm","afsb","afge","adw1"};
    struct atlas_kio_resource tmp[ATLAS_KIO_MAP_WINDOWS];__u32 seen=0;
    if(!out)return -1;
    memset(out,0,sizeof tmp);
    if(!d||count!=ATLAS_KIO_MAP_WINDOWS)return -1;
    for(unsigned i=0;i<ATLAS_KIO_MAP_WINDOWS;++i){
        unsigned j;
        if(d[i].is_mem!=1||!d[i].name||d[i].end<d[i].start||d[i].end>0xffffffffu)return -1;
        for(j=0;j<ATLAS_KIO_MAP_WINDOWS;++j)if(!strcmp(d[i].name,names[j]))break;
        if(j==ATLAS_KIO_MAP_WINDOWS||(seen&(1u<<j)))return -1;
        seen|=1u<<j;
        tmp[i]=(struct atlas_kio_resource){j+1,d[i].start,d[i].end-d[i].start+1};
    }
    if(seen!=31)return -1;
    memcpy(out,tmp,sizeof tmp);return 0;
}
static __u32 le32(const __u8 *p)
{return (__u32)p[0]|((__u32)p[1]<<8)|((__u32)p[2]<<16)|((__u32)p[3]<<24);}
static int zero(const __u8 *p,size_t n)
{__u8 x=0;for(size_t i=0;i<n;++i)x|=p[i];return x==0;}
int atlas_kio_map_validate_profile(const __u8 *map,size_t len,const __u8 expected_sha[32],atlas_kio_sha256 sha,void *context,
    const struct atlas_kio_resource *resources,size_t count,__u32 *profile)
{
    static const __u8 magic[8]={'Q','M','R','1',1,5,0,0};
    static const __u8 continuity[8]={'Q','M','R','2',2,5,4,0};
    static const __u8 hid[8]={'Q','M','R','3',3,5,5,0};
    /* Exact Cyclone V DE10-Nano LW aperture independently observed in
     * Stage A .sopcinfo, and proposed profile-v3 relative ranges. The
     * Python gate also compares both actual generated CPU views and
     * independently hashes full QIP/source/HDL inventory. No caller can
     * replace these locations with other addresses by supplying JSON. */
    static const __u32 offsets[5]={0x40000,0x40880,0x40400,0x40800,0x40900};
    static const __u32 spans[5]={256,128,1024,128,128};
    __u8 digest[32];__u32 seen=0,version=0;
    if(!profile)return -1;
    *profile=0;
    if(!map||len!=ATLAS_KIO_MAP_SIZE||!expected_sha||zero(expected_sha,32)||!sha||!resources||count!=ATLAS_KIO_MAP_WINDOWS)return -1;
    if(sha(context,map,len,digest)||memcmp(digest,expected_sha,32)||
       le32(map+8)!=0xff200000u||le32(map+12)!=0x200000u||zero(map+96,32)||zero(map+128,32))return -1;
    if(!memcmp(map,magic,8))version=ATLAS_KIO_ADMIN_V3;
    else if(!memcmp(map,continuity,8))version=ATLAS_KIO_ADMIN_V4;
    else if(!memcmp(map,hid,8))version=ATLAS_KIO_ADMIN_V5;
    else return -1;
    for(unsigned i=0;i<5;++i){
        const __u8 *p=map+16+16*i;
        if(le32(p)!=i+1||le32(p+4)!=offsets[i]||le32(p+8)!=0xff200000u+offsets[i]||le32(p+12)!=spans[i])return -1;
    }
    for(unsigned i=0;i<5;++i){
        const struct atlas_kio_resource *r=&resources[i];
        if(!r->port||r->port>5)return -1;
        unsigned j=r->port-1;
        if((seen&(1u<<j))||r->base!=0xff200000u+offsets[j]||r->span!=spans[j])return -1;
        seen|=1u<<j;
    }
    if(seen!=31)return -1;
    *profile=version;return 0;
}
int atlas_kio_map_validate(const __u8 *map,size_t len,const __u8 expected_sha[32],atlas_kio_sha256 sha,void *context,
    const struct atlas_kio_resource *resources,size_t count)
{
    __u32 profile=0;
    return atlas_kio_map_validate_profile(map,len,expected_sha,sha,context,resources,count,&profile)||profile!=ATLAS_KIO_ADMIN_V3?-1:0;
}
