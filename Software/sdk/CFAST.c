#include "atlasos.h"
/* Ein Rahmen, vier Aufrufstellen, direkte gepruefte Rueckspruenge. */
int element(int value) {
    int a[16] = {value};
    return a[0];
}
int main(void) {
    int total = element(10) + element(11) + element(12) + element(9);
    atlasos_print_text("Direkte Rueckkehr: ");
    atlasos_print_int(total);
    return total;
}
