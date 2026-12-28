/* Experimental graphics reference; normal ROM rejects SYS 5..9. */
#include "atlasos_graphics_draft.h"

int main(void) {
    atlasos_gfx_clear(3);
    atlasos_fill_rect(101, 100, 7, 4, 224);
    atlasos_present();
    atlasos_putc(71);
    atlasos_putc(82);
    atlasos_putc(65);
    atlasos_putc(80);
    atlasos_putc(72);
    atlasos_putc(73);
    atlasos_putc(67);
    atlasos_putc(83);
    atlasos_putc(32);
    atlasos_putc(79);
    atlasos_putc(75);
    atlasos_putc(10);
    return 42;
}
