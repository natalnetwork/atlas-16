#include "atlasos.h"
int main(void) {
int i=1;
int total=0;
int result=0;
while (i<=5) {
  total=total+i;
  atlasos_putc(48+i);
  i=i+1;
}
if (total==15) {
  result=42;
} else {
  result=0;
}
atlasos_putc(10);
return result;
}