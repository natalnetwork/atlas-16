"""Actual syscall failures in immutable internal intent creation."""
import argparse,ctypes as C,errno,os,subprocess,tempfile
from pathlib import Path
from test_atlas_vfat_exchange import ROOT,P,GUARD
from test_atlas_vfat_intent import Intent,record,MARKER,OK,EXISTS,UNCERTAIN,IO
WRAPPER=r'''
#define _GNU_SOURCE
#include <errno.h>
#include <sys/stat.h>
#include <unistd.h>
static int kind,remaining,error,short_io,count;static char events[64];
void select_fault(int k,int n,int e,int short_count){kind=k;remaining=n;error=e;short_io=short_count;count=0;events[0]=0;}
const char *trace_events(void){return events;}
static int event(int k,char c){if(count<63){events[count++]=c;events[count]=0;}if(k==kind&&remaining>0&&!--remaining){errno=error;return 1;}return 0;}
ssize_t __real_write(int,const void *,size_t);ssize_t __real_read(int,void *,size_t);int __real_fsync(int);
ssize_t __wrap_write(int fd,const void *p,size_t n){if(event(1,'w'))return -1;if(short_io&&n>13)n=13;return __real_write(fd,p,n);}
ssize_t __wrap_read(int fd,void *p,size_t n){if(event(2,'r'))return -1;if(short_io&&n>13)n=13;return __real_read(fd,p,n);}
int __wrap_fsync(int fd){struct stat s;if(fstat(fd,&s))return -1;int d=S_ISDIR(s.st_mode);if(event(d?4:3,d?'D':'F'))return -1;return __real_fsync(fd);}
'''
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'Software/tools/atlas_vfat_intent.c');a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);w=d/'fault.c';w.write_text(WRAPPER);so=d/'a.so'
  subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC','-I'+str(ROOT/'Software/tools'),str(a.source),str(w),'-Wl,--wrap=write','-Wl,--wrap=read','-Wl,--wrap=fsync','-lcrypto','-o',str(so)],check=True)
  l=C.CDLL(str(so));l.select_fault.argtypes=[C.c_int]*4;l.trace_events.restype=C.c_char_p
  create=l.atlas_vfat_intent_create_guarded;create.argtypes=[C.c_int,GUARD,P,C.POINTER(Intent)];create.restype=C.c_int
  @GUARD
  def guard(_,fd):
   try:os.fstat(fd);return 0
   except OSError:return errno.ESTALE
  for name,k,n,e,short,want in [('normal',0,0,0,0,OK),('disk-full',1,1,errno.ENOSPC,0,UNCERTAIN),('partial',1,2,errno.EIO,1,UNCERTAIN),('file-fsync',3,1,errno.EIO,0,UNCERTAIN),('dir-fsync',4,1,errno.EIO,0,UNCERTAIN),('readback',2,1,errno.EIO,0,UNCERTAIN),('short',0,0,0,1,OK),('eintr-write',1,1,errno.EINTR,0,OK),('eintr-read',2,1,errno.EINTR,0,OK)]:
   root=d/name;root.mkdir(mode=0o700);fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY);i=record()
   try:
    l.select_fault(k,n,e,short);z=create(fd,guard,None,C.byref(i));trace=l.trace_events().decode();assert z==want,(name,z,want,trace)
    if want==OK:assert all(c in trace for c in 'wFDr') and trace.index('w')<trace.index('F')<trace.index('D')<trace.index('r'),(name,trace)
    elif name in ('file-fsync','dir-fsync'):assert 'r' not in trace
    before=(root/MARKER).read_bytes();l.select_fault(0,0,0,0);assert create(fd,guard,None,C.byref(i))==EXISTS and (root/MARKER).read_bytes()==before
   finally:os.close(fd)
  print('PASS 9 actual intent write/read/flush failure, short IO, EINTR and no-replay groups')
if __name__=='__main__':main()
