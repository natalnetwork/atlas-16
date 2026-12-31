#ifndef ATLAS_AWD_READER_H
#define ATLAS_AWD_READER_H
#include <stddef.h>
#include <stdint.h>
/* AWD1 structural reader: no allocation, bytewise LE parsing, no file
 * access. The caller owns an immutable buffer across the call/visitor.
 * Image records are bounded *encoded* data; full raster decoding and
 * actual visual validation remain an independent requirement. */
enum atlas_awd_code {
    AWD_OK=0, AWD_ARGUMENT=1, AWD_TRUNCATED=2, AWD_HEADER=3,
    AWD_BOUNDS=4, AWD_TEXT=5, AWD_IMAGE=6, AWD_CANONICAL=7,
    AWD_STOP=8
};
enum atlas_awd_kind {AWD_PARAGRAPH=0,AWD_RUN=1,AWD_PICTURE=2};
typedef struct {
    uint16_t margins[4],paragraphs,items,images,reserved;
    uint32_t text_bytes,image_bytes;
} atlas_awd_info;
typedef struct {
    uint8_t kind,alignment,tab_count,font,half_points,flags,mime,reserved;
    uint16_t paragraph_index,item_index,item_count,width,height,pixel_width,pixel_height,desc_length;
    uint32_t tabs_offset,payload_offset,payload_length,desc_offset;
} atlas_awd_event;
typedef int (*atlas_awd_visit)(void *,const atlas_awd_event *);
/* Both APIs clear info on malformed input and return an error offset.
 * walk validates the entire immutable document before its first
 * callback; return AWD_STOP if a visitor explicitly rejects an event.
 * No document mutations. On STOP, the fully validated info remains. */
int atlas_awd_validate(const void *,size_t,atlas_awd_info *,size_t *);
int atlas_awd_walk(const void *,size_t,atlas_awd_visit,void *,atlas_awd_info *,size_t *);
#endif
