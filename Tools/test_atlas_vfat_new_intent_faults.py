"""Actual syscall errors across private create record and external NOREPLACE creation."""
import ctypes as C,errno,os,subprocess,tempfile
from pathlib import Path
from test_atlas_vfat_exchange import ROOT,P,GUARD,Result,OK,LOST,IO,UNKNOWN,RECOVERY,TEMP,UNSUPPORTED
from test_atlas_vfat_intent import MARKER,OK as IOK,UNCERTAIN,EXISTS as IEXISTS
from test_atlas_vfat_intent_replace import RECEIPT,Outcome,Observation
from test_atlas_vfat_exchange_faults import WRAPPERS
from test_atlas_vfat_new_intent_create import ABSENT,STAGED,NEW_PRESENT

def main():
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);base=ROOT/'Software/tools';w=d/'fault.c';w.write_text(WRAPPERS);so=d/'a.so';sources=[base/n for n in ('atlas_vfat_intent.c','atlas_vfat_intent_replace.c','atlas_vfat_mount.c','atlas_vfat_exchange.c','atlas_vfat_recovery_digest.c')]
  subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC','-I'+str(base),*map(str,sources),str(w),*['-Wl,--wrap='+n for n in ('fsync','syncfs','write','pread','syscall','openat')],'-lcrypto','-o',str(so)],check=True)
  l=C.CDLL(str(so));op=l.atlas_vfat_exchange_open_guarded;op.argtypes=[C.c_int,GUARD,P,C.POINTER(P)];op.restype=Result;close=l.atlas_vfat_exchange_close;close.argtypes=[P]
  f=l.atlas_vfat_intent_create_new_guarded;f.argtypes=[P,C.c_char_p,P,C.c_size_t,C.c_int,GUARD,P,P,RECEIPT,P,C.POINTER(Outcome)];f.restype=C.c_int
  ins=l.atlas_vfat_intent_inspect_new_guarded;ins.argtypes=[C.c_int,GUARD,P,RECEIPT,P,C.c_int,GUARD,P,P,C.POINTER(Observation)];ins.restype=C.c_int
  l.set_fault.argtypes=[C.c_int]*5;txn=bytes(range(1,17));volume=bytes(range(1,33));data=b'0123456789'*101
  cases=[('intent-write',3,1,errno.EIO,RECOVERY,False,False,False),('intent-file-sync',1,1,errno.EIO,RECOVERY,False,False,False),('intent-dir-sync',1,2,errno.EIO,RECOVERY,False,False,False),
      ('stage-write',3,2,errno.ENOSPC,11,True,False,False),('stage-sync',1,3,errno.EIO,IO,True,False,False),('stage-read',4,1,errno.EIO,IO,True,False,False),('rename-unsupported',5,1,errno.EOPNOTSUPP,UNSUPPORTED,True,False,False),
      ('rename-uncertain',5,1,errno.EIO,UNKNOWN,True,False,True),('final-sync',1,4,errno.EIO,UNKNOWN,True,True,False),('final-syncfs',2,1,errno.EIO,UNKNOWN,True,True,False),('final-read',4,2,errno.EIO,UNKNOWN,True,True,False)]
  for name,k,n,e,want,persisted,published,staged in cases:
   root=d/name;root.mkdir();ext=root/'ext';ext.mkdir();j=root/'j';j.mkdir(mode=0o700);(ext/'KEEP').write_bytes(b'original');target=ext/'PC.TXT';marker=j/MARKER;efd=os.open(ext,os.O_RDONLY|os.O_DIRECTORY);jfd=os.open(j,os.O_RDONLY|os.O_DIRECTORY);v=P()
   @GUARD
   def eg(_,fd):
    p=ext.stat();s=os.fstat(fd);return 0 if (p.st_dev,p.st_ino)==(s.st_dev,s.st_ino) else errno.ESTALE
   @GUARD
   def jg(_,fd):
    p=j.stat();s=os.fstat(fd);return 0 if (p.st_dev,p.st_ino)==(s.st_dev,s.st_ino) else errno.ESTALE
   @RECEIPT
   def rv(_,fd,out):
    if eg(None,fd):return errno.ESTALE
    C.memmove(out,volume,32);return 0
   l.set_fault(0,0,0,0,0);assert op(efd,eg,None,C.byref(v)).code==OK
   l.set_fault(k,n,e,1,0);o=Outcome();rc=f(v,b'PC.TXT',data,len(data),jfd,jg,None,txn,rv,None,C.byref(o))
   assert rc==want and bool(o.intent_persisted)==persisted and bool(o.replacement_started)==persisted and marker.exists(),(name,rc,o.intent_code,persisted,o.intent_persisted)
   assert (ext/'KEEP').read_bytes()==b'original' and target.exists()==published and (ext/TEMP).exists()==staged
   if published:assert target.read_bytes()==data
   if staged:assert (ext/TEMP).read_bytes()==data
   before=marker.read_bytes();l.set_fault(0,0,0,0,0)
   if persisted:
    report=Observation();z=ins(efd,eg,None,rv,None,jfd,jg,None,txn,C.byref(report));assert z==OK and report.report.state==(NEW_PRESENT if published else STAGED if staged else ABSENT),(name,z,report.report.state)
   o=Outcome();assert f(v,b'PC.TXT',data,len(data),jfd,jg,None,txn,rv,None,C.byref(o))!=OK and not o.replacement_started and marker.read_bytes()==before
   close(v);os.close(efd);os.close(jfd)
  print('PASS 11 injected private-intent/external-create syscall faults; preserved evidence and no replay')
if __name__=='__main__':main()
