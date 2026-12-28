#include "atlasos_graphics_draft.h"
int main(void) {
 int x=10; int i=0;
 atlasos_gfx_clear(3);
 while(i<4) {
  atlasos_fill_rect(x,20,7,4,224);
  x=x+10; i=i+1;
 }
 atlasos_present();
 return 42;
}
