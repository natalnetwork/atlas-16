#include "atlasos.h"

int clamp(int n) {
    if (n < 0) {
        return 0;
    }
    if (n > 42) {
        return 42;
    }
    return n;
}

int main(void) {
    int result = clamp(73);
    atlasos_print_text("Fruehe Rueckgabe: ");
    atlasos_print_int(result);
    return result;
}
