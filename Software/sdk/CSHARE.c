#include "atlasos.h"

int element(int value) {
    int a[16] = {value};
    return a[0];
}

int main(void) {
    int sum = element(10) + element(11) + element(12) + element(9);
    atlasos_print_text("Geteilte Funktion: ");
    atlasos_print_int(sum);
    return sum;
}
