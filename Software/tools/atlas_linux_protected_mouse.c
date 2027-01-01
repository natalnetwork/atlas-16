#define _POSIX_C_SOURCE 200809L
#include "atlas_linux_protected_mouse.h"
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
bool atlas_linux_protected_mouse_path(const char *path)
{
 static const char prefix[]="/dev/input/event";
 if(!path||strncmp(path,prefix,sizeof(prefix)-1u))return false;
 unsigned n=0;for(const char *s=path+sizeof(prefix)-1u;*s;++s)if(*s<'0'||*s>'9'||++n>6)return false;
 return n!=0;
}
static bool is_mouse(int fd)
{
 struct stat st;int ver=0;uint8_t ev[BIT_BYTES(EV_MAX)]={0},k[BIT_BYTES(KEY_MAX)]={0},rel[BIT_BYTES(REL_MAX)]={0};
 if(fstat(fd,&st)||!S_ISCHR(st.st_mode)||major(st.st_rdev)!=13||ioctl(fd,EVIOCGVERSION,&ver)<0||
  ioctl(fd,EVIOCGBIT(0,sizeof ev),ev)<0||!has(ev,EV_KEY)||!has(ev,EV_REL)||
  ioctl(fd,EVIOCGBIT(EV_KEY,sizeof k),k)<0||ioctl(fd,EVIOCGBIT(EV_REL,sizeof rel),rel)<0)return false;
 return has(k,BTN_LEFT)&&has(k,BTN_RIGHT)&&has(rel,REL_X)&&has(rel,REL_Y);
}
static bool state(int fd,uint16_t *held)
{
 uint8_t keys[BIT_BYTES(KEY_MAX)]={0};
 if(ioctl(fd,EVIOCGKEY(sizeof keys),keys)<0)return false;
 *held=(uint16_t)(has(keys,BTN_LEFT)|has(keys,BTN_RIGHT)<<1|has(keys,BTN_MIDDLE)<<2|has(keys,BTN_SIDE)<<3);
 return true;
}
static bool drain(int fd)
{
 struct input_event b[LIMIT];
 for(unsigned i=0;i<16;i++){
  ssize_t n=read(fd,b,sizeof b);
  if(n<0&&(errno==EAGAIN||errno==EWOULDBLOCK))return true;
  if(n<0&&errno==EINTR)continue;
  if(n<=0||n%(ssize_t)sizeof(b[0]))return false;
 }
 return false;
}
int atlas_linux_protected_mouse_open(atlas_linux_protected_mouse *m,const char *path,atlas_protected_mouse_emit emit,void *ctx)
{
 if(!m||m->fd>=0||m->input.faulted||m->input.attached||!emit||!atlas_linux_protected_mouse_path(path))return -1;
 int fd=open(path,O_RDONLY|O_NONBLOCK|O_CLOEXEC|O_NOFOLLOW);uint16_t held;
 if(fd<0)return -1;
 if(!is_mouse(fd)||!drain(fd)||!state(fd,&held)||atlas_protected_mouse_attach(&m->input,emit,ctx,held)){close(fd);return -1;}
 m->fd=fd;return 0;
}
int atlas_linux_protected_mouse_close(atlas_linux_protected_mouse *m)
{
 if(!m)return -1;
 int r=m->input.attached?atlas_protected_mouse_disconnect(&m->input):-1;
 if(m->fd>=0){close(m->fd);m->fd=-1;}return r;
}
static int lose(atlas_linux_protected_mouse *m){(void)atlas_linux_protected_mouse_close(m);return -1;}
int atlas_linux_protected_mouse_poll(atlas_linux_protected_mouse *m)
{
 if(!m||m->fd<0||!m->input.attached||m->input.faulted)return -1;
 struct input_event b[LIMIT];ssize_t n=read(m->fd,b,sizeof b);
 if(n<0&&(errno==EAGAIN||errno==EWOULDBLOCK||errno==EINTR))return 0;
 if(n<=0||n%(ssize_t)sizeof(b[0]))return lose(m);
 for(size_t i=0;i<(size_t)n/sizeof(b[0]);i++){
  int r=atlas_protected_mouse_event(&m->input,b[i].type,b[i].code,b[i].value);
  if(r<0)return lose(m);
  if(r==2){
   uint16_t held;
   if(!drain(m->fd)||!state(m->fd,&held)||atlas_protected_mouse_resync(&m->input,held))return lose(m);
   break;
  }
 }
 return 0;
}
