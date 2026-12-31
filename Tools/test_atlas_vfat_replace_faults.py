"""Inject faults into the actual guarded replacement; disposable files only."""
import argparse,ctypes as C,errno,os,subprocess,tempfile
from pathlib import Path
from test_atlas_vfat_exchange import ROOT,P,GUARD,Result,OK,LOST,IO,UNKNOWN,RECOVERY,UNSUPPORTED,TEMP
from test_atlas_vfat_exchange_faults import WRAPPERS
from test_atlas_vfat_recovery_inspect import Report,OLD_ONLY,STAGE_NEW,BACKUP_OLD,NEW_BACKUP,NEW_ONLY
BACKUP='ATLASOLD.BAK'
MORE=r'''
int __real_unlinkat(int,const char *,int);
int __wrap_unlinkat(int d,const char *name,int flags){
    if(fault(6)){errno=err;return -1;}return __real_unlinkat(d,name,flags);
}
'''
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'Software/tools/atlas_vfat_exchange.c');a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);w=d/'fault.c';w.write_text(WRAPPERS.replace('#include <fcntl.h>','#include <fcntl.h>\n#include <linux/fs.h>').replace('if(fault(5)){errno=err;return -1;}','if(e!=RENAME_NOREPLACE){errno=EPERM;return -1;}\n    if(fault(5)){errno=err;return -1;}')+MORE);so=d/'fault.so'
  subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC','-I'+str(ROOT/'Software/tools'),str(a.source),str(ROOT/'Software/tools/atlas_vfat_mount.c'),str(w),*['-Wl,--wrap='+n for n in ('fsync','syncfs','write','pread','syscall','openat','unlinkat')],'-o',str(so)],check=True)
  l=C.CDLL(str(so));op=l.atlas_vfat_exchange_open_guarded;op.argtypes=[C.c_int,GUARD,P,C.POINTER(P)];op.restype=Result
  close=l.atlas_vfat_exchange_close;close.argtypes=[P];close.restype=None
  rp=l.atlas_vfat_exchange_replace;rp.argtypes=[P,C.c_char_p,P,C.c_size_t,P,C.c_size_t];rp.restype=Result
  l.set_fault.argtypes=[C.c_int]*5;l.calls.restype=C.c_int
  inspect=l.atlas_vfat_recovery_inspect_guarded;inspect.argtypes=[C.c_int,GUARD,P,C.c_char_p,P,C.c_size_t,P,C.c_size_t,C.POINTER(Report)];inspect.restype=Result
  old=b'original bytes';new=b'next content'
  @GUARD
  def guard(_,fd):
   try:os.fstat(fd);return 0
   except OSError:return errno.ESTALE
  # file-state tuple (original target, stage, backup) after each injected
  # syscall fault; non-journaled filesystem never promises atomic rename.
  O=old;N=new;X=None
  cases=[
   ('write-stage',3,1,errno.EIO,IO,(O,X,X),False),
   ('disk-full',3,1,errno.ENOSPC,11,(O,X,X),False),
   ('stage-fsync',1,1,errno.EIO,IO,(O,X,X),False),
   ('original-read',4,1,errno.EIO,IO,(O,X,X),False),
   ('stage-readback',4,2,errno.EIO,IO,(O,X,X),False),
   ('original-recheck',4,3,errno.EIO,IO,(O,X,X),False),
   ('no-safe-rename',5,1,errno.EOPNOTSUPP,UNSUPPORTED,(O,X,X),False),
   ('backup-move-uncertain',5,1,errno.EIO,UNKNOWN,(O,N,X),True),
   ('backup-collision',5,1,errno.EEXIST,RECOVERY,(O,N,X),True),
   ('backup-flush',1,2,errno.EIO,UNKNOWN,(X,N,O),True),
   ('backup-syncfs',2,1,errno.EIO,UNKNOWN,(X,N,O),True),
   ('backup-readback',4,4,errno.EIO,UNKNOWN,(X,N,O),True),
   ('new-move-uncertain',5,2,errno.EIO,UNKNOWN,(X,N,O),True),
   ('new-move-collision',5,2,errno.EEXIST,UNKNOWN,(X,N,O),True),
   ('new-flush',1,3,errno.EIO,UNKNOWN,(N,X,O),True),
   ('new-syncfs',2,2,errno.EIO,UNKNOWN,(N,X,O),True),
   ('new-readback',4,5,errno.EIO,UNKNOWN,(N,X,O),True),
   ('old-final-readback',4,6,errno.EIO,UNKNOWN,(N,X,O),True),
   ('backup-unlink',6,1,errno.EIO,UNKNOWN,(N,X,O),True),
   ('retire-flush',1,4,errno.EIO,UNKNOWN,(N,X,X),True),
   ('retire-syncfs',2,3,errno.EIO,UNKNOWN,(N,X,X),True),
   ('retire-readback',4,7,errno.EIO,UNKNOWN,(N,X,X),True),
  ]
  def value(p):return p.read_bytes() if p.exists() else None
  for name,k,n,e,want,state,fenced in cases:
   root=d/name;root.mkdir();(root/'OLD.TXT').write_bytes(old);(root/'KEEP').write_bytes(b'other')
   fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY);v=P();l.set_fault(0,0,0,0,0)
   assert op(fd,guard,None,C.byref(v)).code==OK
   l.set_fault(k,n,e,1,0);got=rp(v,b'OLD.TXT',old,len(old),new,len(new))
   actual=tuple(value(root/x) for x in ('OLD.TXT',TEMP,BACKUP))
   assert got.code==want and actual==state,(name,got.code,got.error,got.phase,want,actual,state,l.calls())
   assert (root/'KEEP').read_bytes()==b'other'
   if fenced:
    l.set_fault(0,0,0,0,0);assert rp(v,b'OLD.TXT',old,len(old),new,len(new)).code==LOST
    assert tuple(value(root/x) for x in ('OLD.TXT',TEMP,BACKUP))==state
   # Observe the actual artifacts left by the failed C operation, with
   # a separate read-only inspector; no writable session is resurrected.
   l.set_fault(0,0,0,0,0);report=Report()
   z=inspect(fd,guard,None,b'OLD.TXT',old,len(old),new,len(new),C.byref(report))
   states={(O,X,X):OLD_ONLY,(O,N,X):STAGE_NEW,(X,N,O):BACKUP_OLD,(N,X,O):NEW_BACKUP,(N,X,X):NEW_ONLY}
   assert z.code==OK and report.state==states[state],(name,z.code,report.state,states[state])
   assert tuple(value(root/x) for x in ('OLD.TXT',TEMP,BACKUP))==state
   if fenced:assert rp(v,b'OLD.TXT',old,len(old),new,len(new)).code==LOST
   close(v);os.close(fd)
  # Explicit competing target after the first move: preserve all three
  # files, including the racing entry, never overwrite it.
  for name,expected in [('racing-target',(b'racer',new,old)),('racing-backup',(old,new,b'racer'))]:
   root=d/name;root.mkdir();(root/'OLD.TXT').write_bytes(old);fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY);v=P()
   @GUARD
   def race(_,fd):
    if (root/TEMP).exists():
     if name=='racing-target' and (root/BACKUP).exists() and not (root/'OLD.TXT').exists():(root/'OLD.TXT').write_bytes(b'racer')
     if name=='racing-backup' and not (root/BACKUP).exists():(root/BACKUP).write_bytes(b'racer')
    return 0
   l.set_fault(0,0,0,0,0);assert op(fd,race,None,C.byref(v)).code==OK
   got=rp(v,b'OLD.TXT',old,len(old),new,len(new))
   assert got.code in (UNKNOWN,RECOVERY) and tuple(value(root/x) for x in ('OLD.TXT',TEMP,BACKUP))==expected,(name,got.code)
   assert rp(v,b'OLD.TXT',old,len(old),new,len(new)).code==LOST
   report=Report();z=inspect(fd,guard,None,b'OLD.TXT',old,len(old),new,len(new),C.byref(report))
   assert z.code==OK and report.state==0 and tuple(value(root/x) for x in ('OLD.TXT',TEMP,BACKUP))==expected
   close(v);os.close(fd)
  print('PASS 22 syscall fault cases plus two competing entries; no overwrite/replay')
if __name__=='__main__':main()
