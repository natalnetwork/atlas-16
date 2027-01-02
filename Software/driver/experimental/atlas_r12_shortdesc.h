#ifndef ATLAS_R12_SHORTDESC_H
#define ATLAS_R12_SHORTDESC_H
#ifdef __KERNEL__
#include <linux/atlas_r12_aperture_guard.h>
#else
#include "atlas_r12_aperture_guard.h"
#endif
enum atlas_r12_desc_kind {ATLAS_R12_DESC_BAD=-1,ATLAS_R12_DESC_FAULT=0,
    ATLAS_R12_DESC_MAP=1,ATLAS_R12_DESC_TABLE=2};
static inline enum atlas_r12_desc_kind atlas_r12_l1_desc(__u32 d,__u64 *base,__u64 *size)
{
    if(!base||!size)return ATLAS_R12_DESC_BAD;
    *base=*size=0;
    if(!(d&3u))return ATLAS_R12_DESC_FAULT;
    if((d&3u)==1u){
        *base=d&0xfffffc00u;*size=1024;
        return atlas_r12_span_allowed(*base,*size)?ATLAS_R12_DESC_TABLE:ATLAS_R12_DESC_BAD;
    }
    /* Sections, including PXN variant; reject all supersections
       (possible >32-bit physical address) in this restricted profile. */
    if(d&0x40000u)return ATLAS_R12_DESC_BAD;
    *base=d&0xfff00000u;*size=0x100000;
    return atlas_r12_span_allowed(*base,*size)?ATLAS_R12_DESC_MAP:ATLAS_R12_DESC_BAD;
}
static inline enum atlas_r12_desc_kind atlas_r12_l2_desc(__u32 d,__u64 *base,__u64 *size)
{
    if(!base||!size)return ATLAS_R12_DESC_BAD;
    *base=*size=0;
    if(!(d&3u))return ATLAS_R12_DESC_FAULT;
    if((d&3u)==1u){*base=d&0xffff0000u;*size=65536;}
    else {*base=d&0xfffff000u;*size=4096;}
    return atlas_r12_span_allowed(*base,*size)?ATLAS_R12_DESC_MAP:ATLAS_R12_DESC_BAD;
}
#endif
