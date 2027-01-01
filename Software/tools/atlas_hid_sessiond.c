/* MIT — source-only native AFSM5 service front end. No transport discovery.
 * The default build refuses --run. Qualified target builds must opt in
 * separately and receive an already-authorized exclusive KIO descriptor.
 */
#define _POSIX_C_SOURCE 200809L
#include "atlas_protected_hid_linux.h"
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <openssl/evp.h>
#include <signal.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#ifndef ATLAS_HID_TARGET_ENABLE
#define ATLAS_HID_TARGET_ENABLE 0
#endif
#if ATLAS_HID_TARGET_ENABLE != 0 && ATLAS_HID_TARGET_ENABLE != 1
#error Unsupported target release mode
#endif
static const uint8_t exact_rom[32]={
 0x7a,0x2e,0xe9,0x0a,0x24,0x62,0x48,0x2e,0xcc,0x29,0xdd,0x41,0x9a,0x48,0xa5,0x03,
 0xe6,0xc6,0x3f,0x56,0x9d,0x26,0xb4,0xd0,0x99,0x00,0x19,0xad,0xe4,0x86,0x4b,0x43
};
static void usage(void)
{
 fputs("usage: atlas_hid_sessiond --check ROM BOOT_ID BITSTREAM_SHA QMR3_SHA KEYBOARD [MOUSE]\n"
       "       atlas_hid_sessiond --run INHERITED_FD ROM BOOT_ID BITSTREAM_SHA QMR3_SHA KEYBOARD [MOUSE]\n",stderr);
}
static int hex(unsigned char c)
{
 if(c>='0'&&c<='9')return c-'0';
 if(c>='a'&&c<='f')return c-'a'+10;
 if(c>='A'&&c<='F')return c-'A'+10;
 return -1;
}
static bool pin(const char *s,uint8_t *out,size_t bytes)
{
 if(!s||strlen(s)!=2u*bytes)return false;
 unsigned nonzero=0;
 for(size_t n=0;n<bytes;n++){
  int a=hex((unsigned char)s[n*2]),b=hex((unsigned char)s[n*2+1]);
  if(a<0||b<0)return false;
  out[n]=(uint8_t)(a*16+b);nonzero|=out[n];
 }
 return nonzero!=0;
}
static int descriptor(const char *s)
{
 if(!s||!*s||(*s=='0'&&s[1]))return -1;
 unsigned n=0;
 for(;*s;s++){
  if(*s<'0'||*s>'9'||n>((unsigned)INT_MAX-(unsigned)(*s-'0'))/10u)return -1;
  n=10u*n+(unsigned)(*s-'0');
 }
 return n>=3?(int)n:-1;
}
static uint8_t *verified_rom(const char *path)
{
 const size_t size=2u*ATLAS_ATB2_WORDS;
 int fd=open(path,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
 if(fd<0)return NULL;
 struct stat st;uint8_t *raw=NULL;
 if(fstat(fd,&st)||!S_ISREG(st.st_mode)||st.st_size!=(off_t)size)goto out;
 raw=malloc(size);if(!raw)goto out;
 size_t count=0;
 while(count<size){
  ssize_t n=read(fd,raw+count,size-count);
  if(n<0&&errno==EINTR)continue; // Ordinary immutable file input only, never KIO.
  if(n<=0)goto bad;
  count+=(size_t)n;
 }
 uint8_t extra,digest[32];unsigned len=0;ssize_t n;
 do{n=read(fd,&extra,1);}while(n<0&&errno==EINTR);
 if(n!=0||EVP_Digest(raw,size,digest,&len,EVP_sha256(),NULL)!=1||len!=32||memcmp(digest,exact_rom,32))goto bad;
 goto out;
bad:
 free(raw);raw=NULL;
out:
 close(fd);return raw;
}
#if ATLAS_HID_TARGET_ENABLE == 1
static volatile sig_atomic_t stop_flag;
struct target {int fd;bool startup;};
static void signal_stop(int signum){(void)signum;stop_flag=1;}
static int target_ioctl(void *context,unsigned long cmd,void *buf,size_t size)
{
 struct target*t=context;
 // During loading/admission a cancellation prevents the next operation.
 // Independent terminal revoke is always allowed, no retry of ioctl.
 if(t->startup&&stop_flag&&cmd!=ATLAS_KIO_REVOKE)return -1;
 return atlas_kio_fd_invoke(&t->fd,cmd,buf,size);
}
static int stopped(void *context)
{
 struct target*t=context;t->startup=false;return stop_flag?1:0;
}
static int run_target(int fd,const uint8_t*raw,const struct atlas_kio_expected *expected,const char*keyboard,const char*mouse)
{
 struct stat st;
 int flags=fcntl(fd,F_GETFL);
 if(flags<0||fstat(fd,&st)||!S_ISCHR(st.st_mode)||(flags&O_ACCMODE)!=O_RDWR){fputs("fd rejected: expected inherited exclusive character descriptor\n",stderr);return 3;}
 struct sigaction sa={0};sa.sa_handler=signal_stop;sigemptyset(&sa.sa_mask);
 if(sigaction(SIGINT,&sa,NULL)||sigaction(SIGTERM,&sa,NULL)){fputs("signal setup rejected\n",stderr);return 3;}
 struct target t={fd,true};atlas_kio_client*kio=NULL;
 if(atlas_kio_client_create(target_ioctl,&t,expected,&kio)){fputs("qualified KIO receipt rejected; close transport\n",stderr);close(fd);return 3;}
 enum atlas_hid_session_result r=atlas_protected_hid_linux_run(kio,raw,2u*ATLAS_ATB2_WORDS,exact_rom,keyboard,mouse,stopped,&t);
 atlas_kio_client_destroy(kio);close(fd);
 if(r!=ATLAS_HID_SESSION_SHUTDOWN_REQUESTED){fputs("session failed; terminal revoke requested (not physical drain proof)\n",stderr);return 3;}
 puts("shutdown requested (not physical drain proof)");return 0;
}
#endif
int main(int argc,char **argv)
{
 if(argc<2){usage();return 2;}
 bool run=!strcmp(argv[1],"--run");
 if(!run&&strcmp(argv[1],"--check")){usage();return 2;}
 int start=run?3:2,fd=-1;
 if(argc!=start+5&&argc!=start+6){usage();return 2;}
 if(run&&(fd=descriptor(argv[2]))<0){fputs("fd rejected\n",stderr);return 2;}
 struct atlas_kio_expected expected;
 if(!pin(argv[start+1],expected.kernel_boot,sizeof expected.kernel_boot)||
    !pin(argv[start+2],expected.bitstream,sizeof expected.bitstream)||
    !pin(argv[start+3],expected.qsys_map,sizeof expected.qsys_map)){
  fputs("pin rejected\n",stderr);return 2;
 }
 const char *keyboard=argv[start+4],*mouse=argc==start+6?argv[start+5]:NULL;
 if(!atlas_protected_hid_linux_paths(keyboard,mouse)){fputs("selection rejected\n",stderr);return 2;}
 uint8_t *raw=verified_rom(argv[start]);
 if(!raw){fputs("ROM rejected: expected exact physical AFSM5 45 MHz image\n",stderr);return 2;}
 if(!run){free(raw);puts("CHECK PASS: exact ROM and explicit syntax only; no physical access authorized");return 0;}
#if ATLAS_HID_TARGET_ENABLE == 0
 (void)fd;free(raw);fputs("target disabled: source-only build; vendor and physical qualification required\n",stderr);return 3;
#else
 int r=run_target(fd,raw,&expected,keyboard,mouse);free(raw);return r;
#endif
}
