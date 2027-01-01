"""Distinct immutable no-replace creation record, never an empty-old replacement."""
import argparse,ctypes as C,errno,hashlib,os,subprocess,tempfile
from pathlib import Path
from test_atlas_vfat_intent import ROOT,Intent,record,MARKER,OK,EXISTS,INVALID,CORRUPT,MISMATCH,UNCERTAIN,GUARD,P
class Identity(C.Structure):_fields_=[('size',C.c_uint32),('digest',C.c_uint8*32)]
class NewIntent(C.Structure):_fields_=[('transaction',C.c_uint8*16),('volume_receipt',C.c_uint8*32),('name',C.c_char*13),('new_content',Identity)]
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'Software/tools/atlas_vfat_intent.c');a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);base=ROOT/'Software/tools';so=d/'a.so';subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC','-I'+str(base),str(a.source),'-lcrypto','-o',str(so)],check=True)
  l=C.CDLL(str(so));write=getattr(l,'atlas_vfat_new_intent_create_guarded',None);read=getattr(l,'atlas_vfat_new_intent_read_guarded',None);assert write and read,'missing distinct new-file intent record'
  write.argtypes=[C.c_int,GUARD,P,C.POINTER(NewIntent)];write.restype=C.c_int;read.argtypes=[C.c_int,GUARD,P,P,P,C.POINTER(NewIntent)];read.restype=C.c_int
  oldwrite=l.atlas_vfat_intent_create_guarded;oldwrite.argtypes=[C.c_int,GUARD,P,C.POINTER(Intent)];oldwrite.restype=C.c_int
  oldread=l.atlas_vfat_intent_read_guarded;oldread.argtypes=[C.c_int,GUARD,P,P,P,C.POINTER(Intent)];oldread.restype=C.c_int
  txn=bytes(range(1,17));volume=bytes(range(1,33));payload=b'new file';dig=hashlib.sha256(payload).digest()
  def make(data=payload):
   i=NewIntent();i.transaction[:]=txn;i.volume_receipt[:]=volume;i.name=b'PC.TXT';i.new_content.size=len(data);i.new_content.digest[:]=hashlib.sha256(data).digest();return i
  class F:
   def __init__(self,n):
    self.root=d/n;self.root.mkdir(mode=0o700);self.marker=self.root/MARKER;self.fd=os.open(self.root,os.O_RDONLY|os.O_DIRECTORY);self.trigger=None
    @GUARD
    def g(_,fd):
     st=os.fstat(fd);p=self.root.stat();return (self.trigger() if self.trigger else 0) if (st.st_dev,st.st_ino)==(p.st_dev,p.st_ino) else errno.ESTALE
    self.g=g
   def w(self,i):return write(self.fd,self.g,None,C.byref(i))
   def r(self,t=txn,v=volume):
    out=NewIntent();C.memset(C.byref(out),0xff,C.sizeof(out));z=read(self.fd,self.g,None,t,v,C.byref(out));return z,out
   def close(self):os.close(self.fd)
  f=F('success');assert f.w(make())==OK;raw=f.marker.read_bytes();assert len(raw)==184 and raw[:8]==b'ATVFI2\0\0' and raw[69:105]==bytes(36) and raw[109:141]==dig and raw[152:]==hashlib.sha256(raw[:152]).digest()
  z,i=f.r();assert z==OK and i.name==b'PC.TXT' and i.new_content.size==len(payload) and bytes(i.new_content.digest)==dig
  q=Intent();assert oldread(f.fd,f.g,None,txn,volume,C.byref(q))==CORRUPT and bytes(q)==bytes(C.sizeof(q))
  assert f.w(make(b'other'))==EXISTS and f.marker.read_bytes()==raw
  z,i=f.r(t=b'0'*16);assert z==MISMATCH and bytes(i)==bytes(C.sizeof(i));f.close()
  f=F('empty');assert f.w(make(b''))==OK and f.r()[0]==OK;f.close()
  f=F('legacy');i=record();assert oldwrite(f.fd,f.g,None,C.byref(i))==OK;assert f.r()[0]==CORRUPT;f.close()
  for n,off in [('old-field',69),('old-digest',73),('reserved',141),('type',5)]:
   f=F(n);assert f.w(make())==OK;raw=bytearray(f.marker.read_bytes());raw[off]^=1;raw[152:]=hashlib.sha256(raw[:152]).digest();f.marker.write_bytes(raw);z,i=f.r();assert z==CORRUPT and bytes(i)==bytes(C.sizeof(i));f.close()
  f=F('uncertain');f.trigger=lambda:errno.ESTALE if f.marker.exists() else 0;assert f.w(make())==UNCERTAIN and f.marker.exists();f.close()
  f=F('bad-name');i=make();i.name=b'ATLASNEW.TMP';assert f.w(i)==INVALID and not f.marker.exists();f.close()
  print('PASS 9 distinct new-file intent groups, type separation and ambiguous persistence')
if __name__=='__main__':main()
