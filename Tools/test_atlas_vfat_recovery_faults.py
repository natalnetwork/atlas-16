"""Actual guarded recovery read syscalls; enforce no mutation or atime writes."""
import argparse,ctypes as C,errno,os,subprocess,tempfile
from pathlib import Path
from test_atlas_vfat_exchange import ROOT,P,GUARD,Result,OK,LOST,IO,TEMP
from test_atlas_vfat_recovery_inspect import Report,BACKUP,NEW_BACKUP
WRAP=r'''
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdarg.h>
#include <unistd.h>
#include <stddef.h>
static int nth,err,left,short_mode,seen,banned;
void setup(int n,int e,int l,int s){nth=n;err=e;left=l;short_mode=s;seen=banned=0;}
int forbidden(void){return banned;}
int reads(void){return seen;}
int __real_open(const char*,int,...);
int __real_openat(int,const char*,int,...);
int __wrap_open(const char *p,int flags,...){
    if((flags&O_ACCMODE)!=O_RDONLY||!(flags&O_NOATIME)||flags&O_CREAT){banned++;errno=EPERM;return -1;}
    return __real_open(p,flags);
}
int __wrap_openat(int fd,const char *p,int flags,...){
    if(flags&O_CREAT||((flags&O_ACCMODE)!=O_RDONLY)||
       (!(flags&O_PATH)&&(!(flags&O_DIRECTORY)||!(flags&O_NOATIME)))){banned++;errno=EPERM;return -1;}
    return __real_openat(fd,p,flags);
}
ssize_t __real_pread(int,void*,size_t,off_t);
ssize_t __wrap_pread(int fd,void*p,size_t n,off_t at){
    seen++;
    if(seen>=nth&&left>0){left--;if(short_mode&&n>1)return __real_pread(fd,p,n/2,at);errno=err;return -1;}
    return __real_pread(fd,p,n,at);
}
ssize_t __wrap_write(int fd,const void*p,size_t n){(void)fd;(void)p;(void)n;banned++;errno=EPERM;return -1;}
int __wrap_fsync(int fd){(void)fd;banned++;errno=EPERM;return -1;}
int __wrap_syncfs(int fd){(void)fd;banned++;errno=EPERM;return -1;}
int __wrap_unlinkat(int fd,const char*n,int fl){(void)fd;(void)n;(void)fl;banned++;errno=EPERM;return -1;}
long __wrap_syscall(long nr,...){(void)nr;banned++;errno=EPERM;return -1;}
'''
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'Software/tools/atlas_vfat_exchange.c');a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);w=d/'fault.c';w.write_text(WRAP);so=d/'fault.so'
  subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC','-I'+str(ROOT/'Software/tools'),str(a.source),str(ROOT/'Software/tools/atlas_vfat_mount.c'),str(w),*['-Wl,--wrap='+n for n in ('open','openat','pread','write','fsync','syncfs','unlinkat','syscall')],'-o',str(so)],check=True)
  l=C.CDLL(str(so));f=l.atlas_vfat_recovery_inspect_guarded
  f.argtypes=[C.c_int,GUARD,P,C.c_char_p,P,C.c_size_t,P,C.c_size_t,C.POINTER(Report)];f.restype=Result
  l.setup.argtypes=[C.c_int]*4;l.forbidden.restype=C.c_int;l.reads.restype=C.c_int
  root=d/'root';root.mkdir();old=b'original bytes';new=b'new file bytes';(root/'OLD.TXT').write_bytes(new);(root/BACKUP).write_bytes(old)
  fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY)
  @GUARD
  def guard(_,dirfd):return 0 if os.fstat(dirfd).st_ino==os.fstat(fd).st_ino else errno.ESTALE
  for name,n,e,count,short,expected in [('normal',0,0,0,0,OK),('target-eio',1,errno.EIO,1,0,IO),
     ('backup-eio',2,errno.EIO,1,0,IO),('short',1,0,1,1,OK),('bounded-eintr',1,errno.EINTR,100,0,IO),('short-eintr',1,errno.EINTR,7,0,OK)]:
   l.setup(n,e,count,short);r=Report();C.memset(C.byref(r),0xa5,C.sizeof(r))
   got=f(fd,guard,None,b'OLD.TXT',old,len(old),new,len(new),C.byref(r))
   assert got.code==expected,(name,got.code,got.error,got.phase)
   assert l.forbidden()==0,(name,l.forbidden())
   if expected==OK:assert r.state==NEW_BACKUP
   else:assert bytes(r)==bytes(C.sizeof(r))
   assert (root/'OLD.TXT').read_bytes()==new and (root/BACKUP).read_bytes()==old and not (root/TEMP).exists()
   if name=='bounded-eintr':assert l.reads()==8
  # The production mount wrapper cannot accept an unattached/null mount.
  prod=l.atlas_vfat_recovery_inspect;prod.argtypes=[P,C.c_char_p,P,C.c_size_t,P,C.c_size_t,C.POINTER(Report)];prod.restype=Result
  r=Report();C.memset(C.byref(r),0xa5,C.sizeof(r));assert prod(None,b'OLD.TXT',old,len(old),new,len(new),C.byref(r)).code==LOST and bytes(r)==bytes(C.sizeof(r))
  os.close(fd)
 print('PASS 6 actual recovery read/fault groups, no prohibited syscall, null mount refused')
if __name__=='__main__':main()
