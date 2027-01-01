#define _GNU_SOURCE
#define _FILE_OFFSET_BITS 64
#include "atlas_vfat_offline_runner.h"
#include "atlas_vfat_offline_result.h"
#include <errno.h>
#include <dirent.h>
#include <linux/magic.h>
#include <sys/statfs.h>
#include <fcntl.h>
#include <limits.h>
#include <linux/audit.h>
#include <linux/filter.h>
#include <linux/fs.h>
#include <linux/hdreg.h>
#include <linux/seccomp.h>
#include <openssl/evp.h>
#include <poll.h>
#include <signal.h>
#include <stddef.h>
#include <string.h>
#include <sys/prctl.h>
#include <sys/ioctl.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <termios.h>
#include <time.h>
#include <unistd.h>

#define CHECKER_MAX (4u*1024u*1024u)
#define OUTPUT_MAX 4096u
#define BLOCKED (SECCOMP_RET_ERRNO|(EPERM&SECCOMP_RET_DATA))
#if defined(__x86_64__)
#define EXPECTED_ARCH AUDIT_ARCH_X86_64
#elif defined(__arm__) && __BYTE_ORDER__==__ORDER_LITTLE_ENDIAN__
#define EXPECTED_ARCH AUDIT_ARCH_ARM
#endif
static int dedicated_process(void){
    if(getuid()||geteuid())return 0;
    struct sigaction action;
    if(sigaction(SIGCHLD,NULL,&action)||action.sa_handler!=SIG_DFL||
       (action.sa_flags&SA_NOCLDWAIT))return 0;
    int fd=open("/proc/self/task",O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);
    struct statfs fs;
    if(fd<0)return 0;
    if(fstatfs(fd,&fs)||(unsigned long)fs.f_type!=PROC_SUPER_MAGIC){close(fd);return 0;}
    DIR *dir=fdopendir(fd);if(!dir){close(fd);return 0;}
    char expected[32];int n=snprintf(expected,sizeof expected,"%ld",(long)getpid());
    unsigned tasks=0;int ok=n>0&&(size_t)n<sizeof expected;
    for(;;){
        errno=0;struct dirent *e=readdir(dir);
        if(!e){if(errno)ok=0;break;}
        if(!strcmp(e->d_name,".")||!strcmp(e->d_name,".."))continue;
        if(strcmp(e->d_name,expected)||++tasks!=1){ok=0;break;}
    }
    closedir(dir);return ok&&tasks==1;
}
static int same_exe(const struct stat *a,const struct stat *b){
    return a->st_dev==b->st_dev&&a->st_ino==b->st_ino&&a->st_size==b->st_size&&
           a->st_mode==b->st_mode&&a->st_uid==b->st_uid&&
           a->st_mtim.tv_sec==b->st_mtim.tv_sec&&a->st_mtim.tv_nsec==b->st_mtim.tv_nsec&&
           a->st_ctim.tv_sec==b->st_ctim.tv_sec&&a->st_ctim.tv_nsec==b->st_ctim.tv_nsec;
}
static int checker_exact(int fd,const uint8_t expected[32],struct stat *observed){
    struct stat s,after;int flags=fcntl(fd,F_GETFL);
    if(flags<0||(flags&O_ACCMODE)!=O_RDONLY||fstat(fd,&s)||!S_ISREG(s.st_mode)||s.st_uid||
       (s.st_mode&(S_ISUID|S_ISGID|0022))||s.st_size<64||s.st_size>CHECKER_MAX)return 0;
    EVP_MD_CTX *ctx=EVP_MD_CTX_new();if(!ctx)return 0;
    uint8_t digest[32],buf[4096];unsigned length=0;int ok=EVP_DigestInit_ex(ctx,EVP_sha256(),NULL)==1;
    for(off_t off=0;ok&&off<s.st_size;){
        size_t n=(size_t)(s.st_size-off);if(n>sizeof buf)n=sizeof buf;
        ssize_t got=pread(fd,buf,n,off);
        if(got!=(ssize_t)n||(off==0&&(memcmp(buf,"\177ELF",4)||buf[5]!=1))){ok=0;break;}
        ok=EVP_DigestUpdate(ctx,buf,n)==1;off+=(off_t)n;
    }
    if(ok)ok=EVP_DigestFinal_ex(ctx,digest,&length)==1&&length==32&&
        !memcmp(digest,expected,32)&&!fstat(fd,&after)&&same_exe(&s,&after);
    EVP_MD_CTX_free(ctx);if(ok)*observed=s;return ok;
}
#ifdef EXPECTED_ARCH
/* Small fail-closed read-only syscall profile, not a general OS sandbox.
 * Exact approved fsck binary only; fixed executable/args and file FDs.
 * No writable opens, network, fork/clone, mount, pwrite, truncation,
 * io_uring, raw writes, mutable block ioctls, or arbitrary write FD.
 * Only stdout/stderr bounded by parent. Untrusted checker output never
 * sent to users or interpreted as instructions. */
#define STMT(c,k) ((struct sock_filter)BPF_STMT(c,k))
#define JUMP(c,k,jt,jf) ((struct sock_filter)BPF_JUMP(c,k,jt,jf))
#define LOAD_ARG(i) STMT(BPF_LD|BPF_W|BPF_ABS,(unsigned)offsetof(struct seccomp_data,args[i]))
#define ALLOW_NUM(n) do{f[count++]=JUMP(BPF_JMP|BPF_JEQ|BPF_K,(n),0,1);f[count++]=STMT(BPF_RET|BPF_K,SECCOMP_RET_ALLOW);}while(0)
#define OPEN_NUM(n,arg) do{f[count++]=JUMP(BPF_JMP|BPF_JEQ|BPF_K,(n),0,4);f[count++]=LOAD_ARG(arg);f[count++]=JUMP(BPF_JMP|BPF_JSET|BPF_K,(O_ACCMODE|O_CREAT|O_TRUNC|O_APPEND|(O_TMPFILE&~O_DIRECTORY)),0,1);f[count++]=STMT(BPF_RET|BPF_K,BLOCKED);f[count++]=STMT(BPF_RET|BPF_K,SECCOMP_RET_ALLOW);}while(0)
#define WRITE_NUM(n) do{f[count++]=JUMP(BPF_JMP|BPF_JEQ|BPF_K,(n),0,5);f[count++]=LOAD_ARG(0);f[count++]=JUMP(BPF_JMP|BPF_JEQ|BPF_K,1,1,0);f[count++]=JUMP(BPF_JMP|BPF_JEQ|BPF_K,2,0,1);f[count++]=STMT(BPF_RET|BPF_K,SECCOMP_RET_ALLOW);f[count++]=STMT(BPF_RET|BPF_K,BLOCKED);}while(0)
static int sandbox(void){
    struct sock_filter f[256];unsigned count=0;
    f[count++]=STMT(BPF_LD|BPF_W|BPF_ABS,(unsigned)offsetof(struct seccomp_data,arch));
    f[count++]=JUMP(BPF_JMP|BPF_JEQ|BPF_K,EXPECTED_ARCH,1,0);
    f[count++]=STMT(BPF_RET|BPF_K,SECCOMP_RET_KILL_PROCESS);
    f[count++]=STMT(BPF_LD|BPF_W|BPF_ABS,(unsigned)offsetof(struct seccomp_data,nr));
#ifdef __NR_open
    OPEN_NUM(__NR_open,1);
#endif
    OPEN_NUM(__NR_openat,2);
    WRITE_NUM(__NR_write);
#ifdef __NR_writev
    WRITE_NUM(__NR_writev);
#endif
    unsigned ioctl_values[]={BLKGETSIZE,BLKGETSIZE64,BLKSSZGET,BLKROGET,BLKGETDISKSEQ,HDIO_GETGEO,TCGETS};
    unsigned n=(unsigned)(sizeof ioctl_values/sizeof ioctl_values[0]);
    f[count++]=JUMP(BPF_JMP|BPF_JEQ|BPF_K,__NR_ioctl,0,2*n+2);
    f[count++]=LOAD_ARG(1);
    for(unsigned i=0;i<n;++i){f[count++]=JUMP(BPF_JMP|BPF_JEQ|BPF_K,ioctl_values[i],0,1);f[count++]=STMT(BPF_RET|BPF_K,SECCOMP_RET_ALLOW);}
    f[count++]=STMT(BPF_RET|BPF_K,BLOCKED);
    ALLOW_NUM(__NR_read);ALLOW_NUM(__NR_pread64);ALLOW_NUM(__NR_close);
    ALLOW_NUM(__NR_lseek);ALLOW_NUM(__NR_brk);ALLOW_NUM(__NR_munmap);
    ALLOW_NUM(__NR_mprotect);ALLOW_NUM(__NR_exit);ALLOW_NUM(__NR_exit_group);
    ALLOW_NUM(__NR_rt_sigaction);ALLOW_NUM(__NR_rt_sigprocmask);ALLOW_NUM(__NR_futex);
    ALLOW_NUM(__NR_getuid);ALLOW_NUM(__NR_geteuid);ALLOW_NUM(__NR_getgid);ALLOW_NUM(__NR_getegid);
    ALLOW_NUM(__NR_getpid);ALLOW_NUM(__NR_gettid);ALLOW_NUM(__NR_set_tid_address);
    ALLOW_NUM(__NR_set_robust_list);ALLOW_NUM(__NR_getrandom);ALLOW_NUM(__NR_clock_gettime);
    ALLOW_NUM(__NR_prlimit64);ALLOW_NUM(__NR_fcntl);ALLOW_NUM(__NR_madvise);
    ALLOW_NUM(__NR_uname);ALLOW_NUM(__NR_getcwd);ALLOW_NUM(__NR_readlinkat);
    ALLOW_NUM(__NR_execveat);
#ifdef __ARM_NR_set_tls
    /* ARM EABI dynamic loader sets its own thread-local storage. */
    ALLOW_NUM(__ARM_NR_set_tls);
#endif
#ifdef __NR_access
    ALLOW_NUM(__NR_access);
#endif
#ifdef __NR_faccessat
    ALLOW_NUM(__NR_faccessat);
#endif
#ifdef __NR_faccessat2
    ALLOW_NUM(__NR_faccessat2);
#endif
#ifdef __NR_readlink
    ALLOW_NUM(__NR_readlink);
#endif
#ifdef __NR_fstat
    ALLOW_NUM(__NR_fstat);
#endif
#ifdef __NR_newfstatat
    ALLOW_NUM(__NR_newfstatat);
#endif
#ifdef __NR_stat
    ALLOW_NUM(__NR_stat);ALLOW_NUM(__NR_lstat);
#endif
#ifdef __NR_statx
    ALLOW_NUM(__NR_statx);
#endif
#ifdef __NR_fstat64
    ALLOW_NUM(__NR_fstat64);ALLOW_NUM(__NR_stat64);ALLOW_NUM(__NR_lstat64);
#endif
#ifdef __NR_fstatat64
    ALLOW_NUM(__NR_fstatat64);
#endif
#ifdef __NR_arch_prctl
    ALLOW_NUM(__NR_arch_prctl);
#endif
#ifdef __NR_rseq
    ALLOW_NUM(__NR_rseq);
#endif
#ifdef __NR_mmap
    ALLOW_NUM(__NR_mmap);
#endif
#ifdef __NR_mmap2
    ALLOW_NUM(__NR_mmap2);
#endif
#ifdef __NR__llseek
    ALLOW_NUM(__NR__llseek);
#endif
#ifdef __NR_fcntl64
    ALLOW_NUM(__NR_fcntl64);
#endif
#ifdef __NR_clock_gettime64
    ALLOW_NUM(__NR_clock_gettime64);
#endif
#ifdef __NR_ugetrlimit
    ALLOW_NUM(__NR_ugetrlimit);
#endif
    f[count++]=STMT(BPF_RET|BPF_K,BLOCKED);
    if(count>256)return 0;
    struct sock_fprog prog={(unsigned short)count,f};
    return !prctl(PR_SET_NO_NEW_PRIVS,1,0,0,0)&&
        !prctl(PR_SET_SECCOMP,SECCOMP_MODE_FILTER,&prog);
}
#else
static int sandbox(void){return 0;}
#endif
static int64_t monotonic_ms(void){
    struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))return -1;
    return (int64_t)t.tv_sec*1000+t.tv_nsec/1000000;
}
static void child(int target,int binary,int pipeout,int nullfd){
    if(dup2(nullfd,0)<0||dup2(pipeout,1)<0||dup2(pipeout,2)<0||
       dup2(target,3)<0||dup2(binary,4)<0||fcntl(4,F_SETFD,FD_CLOEXEC)<0)_exit(125);
#ifdef SYS_close_range
    if(syscall(SYS_close_range,5,UINT_MAX,0))_exit(125);
#else
    _exit(125);
#endif
    struct rlimit zero={0,0},mem={192u*1024u*1024u,192u*1024u*1024u};
    if(setrlimit(RLIMIT_CORE,&zero)||setrlimit(RLIMIT_FSIZE,&zero)||setrlimit(RLIMIT_AS,&mem)||
       !sandbox())_exit(125);
    char *argv[]={"fsck.fat","-n","/proc/self/fd/3",NULL};
    char *env[]={"LC_ALL=C","PATH=",NULL};
    fexecve(4,argv,env);
    _exit(125);
}
int atlas_vfat_offline_run(int device,int checker,const uint8_t expected[32],
    uint32_t clusters,unsigned ms,struct atlas_vfat_offline_report *out){
    if(!out)return AVO_INVALID;
    memset(out,0,sizeof *out);
    struct stat d,exe,after;
    if(!dedicated_process()||device<0||checker<0||!expected||clusters<65525||ms<100||ms>300000||
       fstat(device,&d)||!S_ISBLK(d.st_mode)||(fcntl(device,F_GETFL)&O_ACCMODE)!=O_RDONLY)
        return AVO_INVALID;
    if(!checker_exact(checker,expected,&exe))return AVO_CHECKER_IDENTITY;
    int target=-1,binary=-1,send=-1,nullfd=-1,nullcopy=-1,pp[2]={-1,-1};
    int result=AVO_SANDBOX;
    if(pipe2(pp,O_CLOEXEC))goto done;
    target=fcntl(device,F_DUPFD_CLOEXEC,10);binary=fcntl(checker,F_DUPFD_CLOEXEC,10);
    send=fcntl(pp[1],F_DUPFD_CLOEXEC,10);nullfd=open("/dev/null",O_RDONLY|O_CLOEXEC|O_NOFOLLOW);
    if(nullfd>=0)nullcopy=fcntl(nullfd,F_DUPFD_CLOEXEC,10);
    if(target<0||binary<0||send<0||nullcopy<0||fcntl(pp[0],F_SETFL,O_NONBLOCK)<0)goto done;
    int64_t start=monotonic_ms();if(start<0)goto done;
    pid_t pid=fork();if(pid<0)goto done;
    if(!pid)child(target,binary,send,nullcopy);
    close(pp[1]);pp[1]=-1;close(send);send=-1;
    char buf[OUTPUT_MAX];size_t used=0;int status=0,exited=0,eof=0;
    while(!exited||!eof){
        int64_t now=monotonic_ms();
        if(now<start||now-start>ms){result=AVO_TIMEOUT;goto stop;}
        for(;;){
            char chunk[1024];ssize_t n=read(pp[0],chunk,sizeof chunk);
            if(n>0){if((size_t)n>sizeof buf-used){result=AVO_OUTPUT_REFUSED;goto stop;}memcpy(buf+used,chunk,(size_t)n);used+=(size_t)n;continue;}
            if(n==0){eof=1;break;}
            if(errno==EAGAIN||errno==EWOULDBLOCK)break;
            if(errno==EINTR)break;
            goto stop;
        }
        if(!exited){
            pid_t w=waitpid(pid,&status,WNOHANG);
            if(w==pid)exited=1;
            else if(w<0&&errno!=EINTR){exited=1;goto stop;}
        }
        if(!exited||!eof){struct pollfd x={pp[0],POLLIN|POLLHUP,0};(void)poll(&x,1,20);}
    }
    if(!WIFEXITED(status)||WEXITSTATUS(status)==125){result=AVO_SANDBOX;goto done;}
    if(!checker_exact(checker,expected,&after)||!same_exe(&exe,&after)){result=AVO_CHECKER_IDENTITY;goto done;}
    if(WEXITSTATUS(status)){result=AVO_CHECK_REFUSED;goto done;}
    if(!atlas_vfat_offline_result(buf,used,0,clusters,&out->files,&out->used_clusters)){
        result=AVO_OUTPUT_REFUSED;goto done;
    }
    result=AVO_CLEAR_SCOPE_ONLY;goto done;
stop:
    if(!exited){(void)kill(pid,SIGKILL);while(waitpid(pid,&status,0)<0&&errno==EINTR){}}
done:
    if(target>=0)close(target);
    if(binary>=0)close(binary);
    if(send>=0)close(send);
    if(nullfd>=0)close(nullfd);
    if(nullcopy>=0)close(nullcopy);
    if(pp[0]>=0)close(pp[0]);
    if(pp[1]>=0)close(pp[1]);
    return result;
}
