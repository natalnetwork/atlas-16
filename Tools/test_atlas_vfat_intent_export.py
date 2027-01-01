"""Exact immutable AtlasFS generation -> durable external replacement intent."""
import argparse,ctypes as C,errno,hashlib,os,tempfile
from pathlib import Path
from test_atlas_file_store import build,load,Store,HOOK
from test_atlas_file_durable import Backend
from test_atlas_file_rpc import ROOT,GenerationStore,build_image,rcp,Rcp,Result,CODE
from test_atlas_vfat_exchange import P,GUARD,Result as XResult,OK,MAX
from test_atlas_vfat_intent import MARKER
from test_atlas_vfat_intent_replace import RECEIPT,Outcome,Observation
class Export(C.Structure):_fields_=[('phase',C.c_int),('source',Result),('destination',Outcome),('length',C.c_uint32),('digest',C.c_uint8*32)]
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'Software/tools/atlas_vfat_intent_export.c');a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);base=ROOT/'Software/tools';lib=d/'a.so'
  sources=[base/n for n in ('atlas_file_mount_witness.c','atlas_vfat_mount.c','atlas_vfat_exchange.c','atlas_vfat_recovery_digest.c','atlas_vfat_intent.c','atlas_vfat_intent_replace.c')]+[a.source]
  build(lib,flags=tuple(str(x) for x in sources if x.exists()));l=load(lib)
  f=getattr(l,'atlas_vfat_intent_export_replace',None);assert f,'AtlasFS exact source + durable replacement API missing'
  assert getattr(l,'atlas_vfat_intent_export_create',None),'AtlasFS exact source + durable creation API missing'
  funcs={
   'atlas_mount_witness_open':([C.c_char_p,C.POINTER(P)],C.c_int),'atlas_mount_witness_dup_fd':([P],C.c_int),'atlas_mount_witness_close':([P],None),
   'atlas_store_open_guarded':([C.c_int,C.c_uint,C.POINTER(C.c_uint16),C.c_size_t,C.POINTER(C.c_uint16),C.c_size_t,HOOK,P,GUARD,P,C.POINTER(P)],C.c_uint16),
   'atlas_vfat_exchange_open_guarded':([C.c_int,GUARD,P,C.POINTER(P)],XResult),'atlas_vfat_exchange_close':([P],None),
   'atlas_vfat_intent_export_replace':([P,C.POINTER(Rcp),C.c_char_p,P,C.c_char_p,P,C.c_size_t,C.c_int,GUARD,P,P,RECEIPT,P,C.POINTER(Export)],C.c_int),
   'atlas_vfat_intent_export_create':([P,C.POINTER(Rcp),C.c_char_p,P,C.c_char_p,C.c_int,GUARD,P,P,RECEIPT,P,C.POINTER(Export)],C.c_int),
   'atlas_vfat_intent_inspect_new_guarded':([C.c_int,GUARD,P,RECEIPT,P,C.c_int,GUARD,P,P,C.POINTER(Observation)],C.c_int),
   'atlas_vfat_intent_inspect_guarded':([C.c_int,GUARD,P,RECEIPT,P,C.c_int,GUARD,P,P,C.POINTER(Observation)],C.c_int)
  }
  for n,(args,typ) in funcs.items():fn=getattr(l,n);fn.argtypes=args;fn.restype=typ
  guard=GUARD(('atlas_mount_witness_guard',l));txn=bytes(range(1,17));volume=bytes(range(1,33));old=b'old external';new=b'original'
  class F:
   def __init__(self,name,blocked=(),existing=True):
    root=d/name;root.mkdir();self.image=GenerationStore.initialize(root/'store',build_image({'A.TXT':new,'BIG.BIN':bytes(range(256))*16384,'EMPTY.BIN':b''}));self.original=self.image.read()
    self.ext=root/'ext';self.ext.mkdir();self.journal=root/'journal';self.journal.mkdir(mode=0o700);self.target=self.ext/'PC.TXT'
    if existing:self.target.write_bytes(old)
    self.marker=self.journal/MARKER;self.extfd=os.open(self.ext,os.O_RDONLY|os.O_DIRECTORY);self.jfd=os.open(self.journal,os.O_RDONLY|os.O_DIRECTORY);self.w=P();self.trigger=None
    assert l.atlas_mount_witness_open(os.fsencode(root/'store'),C.byref(self.w))==0
    fd=l.atlas_mount_witness_dup_fd(self.w);self.b=Store.__new__(Store);self.b.l=l;self.b.s=P();self.b.cb=HOOK();self.b.backend=Backend();br=(C.c_uint16*len(blocked))(*blocked)
    try:assert l.atlas_store_open_guarded(fd,3,br,len(br),None,0,self.b.cb,None,guard,self.w,C.byref(self.b.s))==0
    finally:os.close(fd)
    @GUARD
    def g(_,fd):
     st=os.fstat(fd);s=self.ext.stat();return 0 if (st.st_dev,st.st_ino)==(s.st_dev,s.st_ino) else errno.ESTALE
    @GUARD
    def j(_,fd):
     st=os.fstat(fd);s=self.journal.stat();return (self.trigger() if self.trigger else 0) if (st.st_dev,st.st_ino)==(s.st_dev,s.st_ino) else errno.ESTALE
    @RECEIPT
    def v(_,fd,out):
     if g(None,fd):return errno.ESTALE
     C.memmove(out,volume,32);return 0
    self.g=g;self.j=j;self.v=v;self.x=P();assert l.atlas_vfat_exchange_open_guarded(self.extfd,g,None,C.byref(self.x)).code==OK
   def run(self,name,expected=old,prior=None):
    out=Export();r=l.atlas_vfat_intent_export_replace(self.b.s,C.byref(prior or rcp(self.original.receipt)),name,self.x,b'PC.TXT',expected,len(expected),self.jfd,self.j,None,txn,self.v,None,C.byref(out));assert out.phase==r;assert self.image.read()==self.original;return out
   def run_new(self,name,prior=None):
    out=Export();r=l.atlas_vfat_intent_export_create(self.b.s,C.byref(prior or rcp(self.original.receipt)),name,self.x,b'PC.TXT',self.jfd,self.j,None,txn,self.v,None,C.byref(out));assert out.phase==r and self.image.read()==self.original;return out
   def close(self):l.atlas_vfat_exchange_close(self.x);self.b.close();l.atlas_mount_witness_close(self.w);os.close(self.extfd);os.close(self.jfd)
  for i,name,expected in [('small',b'A.TXT',new),('large',b'BIG.BIN',bytes(range(256))*16384),('empty',b'EMPTY.BIN',b'')]:
   fx=F(i);o=fx.run(name);assert o.phase==0 and o.source.code==0 and o.destination.intent_persisted and o.destination.exchange.code==OK and o.length==len(expected) and bytes(o.digest)==hashlib.sha256(expected).digest() and fx.target.read_bytes()==expected
   report=Observation();assert l.atlas_vfat_intent_inspect_guarded(fx.extfd,fx.g,None,fx.v,None,fx.jfd,fx.j,None,txn,C.byref(report))==OK and report.report.state==5
   fx.close()
  fx=F('missing');o=fx.run(b'NOT.TXT');assert o.phase==1 and not fx.marker.exists() and fx.target.read_bytes()==old;fx.close()
  fx=F('forged');prior=rcp(fx.original.receipt);prior.digest[0]^=1;o=fx.run(b'A.TXT',prior=prior);assert o.phase==1 and o.source.code==CODE['STALE_GENERATION'] and not fx.marker.exists() and fx.target.read_bytes()==old;fx.close()
  fx=F('blocked',blocked=(2,));o=fx.run(b'A.TXT');assert o.phase==1 and o.source.code==CODE['BLOCKED_READ'] and not fx.marker.exists();fx.close()
  fx=F('no-intent');fx.trigger=lambda:errno.ESTALE;o=fx.run(b'A.TXT');assert o.phase==2 and o.source.code==0 and not o.destination.replacement_started and not fx.marker.exists() and fx.target.read_bytes()==old;fx.close()
  fx=F('wrong-old');o=fx.run(b'A.TXT',expected=b'wrong');assert o.phase==2 and o.destination.intent_persisted and o.destination.exchange.code==12 and fx.target.read_bytes()==old;fx.close()
  for case,name,expected in [('new-small',b'A.TXT',new),('new-large',b'BIG.BIN',bytes(range(256))*16384),('new-empty',b'EMPTY.BIN',b'')]:
   fx=F(case,existing=False);o=fx.run_new(name);assert o.phase==0 and o.source.code==0 and o.destination.intent_persisted and o.destination.exchange.code==OK and o.length==len(expected) and bytes(o.digest)==hashlib.sha256(expected).digest() and fx.target.read_bytes()==expected
   report=Observation();assert l.atlas_vfat_intent_inspect_new_guarded(fx.extfd,fx.g,None,fx.v,None,fx.jfd,fx.j,None,txn,C.byref(report))==OK and report.report.state==3;fx.close()
  fx=F('new-existing');o=fx.run_new(b'A.TXT');assert o.phase==2 and o.destination.exchange.code==5 and fx.target.read_bytes()==old;fx.close()
  fx=F('new-bad-source',existing=False);o=fx.run_new(b'NOT.TXT');assert o.phase==1 and not fx.marker.exists() and not fx.target.exists();fx.close()
  fx=F('new-lost',existing=False);fx.trigger=lambda:errno.ESTALE;o=fx.run_new(b'A.TXT');assert o.phase==2 and not o.destination.replacement_started and not fx.target.exists();fx.close()
  print('PASS 6 exact AtlasFS creation export groups')
  print('PASS 8 exact AtlasFS export + durable replacement groups, 4MiB and source/intent failure gates')
if __name__=='__main__':main()
