"""Durable intent precedes all external writes, exact live media receipt throughout."""
import argparse,ctypes as C,errno,hashlib,os,subprocess,tempfile
from pathlib import Path
from test_atlas_vfat_exchange import ROOT,P,GUARD,Result,OK,LOST,UNKNOWN,RECOVERY,MAX,TEMP
from test_atlas_vfat_intent import Intent,record,MARKER,OK as IOK,EXISTS as IEXISTS,UNCERTAIN,INVALID as IINVALID
from test_atlas_vfat_recovery_inspect import Report,OLD_ONLY,NEW_ONLY,NEW_BACKUP,BACKUP_OLD
VERIFY=12
RECEIPT=C.CFUNCTYPE(C.c_int,P,C.c_int,P)
class Outcome(C.Structure):_fields_=[('intent_code',C.c_int),('exchange',Result),('intent_persisted',C.c_int),('replacement_started',C.c_int)]
class Observation(C.Structure):_fields_=[('intent_code',C.c_int),('exchange',Result),('report',Report)]
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'Software/tools/atlas_vfat_intent_replace.c');a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);base=ROOT/'Software/tools';so=d/'a.so'
  sources=[base/n for n in ('atlas_vfat_intent.c','atlas_vfat_mount.c','atlas_vfat_exchange.c','atlas_vfat_recovery_digest.c')]+[a.source]
  subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC','-I'+str(base),*[str(x) for x in sources if x.exists()],'-lcrypto','-o',str(so)],check=True)
  l=C.CDLL(str(so));f=getattr(l,'atlas_vfat_intent_replace_guarded',None);inspect=getattr(l,'atlas_vfat_intent_inspect_guarded',None);assert f and inspect,'durable replacement composition missing'
  f.argtypes=[P,C.c_char_p,P,C.c_size_t,P,C.c_size_t,C.c_int,GUARD,P,P,RECEIPT,P,C.POINTER(Outcome)];f.restype=C.c_int
  inspect.argtypes=[C.c_int,GUARD,P,RECEIPT,P,C.c_int,GUARD,P,P,C.POINTER(Observation)];inspect.restype=C.c_int
  op=l.atlas_vfat_exchange_open_guarded;op.argtypes=[C.c_int,GUARD,P,C.POINTER(P)];op.restype=Result
  close=l.atlas_vfat_exchange_close;close.argtypes=[P];close.restype=None
  read=l.atlas_vfat_intent_read_guarded;read.argtypes=[C.c_int,GUARD,P,P,P,C.POINTER(Intent)];read.restype=C.c_int
  old=b'original bytes';new=b'next content';receipt=bytes(range(1,33));txn=bytes(range(1,17));BACKUP='ATLASOLD.BAK'
  class F:
   def __init__(self,name):
    root=d/name;root.mkdir();self.ext=root/'ext';self.ext.mkdir(mode=0o700);self.journal=root/'journal';self.journal.mkdir(mode=0o700);self.marker=self.journal/MARKER
    self.target=self.ext/'PC.TXT';self.target.write_bytes(old);self.external=os.open(self.ext,os.O_RDONLY|os.O_DIRECTORY);self.internal=os.open(self.journal,os.O_RDONLY|os.O_DIRECTORY);self.v=P();self.trigger=None;self.jtrigger=None;self.rtrigger=None;self.samples=0;self.unguarded_mutation=False
    @GUARD
    def eg(_,fd):
     st=os.fstat(fd);p=self.ext.stat()
     if (st.st_dev,st.st_ino)!=(p.st_dev,p.st_ino):return errno.ESTALE
     if (self.ext/TEMP).exists() or (self.ext/BACKUP).exists() or (self.target.exists() and self.target.read_bytes()!=old):
      if not self.marker.exists() or self.marker.stat().st_size!=184:self.unguarded_mutation=True
     return self.trigger() if self.trigger else 0
    @GUARD
    def jg(_,fd):
     st=os.fstat(fd);p=self.journal.stat()
     if(st.st_dev,st.st_ino)!=(p.st_dev,p.st_ino):return errno.ESTALE
     return self.jtrigger() if self.jtrigger else 0
    @RECEIPT
    def rv(_,fd,out):
     self.samples+=1
     st=os.fstat(fd);p=self.ext.stat()
     if(st.st_dev,st.st_ino)!=(p.st_dev,p.st_ino):return errno.ESTALE
     val=self.rtrigger(self.samples) if self.rtrigger else receipt
     if isinstance(val,int):return val
     C.memmove(out,val,32);return 0
    self.eg=eg;self.jg=jg;self.rv=rv
    assert op(self.external,self.eg,None,C.byref(self.v)).code==OK
   def run(self,o=old,n=new,identity=txn,name=b'PC.TXT',internal=None):
    out=Outcome();rc=f(self.v,name,o,len(o),n,len(n),self.internal if internal is None else internal,self.jg,None,identity,self.rv,None,C.byref(out));assert not self.unguarded_mutation
    assert rc==out.exchange.code
    return out
   def inspect(self,identity=txn):
    out=Observation();z=inspect(self.external,self.eg,None,self.rv,None,self.internal,self.jg,None,identity,C.byref(out));assert z==out.exchange.code
    return out
   def close(self):close(self.v);os.close(self.external);os.close(self.internal)
  f0=F('success');result=f0.run();assert result.intent_code==IOK and result.intent_persisted and result.replacement_started and result.exchange.code==OK and f0.target.read_bytes()==new
  i=Intent();assert read(f0.internal,f0.jg,None,txn,receipt,C.byref(i))==IOK
  assert i.name==b'PC.TXT' and bytes(i.old.digest)==hashlib.sha256(old).digest() and bytes(i.new_content.digest)==hashlib.sha256(new).digest() and i.old.size==len(old) and i.new_content.size==len(new)
  assert f0.samples>10,'volume observer not used at replacement gates'
  z=f0.inspect();assert z.exchange.code==OK and z.report.state==NEW_ONLY
  r=f0.run(new,b'next again');assert r.intent_code==IEXISTS and not r.replacement_started and f0.target.read_bytes()==new
  f0.close()
  f0=F('journal-lost');f0.jtrigger=lambda:errno.ESTALE;r=f0.run();assert not r.intent_persisted and not r.replacement_started and f0.target.read_bytes()==old and not f0.marker.exists();f0.close()
  f0=F('journal-uncertain');f0.jtrigger=lambda:errno.ESTALE if f0.marker.exists() else 0;r=f0.run();assert r.intent_code==UNCERTAIN and not r.replacement_started and f0.target.read_bytes()==old and f0.marker.exists();f0.close()
  f0=F('wrong-old');r=f0.run(b'wrong bytes');assert r.intent_persisted and r.exchange.code==VERIFY and f0.target.read_bytes()==old;f0.close()
  f0=F('wrong-volume-before');f0.rtrigger=lambda n:receipt if n==1 else b'v'*32;r=f0.run();assert r.intent_persisted and r.exchange.code==LOST and f0.target.read_bytes()==old;f0.close()
  f0=F('volume-loss-mid');f0.rtrigger=lambda n:b'v'*32 if (f0.ext/BACKUP).exists() else receipt;r=f0.run();assert r.intent_persisted and r.exchange.code in (UNKNOWN,RECOVERY,LOST);assert (f0.ext/BACKUP).read_bytes()==old;f0.rtrigger=None
  z=f0.inspect();assert z.exchange.code==OK and z.report.state==BACKUP_OLD
  f0.rtrigger=lambda n:b'v'*32;z=f0.inspect();assert z.exchange.code!=OK and bytes(z.report)==bytes(C.sizeof(z.report));f0.close()
  f0=F('bad-id');r=f0.run(identity=bytes(16));assert r.intent_code==IINVALID and not r.replacement_started and not f0.marker.exists();f0.close()
  f0=F('zero-receipt');f0.rtrigger=lambda n:bytes(32);r=f0.run();assert r.exchange.code==LOST and not r.intent_persisted and not r.replacement_started and f0.target.read_bytes()==old;f0.close()
  f0=F('bad-name');r=f0.run(name=b'../outside');assert not r.intent_persisted and not r.replacement_started and not f0.marker.exists();f0.close()
  f0=F('volume-unavailable');f0.rtrigger=lambda n:errno.ESTALE;r=f0.run();assert not r.intent_persisted and not r.replacement_started and f0.target.read_bytes()==old;f0.close()
  f0=F('record-removal')
  def remove_record(n):
   if n>1 and f0.marker.exists():f0.marker.unlink()
   return receipt
  f0.rtrigger=remove_record;r=f0.run();assert r.intent_persisted and not r.replacement_started and r.exchange.code!=OK and f0.target.read_bytes()==old and not f0.marker.exists();f0.close()
  f0=F('record-removal-mid')
  def remove_mid(n):
   if (f0.ext/BACKUP).exists() and f0.marker.exists():f0.marker.unlink()
   return receipt
  # Deliberately lost retained evidence after first move. The exchange may
  # already have mutated the directory, but must not publish/retire further.
  f0.rtrigger=remove_mid;out=Outcome();z=f(f0.v,b'PC.TXT',old,len(old),new,len(new),f0.internal,f0.jg,None,txn,f0.rv,None,C.byref(out))
  assert z in (UNKNOWN,RECOVERY,LOST) and not f0.target.exists() and (f0.ext/BACKUP).read_bytes()==old and (f0.ext/TEMP).read_bytes()==new;f0.close()
  f0=F('same-root');r=f0.run(internal=f0.external);assert not r.intent_persisted and not r.replacement_started and f0.target.read_bytes()==old;f0.close()
  f0=F('snapshot');payload=C.create_string_buffer(new);f0.jtrigger=lambda:(C.memset(payload,ord('x'),len(new)),0)[1] if f0.marker.exists() else 0
  out=Outcome();assert f(f0.v,b'PC.TXT',old,len(old),payload,len(new),f0.internal,f0.jg,None,txn,f0.rv,None,C.byref(out))==OK and f0.target.read_bytes()==new;f0.close()
  print('PASS 14 durable replacement/observer groups; no media mutation before retained intent')
if __name__=='__main__':main()
