#define _POSIX_C_SOURCE 200809L
#include "atlas_linux_mouse.h"
#include <errno.h>
#include <fcntl.h>
#include <linux/input.h>
#include <stddef.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <unistd.h>
#define LIMIT 64u
#define BIT_BYTES(max) ((max)/8u+1u)
static bool has(const unsigned char *bits,unsigned n){return (bits[n/8u]>>(n%8u))&1u;}
bool atlas_linux_mouse_path(const char *path){
    static const char prefix[]="/dev/input/event";
    if(!path||strncmp(path,prefix,sizeof(prefix)-1u))return false;
    unsigned n=0;
    for(const char *s=path+sizeof(prefix)-1u;*s;++s){
        if(*s<'0'||*s>'9'||++n>6)return false;
    }
    return n!=0;
}
static bool state(int fd,uint16_t *buttons){
    unsigned char key[BIT_BYTES(KEY_MAX)]={0};
    if(ioctl(fd,EVIOCGKEY(sizeof key),key)<0)return false;
    *buttons=(uint16_t)((has(key,BTN_LEFT)?1:0)|(has(key,BTN_RIGHT)?2:0)|(has(key,BTN_MIDDLE)?4:0)|(has(key,BTN_TOUCH)?8:0));
    return true;
}
static bool relative_mouse(int fd){
    struct stat st;int version=0;
    unsigned char ev[BIT_BYTES(EV_MAX)]={0},rel[BIT_BYTES(REL_MAX)]={0},key[BIT_BYTES(KEY_MAX)]={0};
    if(fstat(fd,&st)||!S_ISCHR(st.st_mode)||major(st.st_rdev)!=13||ioctl(fd,EVIOCGVERSION,&version)<0||
       ioctl(fd,EVIOCGBIT(0,sizeof ev),ev)<0||!has(ev,EV_REL)||!has(ev,EV_KEY)||
       ioctl(fd,EVIOCGBIT(EV_REL,sizeof rel),rel)<0||!has(rel,REL_X)||!has(rel,REL_Y)||
       ioctl(fd,EVIOCGBIT(EV_KEY,sizeof key),key)<0||!has(key,BTN_LEFT))return false;
    // Refuse composite nodes exposing actual keyboard keys. Only a
    // separately selected relative pointer device is permitted.
    for(unsigned i=1;i<BTN_MISC;++i)if(has(key,i))return false;
    return true;
}
static bool drain(int fd){
    struct input_event buf[LIMIT];
    // Bound initial drain; don't process stale records from before attach.
    for(unsigned i=0;i<16;++i){
        ssize_t n=read(fd,buf,sizeof buf);
        if(n<0&&(errno==EAGAIN||errno==EWOULDBLOCK))return true;
        if(n<0&&errno==EINTR)continue;
        if(n<=0||n%(ssize_t)sizeof(buf[0]))return false;
    }
    return false;
}
int atlas_linux_mouse_open(atlas_linux_mouse *m,const char *path,atlas_mouse_emit emit,void *context){
    if(!m||m->fd>=0||m->input.faulted||m->input.attached||!emit||!atlas_linux_mouse_path(path))return -1;
    int fd=open(path,O_RDONLY|O_NONBLOCK|O_CLOEXEC|O_NOFOLLOW);uint16_t b;
    if(fd<0)return -1;
    if(!relative_mouse(fd)||!drain(fd)||!state(fd,&b)||atlas_mouse_attach(&m->input,emit,context,b)){
        close(fd);return -1;
    }
    m->fd=fd;return 0;
}
int atlas_linux_mouse_close(atlas_linux_mouse *m){
    if(!m)return -1;
    int ret=atlas_mouse_disconnect(&m->input);
    if(m->fd>=0){close(m->fd);m->fd=-1;}
    return ret;
}
void atlas_linux_mouse_abort(atlas_linux_mouse *m){
    if(!m)return;
    if(m->fd>=0){close(m->fd);m->fd=-1;}
    m->input.attached=false;m->input.faulted=true;
}
int atlas_linux_mouse_pump(atlas_linux_mouse *m,unsigned max_events){
    if(!m||m->fd<0||!max_events||max_events>LIMIT||m->input.faulted)return -1;
    struct input_event ev[LIMIT];
    ssize_t n=read(m->fd,ev,max_events*sizeof(ev[0]));
    if(n<0&&(errno==EAGAIN||errno==EWOULDBLOCK||errno==EINTR))return 0;
    if(n<=0||n%(ssize_t)sizeof(ev[0]))return atlas_linux_mouse_close(m)?-1:1;
    for(size_t i=0;i<(size_t)n/sizeof ev[0];++i){
        if(atlas_mouse_event(&m->input,ev[i].type,ev[i].code,ev[i].value)<0){
            (void)atlas_linux_mouse_close(m);return -1;
        }
        // Do not replay queued old button transitions after SYN_DROPPED.
        // Closing the old fd discards the queue; explicit reopen obtains
        // fresh EVIOCGKEY and the guest's initial-held suppression.
        if(ev[i].type==EV_SYN&&ev[i].code==SYN_DROPPED)
            return atlas_linux_mouse_close(m)?-1:2;
    }
    return 0;
}
