"""Durable no-replace creation, observed states only; ordinary-file fixtures."""
import argparse,ctypes as C,errno,hashlib,os,subprocess,tempfile
from pathlib import Path
from test_atlas_vfat_exchange import ROOT,P,GUARD,Result,OK,LOST,UNKNOWN,RECOVERY,MAX,TEMP
from test_atlas_vfat_intent import MARKER,OK as IOK,EXISTS as IEXISTS,UNCERTAIN,INVALID as IINVALID
from test_atlas_vfat_intent_replace import RECEIPT,Outcome,Observation
from test_atlas_vfat_new_intent import NewIntent
CONFLICT,ABSENT,STAGED,NEW_PRESENT=range(4)
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'Software/tools/atlas_vfat_intent_replace.c');a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);base=ROOT/'Software/tools';so=d/'a.so';sources=[base/n for n in ('atlas_vfat_intent.c','atlas_vfat_mount.c','atlas_vfat_exchange.c','atlas_vfat_recovery_digest.c')]+[a.source]
  subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC','-I'+str(base),*map(str,sources),'-lcrypto','-o',str(so)],check=True)
  l=C.CDLL(str(so));f=getattr(l,'atlas_vfat_intent_create_new_guarded',None);inspect=getattr(l,'atlas_vfat_intent_inspect_new_guarded',None);assert f and inspect,'durable creation composition missing'
  f.argtypes=[P,C.c_char_p,P,C.c_size_t,C.c_int,GUARD,P,P,RECEIPT,P,C.POINTER(Outcome)];f.restype=C.c_int
  inspect.argtypes=[C.c_int,GUARD,P,RECEIPT,P,C.c_int,GUARD,P,P,C.POINTER(Observation)];inspect.restype=C.c_int
  op=l.atlas_vfat_exchange_open_guarded;op.argtypes=[C.c_int,GUARD,P,C.POINTER(P)];op.restype=Result;close=l.atlas_vfat_exchange_close;close.argtypes=[P]
  read=l.atlas_vfat_new_intent_read_guarded;read.argtypes=[C.c_int,GUARD,P,P,P,C.POINTER(NewIntent)];read.restype=C.c_int
  oldinspect=l.atlas_vfat_intent_inspect_guarded;oldinspect.argtypes=inspect.argtypes;oldinspect.restype=C.c_int
  data=b'new file';receipt=bytes(range(1,33));txn=bytes(range(1,17));BACKUP='ATLASOLD.BAK'
  class F:
   def __init__(self,name,existing=None):
    root=d/name;root.mkdir();self.ext=root/'ext';self.ext.mkdir(mode=0o700);self.journal=root/'journal';self.journal.mkdir(mode=0o700);self.marker=self.journal/MARKER
    self.target=self.ext/'PC.TXT';self.existing=existing
    if existing is not None:self.target.write_bytes(existing)
    self.external=os.open(self.ext,os.O_RDONLY|os.O_DIRECTORY);self.internal=os.open(self.journal,os.O_RDONLY|os.O_DIRECTORY);self.v=P();self.trigger=None;self.jtrigger=None;self.rtrigger=None;self.samples=0;self.unguarded_mutation=False
    @GUARD
    def eg(_,fd):
     st=os.fstat(fd);p=self.ext.stat()
     if (st.st_dev,st.st_ino)!=(p.st_dev,p.st_ino):return errno.ESTALE
     if (self.ext/TEMP).exists() or (self.ext/BACKUP).exists() or (self.target.exists() and self.target.read_bytes()!=existing):
      if not self.marker.exists() or self.marker.stat().st_size!=184:self.unguarded_mutation=True
     return self.trigger() if self.trigger else 0
    @GUARD
    def jg(_,fd):
     st=os.fstat(fd);p=self.journal.stat()
     return errno.ESTALE if (st.st_dev,st.st_ino)!=(p.st_dev,p.st_ino) else (self.jtrigger() if self.jtrigger else 0)
    @RECEIPT
    def rv(_,fd,out):
     self.samples+=1;res=self.rtrigger(self.samples) if self.rtrigger else receipt
     if isinstance(res,int):return res
     C.memmove(out,res,32);return 0
    self.eg=eg;self.jg=jg;self.rv=rv;assert op(self.external,self.eg,None,C.byref(self.v)).code==OK
   def run(self,new=data,identity=txn,name=b'PC.TXT'):
    out=Outcome();rc=f(self.v,name,new,len(new),self.internal,self.jg,None,identity,self.rv,None,C.byref(out));assert not self.unguarded_mutation and rc==out.exchange.code;return out
   def inspect(self,identity=txn,legacy=False):
    out=Observation();z=(oldinspect if legacy else inspect)(self.external,self.eg,None,self.rv,None,self.internal,self.jg,None,identity,C.byref(out));assert z==out.exchange.code;return out
   def close(self):close(self.v);os.close(self.external);os.close(self.internal)
  x=F('success');r=x.run();assert r.intent_code==IOK and r.intent_persisted and r.replacement_started and r.exchange.code==OK and x.target.read_bytes()==data
  i=NewIntent();assert read(x.internal,x.jg,None,txn,receipt,C.byref(i))==IOK and bytes(i.new_content.digest)==hashlib.sha256(data).digest()
  assert x.inspect().report.state==NEW_PRESENT and x.inspect(legacy=True).exchange.code!=OK
  assert x.run(b'other').intent_code==IEXISTS and x.target.read_bytes()==data;x.close()
  x=F('empty');assert x.run(b'').exchange.code==OK and x.target.read_bytes()==b'' and x.inspect().report.state==NEW_PRESENT;x.close()
  x=F('existing',b'original');r=x.run();assert r.intent_persisted and r.exchange.code==5 and x.target.read_bytes()==b'original' and x.inspect().report.state==CONFLICT;x.close()
  x=F('identical-existing',data);r=x.run();assert r.exchange.code==5 and x.inspect().report.state==NEW_PRESENT;x.close()
  x=F('journal-lost');x.jtrigger=lambda:errno.ESTALE;r=x.run();assert not r.intent_persisted and not r.replacement_started and not x.target.exists();x.close()
  x=F('journal-uncertain');x.jtrigger=lambda:errno.ESTALE if x.marker.exists() else 0;r=x.run();assert r.intent_code==UNCERTAIN and not r.replacement_started and not x.target.exists();x.close()
  x=F('receipt-drift');x.rtrigger=lambda n:receipt if n==1 else b'v'*32;r=x.run();assert r.intent_persisted and not r.replacement_started and not x.target.exists();x.rtrigger=None;assert x.inspect().report.state==ABSENT;x.close()
  x=F('staged-loss');x.rtrigger=lambda n:b'v'*32 if (x.ext/TEMP).exists() else receipt;r=x.run();assert r.intent_persisted and r.replacement_started and r.exchange.code in (UNKNOWN,RECOVERY,LOST) and not x.target.exists() and (x.ext/TEMP).exists();x.rtrigger=None
  # Early stage may be empty or partial, never inferred complete.
  z=x.inspect();assert z.exchange.code==OK and z.report.state in (STAGED,CONFLICT);x.close()
  x=F('publication-loss');x.rtrigger=lambda n:b'v'*32 if x.target.exists() else receipt;r=x.run();assert r.intent_persisted and r.exchange.code in (UNKNOWN,RECOVERY,LOST) and x.target.read_bytes()==data;x.rtrigger=None;assert x.inspect().report.state==NEW_PRESENT
  x.rtrigger=lambda n:b'v'*32;z=x.inspect();assert z.exchange.code!=OK and bytes(z.report)==bytes(C.sizeof(z.report));x.close()
  x=F('backup-conflict');assert x.run().exchange.code==OK;(x.ext/BACKUP).write_bytes(b'old');assert x.inspect().report.state==CONFLICT;x.close()
  x=F('bad-id');r=x.run(identity=bytes(16));assert r.intent_code==IINVALID and not r.replacement_started and not x.marker.exists();x.close()
  print('PASS 11 new-file durable composition groups; no overwrite, no inference of commit')
if __name__=='__main__':main()
