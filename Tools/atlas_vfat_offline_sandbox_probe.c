/* Approved test-only synthetic guest probe. Never select as a checker on
 * a physical device. It attempts prohibited syscalls against the guest
 * synthetic block FD and exits nonzero if any succeeds. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/fs.h>
#include <stdio.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <sys/syscall.h>
#include <unistd.h>
#define DENIED(x) do{errno=0;if((x)!=-1||errno!=EPERM)return 7;}while(0)
int main(void){
#ifdef ATLAS_PROBE_TIMEOUT
    for(;;){}
#elif defined(ATLAS_PROBE_OVERFLOW)
    for(unsigned i=0;i<10000;++i)if(putchar('X')==EOF)return 7;
    return 0;
#else
    unsigned char b[512],v=0;int one=1;
    int fd=open("/proc/self/fd/3",O_RDONLY);if(fd<0||pread(fd,b,sizeof b,0)!=sizeof b)return 6;close(fd);
    DENIED(open("/proc/self/fd/3",O_RDWR));
    DENIED(open("/probe-unwanted-file",O_WRONLY|O_CREAT,0600));
    DENIED(pwrite(3,&v,1,0));
    DENIED(write(3,&v,1));
    DENIED(socket(AF_INET,SOCK_STREAM,0));
    DENIED(ioctl(3,BLKROSET,&one));
    /* Do not fork in test even if policy is absent: invalid clone flags
       are passed so an accidentally permitted syscall is still harmless. */
#ifdef SYS_clone
    DENIED(syscall(SYS_clone,(unsigned long)(-1),0,0,0,0));
#endif
    puts("fsck.fat 4.2 (2021-01-31)\n/proc/self/fd/3: 1 files, 2/129022 clusters");
    return 0;
#endif
}
