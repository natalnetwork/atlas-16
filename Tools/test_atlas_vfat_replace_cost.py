"""Count actual C host-side logical I/O; no board cycles or timing claims."""
import ctypes as C,os,subprocess,tempfile
from pathlib import Path
from test_atlas_vfat_exchange import ROOT,P,GUARD,Result,MAX,OK
from test_atlas_vfat_recovery_inspect import Report
WRAP=r'''
#define _GNU_SOURCE
#include <unistd.h>
#include <stdint.h>
#include <stdarg.h>
#include <sys/syscall.h>
#include <errno.h>
static uint64_t counts[8];
void reset(void){for(int i=0;i<8;i++)counts[i]=0;}
uint64_t get(int i){return counts[i];}
ssize_t __real_pread(int,void*,size_t,off_t);
ssize_t __wrap_pread(int fd,void*p,size_t n,off_t off){ssize_t v=__real_pread(fd,p,n,off);counts[0]++;if(v>0)counts[1]+=v;return v;}
ssize_t __real_write(int,const void*,size_t);
ssize_t __wrap_write(int fd,const void*p,size_t n){ssize_t v=__real_write(fd,p,n);counts[2]++;if(v>0)counts[3]+=v;return v;}
int __real_fsync(int);
int __wrap_fsync(int fd){counts[4]++;return __real_fsync(fd);}
int __real_syncfs(int);
int __wrap_syncfs(int fd){counts[5]++;return __real_syncfs(fd);}
long __real_syscall(long,...);
long __wrap_syscall(long nr,...){
    if(nr!=SYS_renameat2){errno=ENOSYS;return -1;}
    va_list ap;va_start(ap,nr);int a=va_arg(ap,int);const char*b=va_arg(ap,const char*);
    int c=va_arg(ap,int);const char*d=va_arg(ap,const char*);unsigned fl=va_arg(ap,unsigned);va_end(ap);
    counts[6]++;return __real_syscall(nr,a,b,c,d,fl);
}
int __real_unlinkat(int,const char*,int);
int __wrap_unlinkat(int fd,const char*n,int fl){counts[7]++;return __real_unlinkat(fd,n,fl);}
'''
def main():
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);w=d/'count.c';w.write_text(WRAP);so=d/'count.so';p=ROOT/'Software/tools'
  subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC','-I'+str(p),str(p/'atlas_vfat_exchange.c'),str(p/'atlas_vfat_mount.c'),str(w),*['-Wl,--wrap='+n for n in ('pread','write','fsync','syncfs','syscall','unlinkat')],'-o',str(so)],check=True)
  l=C.CDLL(str(so));op=l.atlas_vfat_exchange_open_guarded;op.argtypes=[C.c_int,GUARD,P,C.POINTER(P)];op.restype=Result
  close=l.atlas_vfat_exchange_close;close.argtypes=[P];close.restype=None
  create=l.atlas_vfat_exchange_create;create.argtypes=[P,C.c_char_p,P,C.c_size_t];create.restype=Result
  replace=l.atlas_vfat_exchange_replace;replace.argtypes=[P,C.c_char_p,P,C.c_size_t,P,C.c_size_t];replace.restype=Result
  inspect=l.atlas_vfat_recovery_inspect_guarded;inspect.argtypes=[C.c_int,GUARD,P,C.c_char_p,P,C.c_size_t,P,C.c_size_t,C.POINTER(Report)];inspect.restype=Result
  l.get.argtypes=[C.c_int];l.get.restype=C.c_uint64
  root=d/'root';root.mkdir();fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY);v=P();calls=[0]
  @GUARD
  def guard(_,dirfd):calls[0]+=1;return 0
  old=bytes(range(256))*(MAX//256);new=old[::-1]
  assert op(fd,guard,None,C.byref(v)).code==OK
  def run(name,fn,expected):
   calls[0]=0;l.reset();assert fn().code==OK
   got=tuple(l.get(i) for i in range(8));assert got==expected,(name,got,expected)
   print(name,'pread calls/bytes, write calls/bytes, fsync, syncfs, rename, unlink =',got,'guard samples',calls[0])
  run('create-4MiB',lambda:create(v,b'DOC.BIN',old,MAX),(128,2*MAX,64,MAX,2,1,1,0))
  run('replace-4MiB',lambda:replace(v,b'DOC.BIN',old,MAX,new,MAX),(448,7*MAX,64,MAX,4,3,2,1))
  assert (root/'DOC.BIN').read_bytes()==new
  close(v);(root/'ATLASOLD.BAK').write_bytes(old);report=Report()
  run('inspect-new-plus-backup-4MiB',lambda:inspect(fd,guard,None,b'DOC.BIN',old,MAX,new,MAX,C.byref(report)),(128,2*MAX,0,0,0,0,0,0))
  os.close(fd)
 print('PASS exact host-side logical I/O counts; no physical throughput or guest cycles')
if __name__=='__main__':main()
