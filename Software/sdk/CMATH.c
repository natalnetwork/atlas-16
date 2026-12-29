#include "atlasos.h"

int main(void) {
    unsigned int pitch = 16U;
    unsigned int row = 10U;
    unsigned int col = 5U;
    unsigned int offset = row * pitch + col;
    unsigned int mask = 1U << 7;
    int signed_word = 32768;

    atlasos_print_text("Offset: ");
    atlasos_print_word(offset);
    atlasos_print_text("Maske: ");
    atlasos_print_word(mask);
    atlasos_print_text("Signed: ");
    atlasos_print_int(signed_word >> 4);
    return offset;
}
