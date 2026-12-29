#include "atlasos.h"
int main(void) {
    int values[4]={9,12,15,6};
    int i=0;
    int sum=0;
    for(i=0;i<4;i++){
        sum+=values[i];
    }
    atlasos_print_text("Summe: ");
    atlasos_print_int(sum);
    return sum;
}
