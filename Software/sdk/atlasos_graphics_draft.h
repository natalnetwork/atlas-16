#ifndef ATLASOS_GRAPHICS_DRAFT_H
#define ATLASOS_GRAPHICS_DRAFT_H
/* Atlas C target contract, experimental graphics ABI 1.1.
 * This header is not a linked host library and is not yet an implemented
 * Atlas C compiler binding. The explicit test/reference profile uses
 * the same SYS operands as Atlas BASIC and AtlasPython. */
#include <stdint.h>
#define ATLASOS_GRAPHICS_ABI_DRAFT 0x0101u
#define ATLASOS_CAP_GRAPHICS_DRAFT 0x0002u
#define ATLASOS_SYS_GFX_WIDTH_DRAFT 5u
#define ATLASOS_SYS_GFX_HEIGHT_DRAFT 6u
#define ATLASOS_SYS_GFX_CLEAR_DRAFT 7u
#define ATLASOS_SYS_GFX_FILL_RECT_DRAFT 8u
#define ATLASOS_SYS_GFX_PRESENT_DRAFT 9u
uint16_t atlasos_gfx_width(void);
uint16_t atlasos_gfx_height(void);
void atlasos_gfx_clear(uint16_t rgb332);
void atlasos_fill_rect(int16_t x,int16_t y,uint16_t w,uint16_t h,uint16_t rgb332);
/* Stage presentation; no display publish until successful guest HALT
 * and trusted renderer completion. Failure returns graphics trap. */
void atlasos_present(void);
#endif
