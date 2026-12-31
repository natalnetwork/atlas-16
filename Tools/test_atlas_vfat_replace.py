"""Actual guarded C replacement on regular disposable directories, no mount."""
import argparse,ctypes as C,errno,os,subprocess,tempfile
from pathlib import Path
from test_atlas_vfat_exchange import ROOT,P,GUARD,Result,OK,INVALID,LOST,UNSUPPORTED,NOT_FOUND,EXISTS,IO,LIMIT,UNKNOWN,RECOVERY,TEMP,MAX
VERIFY=12;BACKUP='ATLASOLD.BAK'
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'Software/tools/atlas_vfat_exchange.c');a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);so=d/'replace.so'
  subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC','-I'+str(ROOT/'Software/tools'),str(a.source),str(ROOT/'Software/tools/atlas_vfat_mount.c'),'-o',str(so)],check=True)
  l=C.CDLL(str(so));op=l.atlas_vfat_exchange_open_guarded;op.argtypes=[C.c_int,GUARD,P,C.POINTER(P)];op.restype=Result
  close=l.atlas_vfat_exchange_close;close.argtypes=[P];close.restype=None
  replace=l.atlas_vfat_exchange_replace;replace.argtypes=[P,C.c_char_p,P,C.c_size_t,P,C.c_size_t];replace.restype=Result
  create=l.atlas_vfat_exchange_create;create.argtypes=[P,C.c_char_p,P,C.c_size_t];create.restype=Result
  read=l.atlas_vfat_exchange_read;read.argtypes=[P,C.c_char_p,P,C.c_size_t,C.POINTER(C.c_size_t)];read.restype=Result
  class Vol:
   def __init__(self,name,old=b'original'):
    self.root=d/name;self.root.mkdir();self.fd=os.open(self.root,os.O_RDONLY|os.O_DIRECTORY);self.v=P();self.trigger=None;self.calls=0
    if old is not None:(self.root/'old.txt').write_bytes(old)
    (self.root/'KEEP').write_bytes(b'other')
    @GUARD
    def guard(_,fd):
     self.calls+=1
     if self.trigger:return self.trigger()
     return 0
    self.cb=guard
   def open(self,expect=OK):
    z=op(self.fd,self.cb,None,C.byref(self.v));assert z.code==expect,(z.code,expect,z.error,z.phase)
   def rep(self,old,new,name=b'OLD.TXT'):
    return replace(self.v,name,old,len(old),new,len(new))
   def stop(self):
    if self.v:close(self.v);self.v=P()
    os.close(self.fd)
   def exact(self,b):
    assert (self.root/'old.txt').read_bytes()==b and (self.root/'KEEP').read_bytes()==b'other'
    assert not (self.root/TEMP).exists() and not (self.root/BACKUP).exists()
  v=Vol('normal');v.open();z=v.rep(b'original',b'new bytes');assert z.code==OK,(z.code,z.error,z.phase);v.exact(b'new bytes');v.stop()
  v=Vol('empty',b'');v.open();assert v.rep(b'',b'').code==OK;v.exact(b'');v.stop()
  old=bytes(range(256))*(MAX//256);new=old[::-1]
  v=Vol('max',old);v.open();assert v.rep(old,new).code==OK;v.exact(new);v.stop()
  v=Vol('mismatch');v.open();assert v.rep(b'wrong???',b'new').code==VERIFY;v.exact(b'original');assert v.rep(b'wrong',b'new').code==VERIFY;v.exact(b'original');v.stop()
  v=Vol('missing',None);v.open();assert v.rep(b'',b'new').code==NOT_FOUND;assert not (v.root/TEMP).exists();v.stop()
  v=Vol('reserved');v.open();assert v.rep(b'original',b'x',BACKUP.encode()).code==INVALID
  assert create(v.v,BACKUP.encode(),b'x',1).code==INVALID
  assert v.rep(b'original',b'x',b'../OLD').code==INVALID
  assert replace(v.v,b'OLD.TXT',None,1,b'x',1).code==INVALID
  assert replace(v.v,b'OLD.TXT',b'x',MAX+1,b'x',1).code==LIMIT;v.exact(b'original');v.stop()
  v=Vol('unresolved');(v.root/BACKUP).write_bytes(b'unknown old');v.open(RECOVERY);assert (v.root/BACKUP).read_bytes()==b'unknown old';v.stop()
  v=Vol('change-before');v.open()
  def change():
   if (v.root/TEMP).exists() and (v.root/'old.txt').read_bytes()==b'original':
    (v.root/'old.txt').write_bytes(b'external')
   return 0
  v.trigger=change;z=v.rep(b'original',b'new');assert z.code in (VERIFY,IO),(z.code,z.phase);v.exact(b'external');v.stop()
  v=Vol('lost');v.open();v.trigger=lambda:errno.ESTALE
  assert v.rep(b'original',b'new').code==LOST;v.exact(b'original');v.stop()
  print('PASS 14 guarded replacement behavioral groups, up to 4 MiB; no physical media')
if __name__=='__main__':main()
