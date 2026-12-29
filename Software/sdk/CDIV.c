#include "atlasos.h"
int main(void) {
    int total=100;
    int group=7;
    int quotient=total/group;
    int remainder=total%group;
    atlasos_print_text("Gruppen: ");
    atlasos_print_int(quotient);
    atlasos_print_text("Rest: ");
    atlasos_print_int(remainder);
    return remainder;
}
