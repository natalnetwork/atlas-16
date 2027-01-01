#!/usr/bin/env python3
"""Compile a *disabled*, exact QMR3 resource-description candidate.
No physical provider registration, MMIO access, bridge action, or boot image.
"""
import argparse,hashlib,json,struct,subprocess
from pathlib import Path
from review_atlas_document45_hid_fit import kit_rows
from review_atlas_afsm_fit_evidence import require
from prepare_atlas_protected_dtb import fdt_tree,words,string
BASE_SHA='f491f2189c211de3af58f8c24a3e7361d1f042648fea5cca90d78b8d2bbac3e3'
PP_SHA='ead4d859787b26df75c5f5e995d94567940336ff0ed5eb40e248a7fff5ce1224'
KIT_SHA='885a5add266fc56a5ccaae1de7fc9d0a85ecc295ec670cbb82afe00c6f641203'
R8_KIT_SHA='d5058df661c15362d35b61c61390988de0cb6791a8a1d1bb2da674398c445c81'
QMR_SHA='f2cf934da68678cc4a288dd62d036e274f99e86538defa7a53c00e6ea535272c'
OWNER='/atlas16-kio@ff240000'
COMPAT='natalnetwork,atlas16-kio-candidate'
NAMES=('atb2','afsm','afsb','afge','adw1')
def sha(data):return hashlib.sha256(data).hexdigest()
def read_qmr3(kit):
 require(sha(kit.read_bytes()) in (KIT_SHA,R8_KIT_SHA),'not exact issued R7/R8 fit-only source')
 rows,_=kit_rows(kit);q=rows['qmr3.bin']
 require(len(q)==160 and q[:8]==b'QMR3\x03\x05\x05\0' and sha(q)==QMR_SHA,'QMR3 identity')
 base,span=struct.unpack_from('<II',q,8);require((base,span)==(0xff200000,0x200000),'QMR3 CPU aperture')
 windows=[]
 for i,name in enumerate(NAMES):
  port,off,addr,size=struct.unpack_from('<IIII',q,16+16*i)
  require(port==i+1 and addr==base+off and size>0 and off+size<=span and off%size==0 and size%4==0,'invalid exact resource window')
  for prev in windows:require(addr+size<=prev['base'] or prev['base']+prev['size']<=addr,'overlapping window')
  windows.append(dict(name=name,base=addr,size=size))
 require(windows[0]['base']==0xff240000,'unexpected initial unit address')
 return dict(sha=QMR_SHA,windows=windows)
def expected_props(q):
 return {'compatible':string(COMPAT),'status':string('disabled'),
         'reg':words(*(v for w in q['windows'] for v in (w['base'],w['size']))),
         'reg-names':b''.join(string(n) for n in NAMES),
         'memory-region':words(0x100),'atlas16,qmr3-sha256':bytes.fromhex(q['sha'])}
def verify(base,actual,q):
 require(base['/']['#address-cells']==words(1) and base['/']['#size-cells']==words(1),'unexpected root cell geometry')
 require(base['/reserved-memory/atlas16@30000000']['reg']==words(0x30000000,0x08000000) and base['/atlas16-ddr-owner']['status']==string('disabled'),'wrong protected DT baseline')
 require(OWNER not in base and set(actual)==set(base)|{OWNER},'unexpected DT nodes')
 require(actual[OWNER]==expected_props(q),'provider descriptors not exact disabled QMR3')
 require(all(actual[n]==v for n,v in base.items()),'existing DT node changed')
 return dict(status='disabled_qmr3_resource_candidate_only',qmr3_sha256=q['sha'],node=OWNER,windows=q['windows'],provider_qualified=False,physical_access_allowed=False,boot_qualified=False)
def compile_candidate(base,pp,kit,out,dtc,fdtget):
 require(sha(base.read_bytes())==BASE_SHA and sha(pp.read_bytes())==PP_SHA,'wrong pinned protected DT baseline')
 q=read_qmr3(kit)
 require(not out.exists() and not out.is_symlink(),'output exists')
 out.mkdir()
 # Keep the existing reservation, disabled old owner, bridge status and
 # all original pin/peripheral descriptions exactly unchanged.
 reg=' '.join(f'0x{v:08x}' for w in q['windows'] for v in (w['base'],w['size']))
 names=', '.join(f'"{n}"' for n in NAMES)
 dts=pp.read_text()+f'\n/ {{\n    {OWNER[1:]} {{\n        compatible = "{COMPAT}";\n        status = "disabled";\n        reg = <{reg}>;\n        reg-names = {names};\n        memory-region = <0x100>;\n        atlas16,qmr3-sha256 = [{" ".join(q["sha"][i:i+2] for i in range(0,64,2))}];\n    }};\n}};\n'
 src=out/'candidate.dts';src.write_text(dts)
 subprocess.run([dtc,'-I','dts','-O','dtb','-o',str(out/'candidate.dtb'),str(src)],check=True)
 report=verify(fdt_tree(base,fdtget),fdt_tree(out/'candidate.dtb',fdtget),q)
 report.update(base_sha256=BASE_SHA,generated_dtb_sha256=sha((out/'candidate.dtb').read_bytes()))
 (out/'review.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
 print(json.dumps(report,sort_keys=True))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('base','pp','kit','out'):p.add_argument(n,type=Path)
 p.add_argument('--dtc',required=True);p.add_argument('--fdtget',required=True);a=p.parse_args()
 compile_candidate(a.base,a.pp,a.kit,a.out,a.dtc,a.fdtget)
