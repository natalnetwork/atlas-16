"""Synthetic generated inventory fixture only, no vendor/physical permission."""
import ctypes as C,hashlib,json,shutil,struct,subprocess,tempfile,xml.etree.ElementTree as ET
from pathlib import Path
from test_review_document_file_qsys import fixture
from prepare_file_document_lifetime_board import derive,TOP,MODULE
from prepare_file_document_board import TOP as OLD
from review_full_file_qsys import review
from atlas_hps_lifetime_map import build_map,promote_generation,protected_aperture
ROOT=Path(__file__).resolve().parents[1]
class Resource(C.Structure):_fields_=[('port',C.c_uint32),('base',C.c_uint64),('span',C.c_uint64)]
HASH=C.CFUNCTYPE(C.c_int,C.c_void_p,C.POINTER(C.c_uint8),C.c_size_t,C.POINTER(C.c_uint8))
@HASH
def digest(_,data,n,out):
 h=hashlib.sha256(C.string_at(data,n)).digest();C.memmove(out,h,32);return 0

def kernel_contract(raw,info,d):
 src=ROOT/'Software/driver';lib=d/'map.so'
 subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-shared','-fPIC','-I',str(src),str(src/'atlas_hps_resource_map.c'),'-o',str(lib)],check=True)
 l=C.CDLL(str(lib));f=l.atlas_kio_map_validate;f.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,HASH,C.c_void_p,C.POINTER(Resource),C.c_size_t];f.restype=C.c_int
 rr=(Resource*5)(*[Resource(x['port_id'],x['cpu_base_bytes'],x['span_bytes']) for x in reversed(info['windows'])])
 pin=bytes.fromhex(info['map_sha256']);assert f(raw,len(raw),pin,digest,None,rr,5)==0
 rr[0].base+=4;assert f(raw,len(raw),pin,digest,None,rr,5)!=0
 rr[0].base-=4;assert f(raw,len(raw),b'\x01'*32,digest,None,rr,5)!=0


def main():
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);prior=d/'v2';fixture(prior,d/'old');root=d/'profile';promote_generation(prior,root)
  m=root/(MODULE+'.sopcinfo');v=root/MODULE/'synthesis'/(MODULE+'.v');q=root/MODULE/'synthesis'/(MODULE+'.qip')
  report=review(root,lifetime=True)
  assert report['status']=='full_document_lifetime_generated_inventory_review_only' and not report['physical_access_allowed']
  raw,info=build_map(root)
  assert len(raw)==160 and raw[:8]==b'QMR1\x01\x05\0\0' and info['map_sha256']==hashlib.sha256(raw).hexdigest()
  assert info['physical_access_allowed'] is False and info['authority_proven'] is False
  base,span=struct.unpack_from('<II',raw,8);assert (base,span)==(0xff200000,0x200000)
  expected=[(1,0x40000,0x100),(2,0x40880,0x80),(3,0x40400,0x400),(4,0x40800,0x80),(5,0x40900,0x80)]
  for idx,(port,off,size) in enumerate(expected):
   assert struct.unpack_from('<IIII',raw,16+16*idx)==(port,off,base+off,size)
  assert raw[96:128]==bytes.fromhex(info['inventory_sha256'])
  assert raw[128:160]==hashlib.sha256((root/(TOP+'.sv')).read_bytes()).digest()
  assert build_map(root)==(raw,info)
  kernel_contract(raw,info,d)
  original=m.read_bytes();shell=(root/(TOP+'.sv')).read_bytes();count=0
  def reject(label):
   nonlocal count
   try:build_map(root)
   except (ValueError,OSError) as exc:assert str(exc),label;count+=1
   else:raise AssertionError(label)
  # Coherently shift both CPU map containers AND all their mapped blocks.
  # Previous relative checks alone accept a shifted physical aperture.
  r=ET.fromstring(original)
  for module in ('hps_0_arm_a9_0','hps_0_arm_a9_1'):
   i=r.find(f".//module[@name='{module}']/interface[@name='altera_axi_master']")
   for b in i.findall('memoryBlock'):
    x=b.find('baseAddress');n=int(x.text,0)
    if n>=base and n<base+span:x.text=hex(n-0x200000)
  try:protected_aperture(r)
  except ValueError as exc:assert 'independent Stage A evidence' in str(exc)
  else:raise AssertionError('shifted physical aperture independently accepted')
  m.write_bytes(ET.tostring(r));reject('coherent physical aperture shift');m.write_bytes(original)
  (root/(TOP+'.sv')).write_bytes(shell.replace(b'.DOCUMENT_LIFETIME(1)',b'.DOCUMENT_LIFETIME(0)',1));reject('v2 instead of v3');(root/(TOP+'.sv')).write_bytes(shell)
  (root/(OLD+'.sv')).write_text('mixed sibling shell');reject('ambiguous v2 shell alongside v3');(root/(OLD+'.sv')).unlink()
  # More specific source review: changes to generated map fail even if
  # the selected pins or QIP inventory remains otherwise valid.
  r=ET.fromstring(original);i=r.find(".//module[@name='hps_0_arm_a9_1']/interface[@name='altera_axi_master']")
  a=next(b for b in i.findall('memoryBlock') if b.findtext('name')=='file_adw_window.slave');a.find('span').text='64';m.write_bytes(ET.tostring(r));reject('ADW shortened');m.write_bytes(original)
  stale=q.read_text();q.write_text(stale+'\nsource evil.tcl\n');reject('unreviewed vendor execution');q.write_text(stale)
  assert build_map(root)==(raw,info)
  # The exact Qsys-generation reuse is a separate narrow operation.
  # It copies evidence, not an old board shell or user authorization.
  assert (prior/(OLD+'.sv')).is_file() and not (root/(OLD+'.sv')).exists()
  prior_source=prior/(MODULE+'.qsys');old_bytes=prior_source.read_bytes()
  prior_source.write_bytes(old_bytes+b'\n')
  try:promote_generation(prior,d/'unsafe')
  except (ValueError,OSError):pass
  else:raise AssertionError('changed Qsys source was promoted')
  assert not (d/'unsafe').exists();prior_source.write_bytes(old_bytes)
  old_qip=prior/MODULE/'synthesis'/(MODULE+'.qip');old_bytes=old_qip.read_bytes();old_qip.write_bytes(old_bytes+b'\nsource evil.tcl\n')
  try:promote_generation(prior,d/'unsafe-qip')
  except (ValueError,OSError):pass
  else:raise AssertionError('unsafe QIP was promoted')
  assert not (d/'unsafe-qip').exists();old_qip.write_bytes(old_bytes)
  print('PASS canonical v3 kernel resource map, five windows, five map defects and two generation-reuse defects rejected; synthetic review only')
if __name__=='__main__':main()
