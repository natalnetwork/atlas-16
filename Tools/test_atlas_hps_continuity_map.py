"""Distinct QMR2 v4 profile selection, exact map/CPU aperture, no access."""
import argparse,ctypes as C,hashlib,struct,subprocess,tempfile
from pathlib import Path
from test_atlas_hps_lifetime_map import Resource,HASH,digest
from test_review_document_file_qsys import fixture
from atlas_hps_lifetime_map import build_map,promote_generation
from prepare_file_document_continuity_board import TOP
ROOT=Path(__file__).resolve().parents[1]

def check(prior,d):
 v3=d/'v3';v4=d/'v4';promote_generation(prior,v3);promote_generation(prior,v4,continuity=True)
 old,oldinfo=build_map(v3);raw,info=build_map(v4,continuity=True)
 assert old[:8]==b'QMR1\x01\x05\0\0' and raw[:8]==b'QMR2\x02\x05\x04\0'
 assert len(raw)==160 and raw[8:96]==old[8:96] and raw[96:160]!=old[96:160]
 assert info['profile']=='document-afsm4' and info['schema']=='QMR2' and not info['physical_access_allowed']
 assert info['map_sha256']==hashlib.sha256(raw).hexdigest() and raw[128:160]==hashlib.sha256((v4/(TOP+'.sv')).read_bytes()).digest()
 assert build_map(v4,continuity=True)==(raw,info)
 for root,mode in ((v4,False),(v3,True)):
  try:build_map(root,continuity=mode)
  except ValueError:pass
  else:raise AssertionError('cross-profile source accepted')
 src=ROOT/'Software/driver';lib=d/'map.so';subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-shared','-fPIC','-I',str(src),str(src/'atlas_hps_resource_map.c'),'-o',str(lib)],check=True)
 l=C.CDLL(str(lib));f=l.atlas_kio_map_validate_profile;f.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,HASH,C.c_void_p,C.POINTER(Resource),C.c_size_t,C.POINTER(C.c_uint32)];f.restype=C.c_int
 legacy=l.atlas_kio_map_validate;legacy.argtypes=f.argtypes[:-1];legacy.restype=C.c_int
 rr=(Resource*5)(*[Resource(x['port_id'],x['cpu_base_bytes'],x['span_bytes']) for x in reversed(info['windows'])]);p=C.c_uint32(99)
 for data,version in ((old,3),(raw,4)):
  pin=hashlib.sha256(data).digest();assert f(data,160,pin,digest,None,rr,5,C.byref(p))==0 and p.value==version
  assert (legacy(data,160,pin,digest,None,rr,5)==0)==(version==3)
 # Even a coherently rehashed alteration cannot convert into a third/ambiguous type.
 count=0
 for i in range(8):
  for bit in range(8):
   bad=bytearray(raw);bad[i]^=1<<bit;bad=bytes(bad);p.value=99
   assert f(bad,160,hashlib.sha256(bad).digest(),digest,None,rr,5,C.byref(p))!=0 and p.value==0;count+=1
 p.value=99;assert f(raw,160,hashlib.sha256(old).digest(),digest,None,rr,5,C.byref(p))!=0 and p.value==0
 p.value=99;rr[0].base+=4;assert f(raw,160,hashlib.sha256(raw).digest(),digest,None,rr,5,C.byref(p))!=0 and p.value==0
 print(f'PASS QMR2 distinct v4 map, synthetic or actual generation inventory, {count+4} cross-profile/header/address/pin rejects')
 # V5 is a separately pinned schema/header, same exact five apertures.
 # Synthetic here; it does not authorize or produce actual generated V5 metadata.
 rr[0].base-=4;hid=b'QMR3\x03\x05\x05\0'+raw[8:];p.value=99;assert f(hid,160,hashlib.sha256(hid).digest(),digest,None,rr,5,C.byref(p))==0 and p.value==5
 p.value=99;assert f(hid,160,hashlib.sha256(raw).digest(),digest,None,rr,5,C.byref(p))!=0 and p.value==0
 count=0
 for i in range(8):
  for bit in range(8):
   bad=bytearray(hid);bad[i]^=1<<bit;bad=bytes(bad);p.value=99;assert f(bad,160,hashlib.sha256(bad).digest(),digest,None,rr,5,C.byref(p))!=0 and p.value==0;count+=1
 print('PASS synthetic QMR3 v5 exact aperture and',count+2,'header/pin checks')

def main():
 p=argparse.ArgumentParser();p.add_argument('--actual',type=Path);a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)
  if a.actual:prior=a.actual
  else:prior=d/'v2';fixture(prior,d/'old')
  check(prior,d)
if __name__=='__main__':main()
