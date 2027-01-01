#!/usr/bin/env python3
"""After actual vendor Qsys + PLL evidence only: source-pinned map/fit/STA kit.
No assembler/programmer, no real device access, no private vendor outputs in repo.
"""
import argparse,hashlib,json,re,struct,subprocess,tempfile,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
from prepare_atlas_document45_hid import generate,kit_rows,TOP
from prepare_atlas_document_clock45 import extract_r8,sha,need
from review_atlas_document_clock45_qsys import inspect as review_qsys,extract,MODULE
from review_atlas_document_clock45_pll import inspect as review_pll
from atlas_hps_lifetime_map import PORTS,MAPS,protected_aperture,iface,map_block,bounds,canon
NAME='Atlas16-Document45-HID-Fit';REV='atlas_document45_hid';OUTPUT='output_files_DOCUMENT45_HID'
CHECK=r'''#!/usr/bin/env python3
# Exact source manifest, except one precisely recognized Quartus QSF metadata line.
import hashlib,re,sys
from pathlib import Path
root=Path(__file__).resolve().parent
rows=[line.split('  ',1) for line in (root/'SOURCE-SHA256SUMS').read_text().splitlines()]
for h,n in rows:
 p=root/n
 assert p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(root),n
 b=p.read_bytes()
 if hashlib.sha256(b).hexdigest()!=h and n=='atlas_document45_hid.qsf':
  # Quartus sometimes appends this one version annotation. Exact old bytes must still match.
  allowed=b'\nset_global_assignment -name LAST_QUARTUS_VERSION "25.1std.0 Lite Edition"'
  if b.endswith(allowed+b'\n'):b=b[:-len(allowed)-1]
  elif b.endswith(allowed):b=b[:-len(allowed)]
 assert hashlib.sha256(b).hexdigest()==h,n
print('PASS exact source manifest (canonical version metadata only)',len(rows))
'''
RETENTION=r'''#!/usr/bin/env python3
# Map-only proof that the real overlay, CPU, and ATB2 registers still exist.
import re,sys,json
from pathlib import Path
p=Path(sys.argv[1]);log=Path(sys.argv[2]).read_text(errors='replace');report=p.read_text(errors='replace')
marks={'|atlas_instruction_overlay:instruction_overlay_candidate.store|':'overlay','|hack_cpu:cpu_inst|':'cpu','|atlas_overlay_register_bridge_v2:bridge|':'bridge'}
rows={}
for line in report.splitlines():
 if not line.startswith(';'):continue
 a=[x.strip() for x in line.split(';')]
 if len(a)<7 or a[1] not in marks:continue
 match=re.fullmatch(r'([0-9,]+)\s*\([0-9,]+\)',a[3]);mem=re.fullmatch(r'[0-9,]+',a[4])
 if not match or not mem:continue
 n=marks[a[1]];assert n not in rows;rows[n]=(int(match[1].replace(',','')),int(a[4].replace(',','')))
ok=not re.search(r'^\s*Critical Warning \((18010|18061)\):',log,re.M) and rows.get('overlay',(0,0))[1]>=90112*16 and rows.get('cpu',(0,0))[0]>0 and rows.get('bridge',(0,0))[0]>0
print(json.dumps({'structural_retention_ok':ok,'entities':rows,'physical_access_allowed':False},sort_keys=True));sys.exit(0 if ok else 1)
'''
RUN=r'''#!/usr/bin/env bash
set -u -o pipefail
export LC_ALL=C
cd "$(dirname -- "$0")" || exit 1
result=Atlas16-Document45-HID-Fit-Evidence.tar.gz
[[ ! -e "$result" && ! -e output_files_DOCUMENT45_HID && ! -e map.log ]] || { echo "Frischen Projektordner verwenden";exit 2; }
Q="${QUARTUS_ROOTDIR:-$HOME/altera_lite/25.1std/quartus}/bin"
python3 verify_source.py || exit 2
"$Q/quartus_map" atlas_document45_hid 2>&1 | tee map.log
m=${PIPESTATUS[0]};printf '%s\n' "$m" > map.exit-code
if [[ "$m" == 0 ]];then
 python3 verify_source.py > post-map-source.log 2>&1
 s=$?;printf '%s\n' "$s" > post-map-source.exit-code
 python3 retention.py output_files_DOCUMENT45_HID/atlas_document45_hid.map.rpt map.log > retention.json 2>&1
 r=$?;printf '%s\n' "$r" > retention.exit-code
 if [[ "$s" == 0 && "$r" == 0 ]];then
  "$Q/quartus_fit" atlas_document45_hid 2>&1 | tee fit.log
  f=${PIPESTATUS[0]};printf '%s\n' "$f" > fit.exit-code
  if [[ "$f" == 0 ]];then
   "$Q/quartus_sta" atlas_document45_hid 2>&1 | tee sta.log
   t=${PIPESTATUS[0]};printf '%s\n' "$t" > sta.exit-code
  fi
 fi
fi
python3 verify_source.py > final-source.log 2>&1
printf '%s\n' "$?" > final-source.exit-code
files=(SOURCE-SHA256SUMS atlas_document45_hid.qsf source-profile.json map-review.json qmr3.bin map.log map.exit-code final-source.log final-source.exit-code)
for n in post-map-source.log post-map-source.exit-code retention.json retention.exit-code fit.log fit.exit-code sta.log sta.exit-code;do [[ ! -f "$n" ]]||files+=("$n");done
for n in output_files_DOCUMENT45_HID/*.rpt output_files_DOCUMENT45_HID/*.summary output_files_DOCUMENT45_HID/*.pin;do [[ ! -f "$n" ]]||files+=("$n");done
tar -czf "$result" "${files[@]}" || exit 3
echo "Ergebnis: $PWD/$result"
echo "Keine Assembler-/Programmer-Ausführung. Keine Freigabe."
'''
def qmr3(meta,review,shell):
 raw=meta.read_bytes();r=ET.fromstring(raw);base,span=protected_aperture(r);payload=bytearray(b'QMR3\x03\x05\x05\0'+struct.pack('<II',base,span));entries=[]
 for port,name,endpoint,off,size in PORTS:
  need(off%size==0 and off+size<=span and size%4==0,'bad window')
  for idx,(module,interface) in enumerate(MAPS):need(bounds(map_block(iface(r,module,interface),endpoint))==(off+(base if idx>=2 else 0),size),'inconsistent generated CPU aperture')
  entries.append(dict(port=port,name=name,offset=off,size=size));payload+=struct.pack('<IIII',port,off,base+off,size)
 payload+=bytes.fromhex(sha(canon(review)))+bytes.fromhex(sha(shell));need(len(payload)==160,'QMR3 extent');return bytes(payload),entries

def patch_qsf(qsf,rtl_names,system_qip,explicit_hdl=None):
 old=qsf.decode();s=old.replace('output_files_DOCUMENT_V4_MAP',OUTPUT).replace('atlas_document_v4_map.sdc',REV+'.sdc')
 need(s!=old and old.count('set_global_assignment -name QIP_FILE ')==1 and old.count('set_global_assignment -name NUM_PARALLEL_PROCESSORS 4')==1,'wrong R8 QSF')
 before=set(re.findall(r'^set_global_assignment -name SYSTEMVERILOG_FILE rtl/(\S+)$',s,re.M));need(before<=rtl_names,'missing original RTL file')
 s+='\nset_global_assignment -name QIP_FILE pll/atlas_text_pixel_pll.qip\nset_global_assignment -name QIP_FILE pll_system/'+system_qip+'\n'
 if explicit_hdl is not None:
  need(explicit_hdl=='atlas_system_pll.v' and system_qip=='atlas_system_pll.qip','unexpected explicit standalone HDL path')
  s+='set_global_assignment -name VERILOG_FILE pll_system/atlas_system_pll.v\n'
 for n in sorted(rtl_names-before):s+='set_global_assignment -name SYSTEMVERILOG_FILE rtl/'+n+'\n'
 for n in ['HDMI_TX_HS','HDMI_TX_VS','HDMI_TX_DE']+[f'HDMI_TX_D[{i}]' for i in range(24)]:s+='set_instance_assignment -name FAST_OUTPUT_REGISTER ON -to '+n+'\n'
 pin=lambda t:[l for l in t.splitlines() if l.startswith('set_location_assignment ') or ' -name IO_STANDARD ' in l or 'HPS_LOCATION' in l]
 need(pin(s)==pin(old),'changed physical pin assignments');return s.encode()

def package(r8,kit,prior,new_qsys,new_pll,out):
 need(not out.exists() and not out.is_symlink(),'refuse overwrite')
 qr=review_qsys(prior,new_qsys);pr=review_pll(new_pll);need(qr['generated_profile_metadata_reviewed'] and pr['system_pll_source_checked'] and not qr['physical_access_allowed'] and not pr['physical_access_allowed'],'bad generated profile')
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);c=d/'candidate';generate(kit,c);q=d/'qsys';extract(new_qsys,q);p=d/'pll';extract(new_pll,p);rows={}
  # Exact source and QIP-reviewed reference inventory. Preserve private generated outputs, not arbitrary archive scripts.
  f=qr['full_inventory'];refs=set(f['referenced_file_sha256'])|{MODULE+'.qsys',MODULE+'.sopcinfo',MODULE+'/synthesis/'+MODULE+'.qip'}
  for n in sorted(refs):
   x=q/n;b=x.read_bytes();need(n not in f['referenced_file_sha256'] or sha(b)==f['referenced_file_sha256'][n],'changed reviewed Qsys member');rows['qsys/'+n]=b
  for x in (q/'ip').rglob('*'):
   if x.is_file():rows['qsys/'+x.relative_to(q).as_posix()]=x.read_bytes()
  for n,h in pr['referenced_file_sha256'].items():b=(p/n).read_bytes();need(sha(b)==h,'changed system PLL file');rows['pll_system/'+n]=b
  for x in c.rglob('*'):
   if x.is_file() and x.relative_to(c).parts[0] in ('rtl','pll'):rows[x.relative_to(c).as_posix()]=x.read_bytes()
  for n in ('atlas_native12x21.hex','source-profile.json'):rows[n]=(c/n).read_bytes()
  rows[REV+'.sdc']=(c/'atlas_document_v4_45.sdc').read_bytes()
  rows[REV+'.qpf']=f'QUARTUS_VERSION = "25.1"\nPROJECT_REVISION = "{REV}"\n'.encode()
  before=extract_r8(r8);rows[REV+'.qsf']=patch_qsf(before['atlas_document_v4_map.qsf'],{Path(n).name for n in rows if n.startswith('rtl/') and n.endswith('.sv')},pr['qip_relative_path'],pr['explicit_hdl_relative_path'])
  rows['qmr3.bin'],windows=qmr3(q/(MODULE+'.sopcinfo'),qr,(c/'rtl'/TOP).read_bytes())
  report=dict(status='fit_only_source_pinned',top=TOP[:-3],revision=REV,physical_access_allowed=False,boot_qualified=False,profile=5,system_mhz=45,pixel_mhz=74.242424,windows=windows,qmr3_sha256=sha(rows['qmr3.bin']),qsys_review=qr,pll_review=pr)
  rows['map-review.json']=(json.dumps(report,indent=2,sort_keys=True)+'\n').encode();rows['verify_source.py']=CHECK.encode();rows['retention.py']=RETENTION.encode();rows['build.sh']=RUN.encode()
  rows['START-HIER.txt']=('ATLAS16 Document45 HID Fit-only\nTerminal in neuem Ordner: bash build.sh\nErgebnis Atlas16-Document45-HID-Fit-Evidence.tar.gz im selben Ordner.\nMap/Retention/Fit/STA, kein Assembler/Programmer. FPGA und SD nicht benötigt.\nQMR3 ist nur Prüfartefakt, keine Hardwarezugriffsfreigabe.\n').encode()
  rows['SOURCE-SHA256SUMS']=''.join(f'{sha(b)}  {n}\n' for n,b in sorted(rows.items())).encode()
  need(not any(n.endswith(('.sof','.rbf','.jic','.pof')) for n in rows),'bitstream not permitted')
  with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
   for n,b in sorted(rows.items()):i=zipfile.ZipInfo(NAME+'/'+n,(2027,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
  with zipfile.ZipFile(out) as z:need(z.testzip() is None and all(z.read(NAME+'/'+n)==b for n,b in rows.items()),'archive mismatch');z.extractall(d)
  root=d/NAME;subprocess.run(['python3','verify_source.py'],cwd=root,check=True);subprocess.run(['bash','-n','build.sh'],cwd=root,check=True)
  print('PASS actual generated evidence gated source-only fit kit',len(rows),sha(out.read_bytes()))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('r8',type=Path);p.add_argument('kit',type=Path);p.add_argument('prior',type=Path);p.add_argument('new_qsys',type=Path);p.add_argument('new_pll',type=Path);p.add_argument('out',type=Path);a=p.parse_args();package(a.r8,a.kit,a.prior,a.new_qsys,a.new_pll,a.out)
