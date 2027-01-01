#!/usr/bin/env python3
"""Repair only the exact 52 illegal Quartus chain-length aliases from R2."""
import argparse,json,re,zipfile,tempfile,subprocess
from pathlib import Path
from review_atlas_document45_hid_fit import kit_rows,returned_rows,review,REV,sha
from review_atlas_afsm_fit_evidence import require
BASE='7dc298f10d0552effee8c033690a8a7c30784371c8e6b69ab62cd49ab411caf8'
EVIDENCE='43afa47253735f2cf181bc5185ec22aa9f5da7f6a2d985fd7d6b93c3162c0530'
NAME='Atlas16-Document45-HID-Fit-R3'
def package(r2,failed,out):
 require(not out.exists() and not out.is_symlink(),'refuse overwrite')
 require(sha(r2.read_bytes())==BASE and sha(failed.read_bytes())==EVIDENCE,'wrong R2 kit/evidence')
 r=review(failed,r2);require(r['map_exit_code']==3 and r['integrity_ok'] and not r['map_success'],'wrong failed Map')
 ev=returned_rows(failed)
 log=ev['map.log'].decode()
 require(len(re.findall(r'^Error \(125036\): Assignment value ON for assignment SYNCHRONIZATION_REGISTER_CHAIN_LENGTH is illegal',log,re.M))==52,'unexpected Quartus rejection')
 rows,manifest=kit_rows(r2);rows.pop('SOURCE-SHA256SUMS');qname=REV+'.qsf'
 old=rows[qname].decode();lines=old.splitlines(keepends=True)
 pattern=re.compile(r'^set_instance_assignment -name (ADV_NETLIST_OPT_METASTABLE_REGS|ANALYZE_METASTABILITY) ON -to (\S+)\n$')
 names={};remain=[]
 for l in lines:
  m=pattern.fullmatch(l)
  if m:names.setdefault(m[2],set()).add(m[1])
  else:remain.append(l)
 require(len(names)==52 and all(v=={'ADV_NETLIST_OPT_METASTABLE_REGS','ANALYZE_METASTABILITY'} for v in names.values()),'R2 unexpected aliases')
 first=[]
 for n in sorted(names):
  t=n.split('|')[-1]
  if re.fullmatch(r'(req_sync|ack_sync|overrun_sync|request_sync|pixel_mode_sync|hdmi_ready_sync)\[0\]',t) or re.fullmatch(r'(req1|ack1)\[[01]\]',t) or t=='sync1':first.append(n)
 require(len(first)==26,'unexpected first stage count')
 # These exact assignment names and values passed Quartus 25.1 in
 # the earlier verified AFSM R8 flow. First-stage only, integer length.
 for n in first:
  remain.append(f'set_instance_assignment -name SYNCHRONIZER_IDENTIFICATION "FORCED IF ASYNCHRONOUS" -to {n}\n')
  remain.append(f'set_instance_assignment -name SYNCHRONIZATION_REGISTER_CHAIN_LENGTH 2 -to {n}\n')
 rows[qname]=''.join(remain).encode()
 rows['build.sh']=rows['build.sh'].replace(b'Atlas16-Document45-HID-Fit-R2-Evidence.tar.gz',b'Atlas16-Document45-HID-Fit-R3-Evidence.tar.gz')
 rows['START-HIER.txt']=(f'ATLAS16 Document45 Fit R3 – QSF-Zuweisung korrigiert\nTerminal im separaten Ordner: bash build.sh\nErgebnis: {NAME}-Evidence.tar.gz\nKeine Assembler-/Programmer-Ausführung.\n').encode()
 meta=json.loads(rows['map-review.json']);meta['cdc_r3_candidate']=dict(previous_kit_sha256=BASE,failed_map_sha256=EVIDENCE,synchronizer_assignments=52,first_stage_count=26,qsf_sha256=sha(rows[qname]),physical_access_allowed=False)
 rows['map-review.json']=(json.dumps(meta,sort_keys=True,indent=2)+'\n').encode()
 require({n for n,b in rows.items() if sha(b)!=manifest[n]}=={qname,'build.sh','START-HIER.txt','map-review.json'},'unexpected R3 change')
 rows['SOURCE-SHA256SUMS']=''.join(f'{sha(b)}  {n}\n' for n,b in sorted(rows.items())).encode()
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted(rows.items()):
   i=zipfile.ZipInfo(NAME+'/'+n,(2027,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)
  with zipfile.ZipFile(out) as z:
   require(z.testzip() is None and all(z.read(NAME+'/'+n)==b for n,b in rows.items()),'R3 archive mismatch');z.extractall(d)
  p=d/NAME;subprocess.run(['python3','verify_source.py'],cwd=p,check=True);subprocess.run(['bash','-n','build.sh'],cwd=p,check=True)
 print('PASS R3 QSF-only correction: 26 first-stage synchronizers, integer chain length 2',sha(out.read_bytes()))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('r2','failed','out'):p.add_argument(n,type=Path)
 a=p.parse_args();package(a.r2,a.failed,a.out)
