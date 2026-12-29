#include "atlasos.h"

int main(void) {
    unsigned int flags = 0;
    flags |= 0x0004U;
    flags |= 0x0001U;
    if ((flags & 0x0004U) != 0 && (flags & 0x0002U) == 0) {
        atlasos_print_text("Bit 2 gesetzt, Bit 1 frei.\n");
    }
    flags &= ~0x0004U;
    atlasos_print_word(flags);
    return (flags == 1);
}
