#include "atlasos.h"

int add(int a, int b) {
    return a + b;
}

int twice(int n) {
    return add(n, n);
}

int main(void) {
    int result = twice(21);
    atlasos_print_text("Funktion: ");
    atlasos_print_int(result);
    return result;
}
