#ifndef ATLAS_R12_APERTURE_GUARD_H
#define ATLAS_R12_APERTURE_GUARD_H
#include <linux/types.h>
/* Pure 32-bit HPS address classification. Half-open, non-wrapping
 * byte spans; both prohibited aperture boundaries are page-aligned. */
static inline int atlas_r12_span_allowed(__u64 start,__u64 size)
{
    const __u64 limit=0x100000000ULL;
    __u64 end;
    if(start>=limit||!size||size>limit-start)return 0;
    end=start+size;
    if(start<0xfc000000ULL&&end>0xc0000000ULL)return 0;
    if(start<0xff400000ULL&&end>0xff200000ULL)return 0;
    return 1;
}
static inline int atlas_r12_pfn_allowed(__u64 pfn,__u64 offset,__u64 size)
{
    if(pfn>=0x100000ULL||offset>=4096ULL)return 0;
    /* The entire page containing a byte is mapped. Aperture edges
       are 4 KiB-aligned, so overlap of requested bytes is sufficient. */
    return atlas_r12_span_allowed((pfn<<12)+offset,size);
}
#endif
