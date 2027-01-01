#!/usr/bin/env python3
"""Actual DTC candidate and disabled provider mutation review."""
import argparse,copy,ctypes as C,hashlib,struct,subprocess,tempfile
from pathlib import Path
from atlas_qmr3_provider_dtb import compile_candidate,read_qmr3,verify,OWNER
from prepare_atlas_protected_dtb import fdt_tree,string,words
from review_atlas_document45_hid_fit import kit_rows
from atlas_qmr3_provider_dtb import NAMES
ROOT=Path(__file__).resolve().parents[1]
class Resource(C.Structure):_fields_=[('port',C.c_uint32),('base',C.c_uint64),('span',C.c_uint64)]
HASH=C.CFUNCTYPE(C.c_int,C.c_void_p,C.POINTER(C.c_uint8),C.c_size_t,C.POINTER(C.c_uint8))
@HASH
def digest(_,data,n,out):
 C.memmove(out,hashlib.sha256(C.string_at(data,n)).digest(),32);return 0
def check_kernel_contract(actual,kit):
 props=actual[OWNER];names=props['reg-names'].rstrip(b'\0').decode().split('\0')
 vals=struct.unpack('>10I',props['reg'])
 resources=[Resource(NAMES.index(name)+1,vals[i*2],vals[i*2+1]) for i,name in enumerate(names)]
 rows,_=kit_rows(kit);raw=rows['qmr3.bin'];pin=props['atlas16,qmr3-sha256']
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);lib=d/'map.so';src=ROOT/'Software/driver'
  subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-shared','-fPIC','-I',str(src),str(src/'atlas_hps_resource_map.c'),'-o',str(lib)],check=True)
  f=C.CDLL(str(lib)).atlas_kio_map_validate_profile
  f.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,HASH,C.c_void_p,C.POINTER(Resource),C.c_size_t,C.POINTER(C.c_uint32)];f.restype=C.c_int
  a=(Resource*5)(*resources);profile=C.c_uint32()
  assert f(raw,len(raw),pin,digest,None,a,5,C.byref(profile))==0 and profile.value==5
  a[0].base+=4;assert f(raw,len(raw),pin,digest,None,a,5,C.byref(profile))!=0 and profile.value==0
  a[0].base-=4;a[1].span+=4;assert f(raw,len(raw),pin,digest,None,a,5,C.byref(profile))!=0 and profile.value==0
  a[1].span-=4;a[1].port=a[0].port;assert f(raw,len(raw),pin,digest,None,a,5,C.byref(profile))!=0 and profile.value==0
 print('PASS actual compiled DT descriptor bytes through real C QMR3 validator; profile 5, three mutated descriptors refused')
def main(a):
 compile_candidate(a.base,a.pp,a.kit,a.out,a.dtc,a.fdtget)
 q=read_qmr3(a.kit);base=fdt_tree(a.base,a.fdtget);actual=fdt_tree(a.out/'candidate.dtb',a.fdtget)
 assert verify(base,actual,q)['physical_access_allowed'] is False
 check_kernel_contract(actual,a.kit)
 for name,mutate in [
  ('enabled',lambda x:x[OWNER].update(status=string('okay'))),
  ('wrong-range',lambda x:x[OWNER].update(reg=words(0xff200000,0x200000))),
  ('wrong-name',lambda x:x[OWNER].update({'reg-names':string('raw')})),
  ('wrong-pin',lambda x:x[OWNER].update({'atlas16,qmr3-sha256':b'\x01'*32})),
  ('bridge-enable',lambda x:x['/soc/fpga_bridge@ff400000'].update({'bridge-enable':words(1)})),
  ('reservation',lambda x:x['/reserved-memory/atlas16@30000000'].update(reg=words(0,0x1000))),
  ('alternate-owner',lambda x:x['/atlas16-ddr-owner'].update(status=string('okay'))),
  ('extra-resource',lambda x:x[OWNER].update({'interrupts':words(1)})),
  ('missing-reg',lambda x:x[OWNER].pop('reg')),
 ]:
  bad=copy.deepcopy(actual);mutate(bad)
  try:verify(base,bad,q)
  except (ValueError,AssertionError):continue
  raise AssertionError('mutation accepted '+name)
 print('PASS actual DTB exact disabled five-window provider, 9 rejected mutations, no physical access')
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('base','pp','kit','out'):p.add_argument(n,type=Path)
 p.add_argument('--dtc',required=True);p.add_argument('--fdtget',required=True);main(p.parse_args())
