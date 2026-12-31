"""Read-only guarded recovery classification of exact bytes; no actual mount."""
import argparse,ctypes as C,errno,os,subprocess,tempfile
from pathlib import Path
from test_atlas_vfat_exchange import ROOT,P,GUARD,Result,OK,INVALID,LOST,UNSUPPORTED,IO,LIMIT,RECOVERY,MAX,TEMP
BACKUP='ATLASOLD.BAK'
class Item(C.Structure):_fields_=[('present',C.c_uint32),('size',C.c_uint32),('match',C.c_uint32)]
class Report(C.Structure):_fields_=[('state',C.c_uint32),('target',Item),('stage',Item),('backup',Item)]
UNKNOWN,OLD_ONLY,STAGE_NEW,BACKUP_OLD,NEW_BACKUP,NEW_ONLY,EQUIVALENT=range(7)
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'Software/tools/atlas_vfat_exchange.c');a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);so=d/'inspect.so'
  subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC','-I'+str(ROOT/'Software/tools'),str(a.source),str(ROOT/'Software/tools/atlas_vfat_mount.c'),'-o',str(so)],check=True)
  l=C.CDLL(str(so));f=l.atlas_vfat_recovery_inspect_guarded
  f.argtypes=[C.c_int,GUARD,P,C.c_char_p,P,C.c_size_t,P,C.c_size_t,C.POINTER(Report)];f.restype=Result
  close=l.atlas_vfat_exchange_close;close.argtypes=[P];close.restype=None
  op=l.atlas_vfat_exchange_open_guarded;op.argtypes=[C.c_int,GUARD,P,C.POINTER(P)];op.restype=Result
  old=b'old content';new=b'new content'
  class V:
   def __init__(self,name,values):
    self.root=d/name;self.root.mkdir();self.fd=os.open(self.root,os.O_RDONLY|os.O_DIRECTORY);self.trigger=None;self.calls=0
    for n,b in zip(('old.txt',TEMP,BACKUP),values):
     if b is not None:(self.root/n).write_bytes(b)
    (self.root/'KEEP').write_bytes(b'unrelated')
    @GUARD
    def guard(_,fd):
     self.calls+=1
     if self.trigger:return self.trigger()
     return 0
    self.cb=guard
   def inspect(self,o=old,n=new,name=b'OLD.TXT'):
    report=Report();C.memset(C.byref(report),0xa5,C.sizeof(report))
    z=f(self.fd,self.cb,None,name,o,len(o),n,len(n),C.byref(report))
    return z,report
   def stop(self):os.close(self.fd)
  X=None;O=old;N=new
  cases=[('old-only',(O,X,X),OLD_ONLY,(1,0,0)),
    ('staged',(O,N,X),STAGE_NEW,(1,2,0)),
    ('backup',(X,N,O),BACKUP_OLD,(0,2,1)),
    ('published',(N,X,O),NEW_BACKUP,(2,0,1)),
    ('new-only',(N,X,X),NEW_ONLY,(2,0,0)),
    ('racer',(b'racer',N,O),UNKNOWN,(0,2,1)),
    ('wrong-backup',(N,X,b'X'*len(O)),UNKNOWN,(2,0,0)),
    ('unknown-stage',(O,b'X'*len(N),X),UNKNOWN,(1,0,0)),
    ('missing',(X,X,X),UNKNOWN,(0,0,0)),
    ('extra-artifacts',(N,N,O),UNKNOWN,(2,2,1))]
  for name,vals,state,matches in cases:
   v=V(name,vals)
   paths=[v.root,*v.root.iterdir()]
   for path in paths:os.utime(path,ns=(1_000_000_000,path.stat().st_mtime_ns))
   atimes={str(p):p.stat().st_atime_ns for p in paths}
   z,r=v.inspect();assert z.code==OK and r.state==state,(name,z.code,r.state,state)
   assert tuple(i.match for i in (r.target,r.stage,r.backup))==matches
   assert tuple(i.present for i in (r.target,r.stage,r.backup))==tuple(int(b is not None) for b in vals)
   assert tuple(i.size for i in (r.target,r.stage,r.backup))==tuple(0 if b is None else len(b) for b in vals)
   assert {n:Path(n).stat().st_atime_ns for n in atimes}==atimes,'recovery read updated atime'
   assert tuple((v.root/x).read_bytes() if (v.root/x).exists() else None for x in ('old.txt',TEMP,BACKUP))==vals
   if vals[1] is not None or vals[2] is not None:
    h=P();assert op(v.fd,v.cb,None,C.byref(h)).code==RECOVERY and not h
   v.stop()
  v=V('equal',(O,X,X));z,r=v.inspect(O,O);assert z.code==OK and r.state==EQUIVALENT and r.target.match==3;v.stop()
  v=V('zero',(b'',X,X));z,r=v.inspect(b'',N);assert z.code==OK and r.state==OLD_ONLY and r.target.present and not r.target.size;v.stop()
  v=V('aliases',(O,X,X));(v.root/'OLD.TXT').write_bytes(O);z,r=v.inspect();assert z.code==UNSUPPORTED and bytes(r)==bytes(C.sizeof(r));v.stop()
  v=V('symlink',(O,X,X));(v.root/BACKUP).symlink_to(v.root/'old.txt');z,r=v.inspect();assert z.code==UNSUPPORTED and bytes(r)==bytes(C.sizeof(r));v.stop()
  v=V('lost',(O,N,X));v.trigger=lambda:errno.ESTALE;z,r=v.inspect();assert z.code==LOST and bytes(r)==bytes(C.sizeof(r));v.stop()
  v=V('invalid',(O,X,X));z,r=v.inspect(name=b'../outside');assert z.code==INVALID and bytes(r)==bytes(C.sizeof(r));v.stop()
  v=V('changed',(O,N,X))
  def race():
   if v.calls==8:(v.root/TEMP).write_bytes(b'changed')
   return 0
  v.trigger=race;z,r=v.inspect();assert z.code==IO and bytes(r)==bytes(C.sizeof(r)),(z.code,r.state,v.calls);v.stop()
  v=V('changed-listing',(O,N,X))
  def race_listing():
   if v.calls==12:(v.root/'OTHER').write_bytes(b'new unrelated object')
   return 0
  v.trigger=race_listing;z,r=v.inspect();assert z.code==IO and bytes(r)==bytes(C.sizeof(r)),(z.code,r.state,v.calls);v.stop()
  # Final independent guard samples must not publish a partial report.
  v=V('late-loss',(O,N,X))
  v.trigger=lambda:errno.ESTALE if v.calls==14 else 0
  z,r=v.inspect();assert z.code==LOST and bytes(r)==bytes(C.sizeof(r)),(z.code,v.calls);v.stop()
  print('PASS 19 exact read-only recovery observations/negative cases; no writes or atime change')
if __name__=='__main__':main()
