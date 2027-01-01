#!/usr/bin/env python3
"""Apply a locally demonstrated Quartus Standard CDC clock query, no RTL changes."""
import argparse,json,subprocess,tempfile,zipfile
from pathlib import Path
from review_atlas_document45_hid_fit import kit_rows,returned_rows,review,REV,sha
from review_atlas_afsm_fit_evidence import require
ROOT=Path(__file__).resolve().parents[1]
BASE='1a1dec00c1d3a218bfb348df7f7348fc7cbddfddca1a7e44905410b12e73fb63'
EVIDENCE='1f1a254b3da4f785bbe04456740f5692b528a8d0dbeb8cb3585d4d17acc1a94c'
NAME='Atlas16-Document45-HID-Fit-R4'
def package(r3,failed,out):
 require(not out.exists() and not out.is_symlink(),'refuse overwrite')
 require(sha(r3.read_bytes())==BASE and sha(failed.read_bytes())==EVIDENCE,'wrong R3 kit/evidence')
 r=review(failed,r3)
 require(r['map_success'] and r['integrity_ok'] and r['structural_retention_ok'] and r['fit_exit_code']==3 and r['fit_errors']==2,'unexpected R3 failure')
 log=returned_rows(failed)['fit.log'].decode()
 require('332000' in log and 'get_clocks' in log and '-of_objects' in log,'not the demonstrated SDC failure')
 rows,manifest=kit_rows(r3);rows.pop('SOURCE-SHA256SUMS');sdc=REV+'.sdc'
 old=rows[sdc];mark=b'# Candidate targeted physical CDC constraints for exact Document45 R2.'
 require(old.count(mark)==1 and b'get_clocks -of_objects $reg' in old,'unexpected original candidate')
 body=(ROOT/'Hardware/experimental/atlas_document45_cdc_candidate.tcl').read_bytes()
 require(b'get_register_info -clock_edges' in body and b'get_node_info -synch_edges' in body and b'dict get $atlas_d45_clock_targets' in body,'clock traversal missing')
 rows[sdc]=old.split(mark)[0]+body+b'\natlas_d45_apply $sys_name $pix_name\n'
 rows['build.sh']=rows['build.sh'].replace(b'Atlas16-Document45-HID-Fit-R3-Evidence.tar.gz',b'Atlas16-Document45-HID-Fit-R4-Evidence.tar.gz')
 rows['START-HIER.txt']=(f'ATLAS16 Document45 Fit R4 – Quartus 25.1 Taktabfrage\nTerminal im separaten Ordner: bash build.sh\nErgebnis: {NAME}-Evidence.tar.gz\nKeine Assembler-/Programmer-Ausführung.\n').encode()
 meta=json.loads(rows['map-review.json']);meta['cdc_r4_candidate']=dict(r3_kit_sha256=BASE,r3_failed_fit_sha256=EVIDENCE,sdc_sha256=sha(rows[sdc]),physical_access_allowed=False)
 rows['map-review.json']=(json.dumps(meta,sort_keys=True,indent=2)+'\n').encode()
 require({n for n,b in rows.items() if sha(b)!=manifest[n]}=={sdc,'build.sh','START-HIER.txt','map-review.json'},'unexpected R4 change')
 rows['SOURCE-SHA256SUMS']=''.join(f'{sha(b)}  {n}\n' for n,b in sorted(rows.items())).encode()
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted(rows.items()):
   i=zipfile.ZipInfo(NAME+'/'+n,(2027,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
 verified,_=kit_rows(out);require(verified==rows,'R4 archive mismatch')
 with tempfile.TemporaryDirectory() as td:
  with zipfile.ZipFile(out) as z:require(z.testzip() is None,'bad ZIP');z.extractall(td)
  p=Path(td)/NAME;subprocess.run(['python3','verify_source.py'],cwd=p,check=True);subprocess.run(['bash','-n','build.sh'],cwd=p,check=True)
 print('PASS R4 SDC-only patch; exact same hardware source/clock/pin/profile',sha(out.read_bytes()))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('r3','failed','out'):p.add_argument(n,type=Path)
 a=p.parse_args();package(a.r3,a.failed,a.out)
