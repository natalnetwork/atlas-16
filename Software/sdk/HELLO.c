/* Atlas C 0.1: bounded PC cross-compiler, API 1.0. */
#include "atlasos.h"

int main(void) {
    int result = 41 + atlasos_version();
    atlasos_putc(72);
    atlasos_putc(69);
    atlasos_putc(76);
    atlasos_putc(76);
    atlasos_putc(79);
    atlasos_putc(32);
    atlasos_putc(65);
    atlasos_putc(84);
    atlasos_putc(76);
    atlasos_putc(65);
    atlasos_putc(83);
    atlasos_putc(49);
    atlasos_putc(54);
    atlasos_putc(10);
    return result;
}
