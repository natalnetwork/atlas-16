#include "atlasos.h"

int main(void) {
    int i = 0;
    int sum = 0;
    for (i = 1; i <= 5; i++) {
        if (i == 3) {
            continue;
        }
        sum += i;
    }
    atlasos_print_text("Summe ohne 3:\n");
    atlasos_print_int(sum);
    return 42;
}
