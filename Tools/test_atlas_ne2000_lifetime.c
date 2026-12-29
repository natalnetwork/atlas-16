#define _GNU_SOURCE
#include "atlas_ne2000_lifetime.h"
#include <assert.h>
#include <stdbool.h>
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>
#define C(x) do{assert(x);checks++;}while(0)
static unsigned checks;
static int fsync_fault,rename_fault,crash_stage;
int __real_fsync(int);
int __real_renameat(int,const char*,int,const char*);
int __wrap_fsync(int fd){
    struct stat s;
    if(crash_stage>=2&&fstat(fd,&s)==0&&S_ISDIR(s.st_mode)){
        if(crash_stage==3&&__real_fsync(fd)!=0)_exit(90);
        _exit(20+crash_stage);
    }
    if(fsync_fault==3&&fstat(fd,&s)==0&&S_ISDIR(s.st_mode)){
        fsync_fault=0;
        int r=__real_fsync(fd),v=openat(fd,"lifetime.state",O_WRONLY|O_NOFOLLOW|O_CLOEXEC);
        if(r||v<0||pwrite(v,"X",1,16)!=1||close(v)!=0)_exit(91);
        return 0;
    }
    if(fsync_fault&&fstat(fd,&s)==0&&((fsync_fault==1&&!S_ISDIR(s.st_mode))||(fsync_fault==2&&S_ISDIR(s.st_mode)))){
        fsync_fault=0;errno=EIO;return -1;
    }
    return __real_fsync(fd);
}
int __wrap_renameat(int oldfd,const char *old,int newfd,const char *new){
    if(crash_stage==1)_exit(21);
    if(rename_fault){rename_fault=0;errno=EIO;return -1;}
    return __real_renameat(oldfd,old,newfd,new);
}
static int fresh(char path[512]){
    const char *root=getenv("ATLAS_LIFE_TEST_ROOT");if(!root)root="/tmp";
    int n=snprintf(path,512,"%s/atlas-lifetime-test-XXXXXX",root);C(n>0&&n<512);C(mkdtemp(path)!=NULL);
    int d=open(path,O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);C(d>=0);return d;
}
static void clean(int d,const char *p){
    unlinkat(d,"lifetime.next",0);unlinkat(d,"lifetime.state",0);unlinkat(d,"lifetime.lock",0);C(close(d)==0);C(rmdir(p)==0);
}
static uint64_t alloc(int d){
    uint64_t l=0;C(atlas_ne_lifetime_allocate(d,&l)==ATLAS_NE_LIFE_OK);C(l>0);return l;
}
static void fail(int d,atlas_ne_lifetime_result expected){
    uint64_t l=UINT64_MAX;C(atlas_ne_lifetime_allocate(d,&l)==expected);C(l==0);
}
int main(int argc,char **argv){
    // Fixture-only command for co-simulation: Python prepares a new
    // private temporary directory and then reopens it on successive boots.
    if(argc==3){
        int d=open(argv[2],O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);C(d>=0);
        if(!strcmp(argv[1],"--fixture-provision")){C(atlas_ne_lifetime_provision(d,UINT64_C(0x100000003))==ATLAS_NE_LIFE_OK);}
        else{C(!strcmp(argv[1],"--fixture-allocate"));printf("%016" PRIx64 "\n",alloc(d));}
        C(close(d)==0);return 0;
    }
    char p[512];int d=fresh(p);fail(d,ATLAS_NE_LIFE_INVALID);
    C(atlas_ne_lifetime_provision(d,UINT64_C(0x100000003))==ATLAS_NE_LIFE_OK);
    C(alloc(d)==UINT64_C(0x100000004));C(alloc(d)==UINT64_C(0x100000005));
    C(atlas_ne_lifetime_provision(d,0)==ATLAS_NE_LIFE_INVALID);
    int lock=openat(d,"lifetime.lock",O_RDWR|O_CLOEXEC);C(lock>=0);C(flock(lock,LOCK_EX|LOCK_NB)==0);
    fail(d,ATLAS_NE_LIFE_BUSY);C(close(lock)==0);
    // Stale partial scratch from process crash cannot become a lifetime.
    int temp=openat(d,"lifetime.next",O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);C(temp>=0);C(write(temp,"x",1)==1);C(close(temp)==0);
    C(alloc(d)==UINT64_C(0x100000006));
    // Known failure before rename: no lifetime returned and old state remains.
    fsync_fault=1;fail(d,ATLAS_NE_LIFE_IO);C(alloc(d)==UINT64_C(0x100000007));
    // Ambiguous rename or directory-sync failure returns no candidate.
    rename_fault=1;fail(d,ATLAS_NE_LIFE_UNCERTAIN);C(alloc(d)==UINT64_C(0x100000008));
    fsync_fault=2;fail(d,ATLAS_NE_LIFE_UNCERTAIN);C(alloc(d)==UINT64_C(0x10000000a));
    // No unsafe symlink or hard link replacement, no data disclosure.
    C(symlinkat("lifetime.state",d,"lifetime.next")==0);fail(d,ATLAS_NE_LIFE_INVALID);C(unlinkat(d,"lifetime.next",0)==0);
    C(linkat(d,"lifetime.state",d,"lifetime.next",0)==0);fail(d,ATLAS_NE_LIFE_INVALID);C(unlinkat(d,"lifetime.next",0)==0);
    C(alloc(d)==UINT64_C(0x10000000b));
    C(fchmod(d,0755)==0);fail(d,ATLAS_NE_LIFE_INVALID);C(fchmod(d,0700)==0);
    C(fchmodat(d,"lifetime.state",0644,0)==0);fail(d,ATLAS_NE_LIFE_INVALID);C(fchmodat(d,"lifetime.state",0600,0)==0);
    C(alloc(d)==UINT64_C(0x10000000c));
    int pipefd[2];C(pipe(pipefd)==0);
    for(unsigned child=0;child<3;child++){
        pid_t pid=fork();C(pid>=0);
        if(!pid){
            close(pipefd[0]);
            for(unsigned k=0;k<8;k++){
                uint64_t v=0;atlas_ne_lifetime_result r;
                unsigned n=0;do{r=atlas_ne_lifetime_allocate(d,&v);if(r==ATLAS_NE_LIFE_BUSY)usleep(1000);}while(r==ATLAS_NE_LIFE_BUSY&&++n<1000);
                if(r!=ATLAS_NE_LIFE_OK||write(pipefd[1],&v,sizeof v)!=(ssize_t)sizeof v)_exit(1);
            }
            _exit(0);
        }
    }
    C(close(pipefd[1])==0);bool seen[24]={0};
    for(unsigned i=0;i<24;i++){uint64_t v;C(read(pipefd[0],&v,sizeof v)==(ssize_t)sizeof v);C(v>UINT64_C(0x10000000c)&&v<=UINT64_C(0x100000024));unsigned n=(unsigned)(v-UINT64_C(0x10000000d));C(!seen[n]);seen[n]=true;}
    C(close(pipefd[0])==0);for(unsigned i=0;i<3;i++){int status;C(wait(&status)>0&&WIFEXITED(status)&&WEXITSTATUS(status)==0);}
    // Mutation of state bytes is not silently repaired or reprovisioned.
    int state=openat(d,"lifetime.state",O_WRONLY|O_CLOEXEC);C(state>=0);C(pwrite(state,"X",1,0)==1);C(close(state)==0);fail(d,ATLAS_NE_LIFE_INVALID);
    C(atlas_ne_lifetime_provision(d,0)==ATLAS_NE_LIFE_INVALID);clean(d,p);
    d=fresh(p);C(atlas_ne_lifetime_provision(d,UINT64_MAX-1)==ATLAS_NE_LIFE_OK);C(alloc(d)==UINT64_MAX);fail(d,ATLAS_NE_LIFE_EXHAUSTED);clean(d,p);
    d=fresh(p);C(symlinkat("anything",d,"lifetime.lock")==0);C(atlas_ne_lifetime_provision(d,0)==ATLAS_NE_LIFE_INVALID);fail(d,ATLAS_NE_LIFE_INVALID);clean(d,p);
    // Real process death at each commit stage. Not a physical power-cut
    // test; no ID is exposed in any crashed process.
    d=fresh(p);C(atlas_ne_lifetime_provision(d,0)==ATLAS_NE_LIFE_OK);
    for(int stage=1;stage<=3;stage++){
        pid_t pid=fork();C(pid>=0);
        if(!pid){crash_stage=stage;uint64_t v=0;atlas_ne_lifetime_allocate(d,&v);_exit(100);}
        int status;C(waitpid(pid,&status,0)==pid&&WIFEXITED(status)&&WEXITSTATUS(status)==20+stage);
        C(alloc(d)==(uint64_t)(stage==1?1:stage==2?3:5));
    }
    // Existing FIFO or symlink state is rejected without opening as IO.
    C(renameat(d,"lifetime.state",d,"saved.state")==0);C(mkfifoat(d,"lifetime.state",0600)==0);
    fail(d,ATLAS_NE_LIFE_INVALID);C(unlinkat(d,"lifetime.state",0)==0);
    C(symlinkat("saved.state",d,"lifetime.state")==0);fail(d,ATLAS_NE_LIFE_INVALID);C(unlinkat(d,"lifetime.state",0)==0);
    C(renameat(d,"saved.state",d,"lifetime.state")==0);C(alloc(d)==6);clean(d,p);
    d=fresh(p);C(atlas_ne_lifetime_provision(d,0)==ATLAS_NE_LIFE_OK);
    state=openat(d,"lifetime.state",O_WRONLY|O_CLOEXEC);C(state>=0);C(pwrite(state,"X",1,16)==1);C(close(state)==0);fail(d,ATLAS_NE_LIFE_INVALID);clean(d,p);
    // A changed/malformed final record after directory sync is still
    // uncertainty: no ID returned, no automatic reinitialization.
    d=fresh(p);C(atlas_ne_lifetime_provision(d,0)==ATLAS_NE_LIFE_OK);
    fsync_fault=3;fail(d,ATLAS_NE_LIFE_UNCERTAIN);fail(d,ATLAS_NE_LIFE_INVALID);clean(d,p);
    printf("PASS Linux lifetime ledger %u checks, concurrent unique allocation, crash scratch, known/unknown durability failures, no unsafe follow or wrap\n",checks);
}
