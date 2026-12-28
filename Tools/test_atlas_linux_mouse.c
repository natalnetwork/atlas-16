#define _POSIX_C_SOURCE 200809L
#include "atlas_linux_mouse.h"
#include <assert.h>
#include <fcntl.h>
#include <linux/input.h>
#include <stdio.h>
#include <unistd.h>
typedef struct{unsigned count;uint16_t x,y,b;int fail;} Sink;
static int sink(void *p,uint16_t x,uint16_t y,uint16_t b){
    Sink *s=p;s->count++;s->x=x;s->y=y;s->b=b;return s->fail;
}
static void event(int fd,unsigned type,unsigned code,int value){
    struct input_event e={.type=type,.code=code,.value=value};assert(write(fd,&e,sizeof(e))==(ssize_t)sizeof(e));
}
int main(void){
    assert(atlas_linux_mouse_path("/dev/input/event0")&&atlas_linux_mouse_path("/dev/input/event123"));
    for(const char **p=(const char *[]){"/dev/input/event","/dev/input/event-1","/dev/input/event1/","/dev/input/by-id/mouse","/tmp/event1","/dev/input/event123456789",NULL};*p;p++)
        assert(!atlas_linux_mouse_path(*p));
    int f[2];assert(pipe(f)==0&&fcntl(f[0],F_SETFL,O_NONBLOCK)==0);
    Sink s={0};atlas_linux_mouse m=ATLAS_LINUX_MOUSE_INIT;
    assert(atlas_linux_mouse_open(&m,"/tmp/untrusted",sink,&s)==-1&&s.count==0);
    /* Inject an explicit test event stream; no real device ever opened. */
    m.fd=f[0];assert(atlas_mouse_attach(&m.input,sink,&s,0)==0&&s.count==1);
    event(f[1],EV_REL,REL_X,100);event(f[1],EV_REL,REL_Y,-100);event(f[1],EV_KEY,BTN_LEFT,1);event(f[1],EV_SYN,SYN_REPORT,0);
    assert(atlas_linux_mouse_pump(&m,2)==0&&s.count==1);
    assert(atlas_linux_mouse_pump(&m,2)==0&&s.count==2&&s.x==527&&s.y==140&&s.b==0x8001);
    assert(atlas_linux_mouse_pump(&m,64)==0&&s.count==2);
    event(f[1],EV_SYN,SYN_DROPPED,0);event(f[1],EV_KEY,BTN_LEFT,0);event(f[1],EV_SYN,SYN_REPORT,0);
    assert(atlas_linux_mouse_pump(&m,64)==2&&m.fd==-1&&s.count==3&&s.b==0);
    assert(atlas_linux_mouse_close(&m)==0&&s.count==3);close(f[1]);
    assert(pipe(f)==0&&fcntl(f[0],F_SETFL,O_NONBLOCK)==0);
    m.fd=f[0];assert(atlas_mouse_attach(&m.input,sink,&s,1)==0&&s.count==4&&s.b==0x8001);
    close(f[1]);assert(atlas_linux_mouse_pump(&m,64)==1&&m.fd==-1&&s.b==0&&s.count==5);
    assert(pipe(f)==0&&fcntl(f[0],F_SETFL,O_NONBLOCK)==0);
    m.fd=f[0];assert(atlas_mouse_attach(&m.input,sink,&s,0)==0);
    s.fail=1;event(f[1],EV_KEY,BTN_LEFT,1);event(f[1],EV_SYN,SYN_REPORT,0);
    assert(atlas_linux_mouse_pump(&m,64)==-1&&m.fd==-1&&m.input.faulted);
    assert(atlas_linux_mouse_close(&m)==-1);close(f[1]);
    puts("PASS explicit native evdev path and bounded stream, dropped input disconnect, EOF, fail closed");return 0;
}
