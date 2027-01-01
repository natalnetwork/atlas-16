#define _POSIX_C_SOURCE 200809L
#include "atlas_linux_keyboard.h"
#include <errno.h>
#include <fcntl.h>
#include <linux/input.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <unistd.h>
#define LIMIT 64u
#define BIT_BYTES(max) ((max)/8u+1u)
static bool has(const unsigned char *bits,unsigned n){return (bits[n/8u]>>(n%8u))&1u;}
bool atlas_linux_keyboard_path(const char *path){
    static const char prefix[]="/dev/input/event";
    if(!path||strncmp(path,prefix,sizeof(prefix)-1u))return false;
    unsigned n=0;for(const char *s=path+sizeof(prefix)-1u;*s;++s)if(*s<'0'||*s>'9'||++n>6)return false;
    return n!=0;
}
static bool is_keyboard(int fd){
    struct stat st;int ver=0;uint8_t ev[BIT_BYTES(EV_MAX)]={0},k[BIT_BYTES(KEY_MAX)]={0},led[BIT_BYTES(LED_MAX)]={0};
    if(fstat(fd,&st)||!S_ISCHR(st.st_mode)||major(st.st_rdev)!=13||ioctl(fd,EVIOCGVERSION,&ver)<0||ioctl(fd,EVIOCGBIT(0,sizeof ev),ev)<0||!has(ev,EV_KEY)||!has(ev,EV_LED)||ioctl(fd,EVIOCGBIT(EV_KEY,sizeof k),k)<0||ioctl(fd,EVIOCGBIT(EV_LED,sizeof led),led)<0)return false;
    return has(k,KEY_A)&&has(k,KEY_Z)&&has(k,KEY_ENTER)&&has(k,KEY_SPACE)&&has(led,LED_CAPSL);
}
static bool state(int fd,uint8_t keys[ATLAS_KBD_BITMAP_BYTES],bool *caps){
    uint8_t leds[BIT_BYTES(LED_MAX)]={0};memset(keys,0,ATLAS_KBD_BITMAP_BYTES);
    if(ioctl(fd,EVIOCGKEY(ATLAS_KBD_BITMAP_BYTES),keys)<0||ioctl(fd,EVIOCGLED(sizeof leds),leds)<0)return false;
    *caps=has(leds,LED_CAPSL);return true;
}
static bool drain(int fd){
    struct input_event b[LIMIT];
    for(unsigned i=0;i<16;i++){ssize_t n=read(fd,b,sizeof b);if(n<0&&(errno==EAGAIN||errno==EWOULDBLOCK))return true;if(n<0&&errno==EINTR)continue;if(n<=0||n%(ssize_t)sizeof(b[0]))return false;}
    return false;
}
int atlas_linux_keyboard_open(atlas_linux_keyboard *k,const char *path,atlas_keyboard_emit emit,void *ctx){
    if(!k||k->fd>=0||k->input.faulted||k->input.attached||!emit||!atlas_linux_keyboard_path(path))return -1;
    int fd=open(path,O_RDONLY|O_NONBLOCK|O_CLOEXEC|O_NOFOLLOW);uint8_t keys[ATLAS_KBD_BITMAP_BYTES];bool caps;
    if(fd<0)return -1;
    if(!is_keyboard(fd)||!drain(fd)||!state(fd,keys,&caps)||atlas_keyboard_attach(&k->input,emit,ctx,keys,caps)){close(fd);return -1;}
    k->fd=fd;return 0;
}
int atlas_linux_keyboard_close(atlas_linux_keyboard *k){
    if(!k)return -1;
    int r=k->input.attached?atlas_keyboard_disconnect(&k->input):-1;
    if(k->fd>=0){close(k->fd);k->fd=-1;}return r;
}
static int lose(atlas_linux_keyboard *k){(void)atlas_linux_keyboard_close(k);return -1;}
int atlas_linux_keyboard_poll(atlas_linux_keyboard *k){
    if(!k||k->fd<0||!k->input.attached||k->input.faulted)return -1;
    struct input_event b[LIMIT];ssize_t n=read(k->fd,b,sizeof b);
    if(n<0&&(errno==EAGAIN||errno==EWOULDBLOCK||errno==EINTR))return 0;
    if(n<=0||n%(ssize_t)sizeof(b[0]))return lose(k);
    for(size_t i=0;i<(size_t)n/sizeof(b[0]);i++){
        int r=atlas_keyboard_event(&k->input,b[i].type,b[i].code,b[i].value);
        if(r<0)return lose(k);
        if(r==2){
            // Discard the rest of the stale batch and pending records;
            // a fresh snapshot does not replay keys that were already held.
            uint8_t keys[ATLAS_KBD_BITMAP_BYTES];bool caps;
            if(!drain(k->fd)||!state(k->fd,keys,&caps)||atlas_keyboard_resync(&k->input,keys,caps))return lose(k);
            break;
        }
    }
    return 0;
}
