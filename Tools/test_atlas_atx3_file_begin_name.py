"""Exhaustive byte-domain audit of actual linked native name predicate."""
import argparse,hashlib,struct,json
from pathlib import Path
from test_atlas_atx3_file_begin import builds,CPU,envelope,check_descriptor
def canonical(name):
 # Independent transliteration of wire format: uppercase ASCII/digits
 # first, punctuation only later, exactly zero suffix.
 name=name.ljust(16,b'\0')
 if not name[0]:return False
 ended=False
 for i,v in enumerate(name):
  if not v:ended=True;continue
  if ended:return False
  if 65<=v<=90 or 48<=v<=57:continue
  if i and v in b'.-_':continue
  return False
 return True
def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--report',type=Path);a=p.parse_args()
 raw,l,b=builds(a.font);rom=struct.unpack('<90112H',raw)
 vectors=[]
 for position in (0,1,2,15):
  for byte in range(256):
   name=bytearray(b'A'*16);name[position]=byte;vectors.append(bytes(name))
 # Every zero-padding boundary and both parities with nonzero suffix.
 for length in range(17):
  vectors.append(b'A'*length)
  if length<15:vectors.append(b'A'*length+b'\0'+b'Z')
 accepted=rejected=retired=0
 for name in vectors:
  data=envelope(name=name);m=CPU(rom,l)
  # Isolated component proof only: seed the already committed stage and
  # its trusted context; end-to-end app/renderer tests are separate.
  for addr,val in ((155,14),(3521,2),(3254,1),(2804,1),(2785,1),(3653,2),(3640,2),(3641,56),
                   (3610,8),(3611,8),(3527,8),(3642,8),(3643,1),(2805,1),(3529,1),(3644,0),(2806,0)):
   m.ram[addr]=val
  m.ram[4992:5248]=struct.unpack('<256H',data.ljust(512,b'\0'))
  s,n=m.execute('DOS2U_PREPARE',('KEY_POLL','DOS2U_TRAP'));retired+=n
  assert s=='KEY_POLL'
  if canonical(name):
   assert m.ram[3654]==1,(name,m.ram[3654]);check_descriptor(m,data);accepted+=1
  else:
   assert m.ram[3654]==2 and m.ram[3616:3640]==[0]*24 and m.ram[3640]==0 and not any(m.ram[4992:5248]),name;rejected+=1
 result=dict(rom_sha=hashlib.sha256(raw).hexdigest(),vectors=len(vectors),accepted=accepted,rejected=rejected,retired=retired)
 print('PASS DOS2u exhaustive filename',result,flush=True)
 if a.report:a.report.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
