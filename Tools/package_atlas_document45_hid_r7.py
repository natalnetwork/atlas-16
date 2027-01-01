#!/usr/bin/env python3
"""Exact R6 experiment-bound R7 fit-only: pixel tag + precise setup-only reset pin constraints."""
import argparse,json,subprocess,tempfile,zipfile
from pathlib import Path
from review_atlas_document45_hid_fit import kit_rows,review,REV,sha
from review_atlas_afsm_fit_evidence import require
from review_atlas_document45_r6_reset_experiment import review as review_reset_experiment
ROOT=Path(__file__).resolve().parents[1]
BASE='b8339ba53264990e1c430e04905edffd801efad8c03ae4223dd2edd8745a9584'
EVIDENCE='d6d5dec1d84c97ab259b882a7ea8d95aede8e59fde0838a0dd5eef28180a74c5'
EXPERIMENT='1d597ed938699e610003ba94e022c401a69f7d8f1ae48afb40df4b6e15bbe30e'
NAME='Atlas16-Document45-HID-Fit-R7'
def package(r6,fit,probe,out):
 require(not out.exists() and not out.is_symlink(),'refuse overwrite')
 require(sha(r6.read_bytes())==BASE and sha(fit.read_bytes())==EVIDENCE and sha(probe.read_bytes())==EXPERIMENT,'wrong exact R6 kit, evidence or reset experiment')
 review_reset_experiment(probe)
 r=review(fit,r6)
 require(r['integrity_ok'] and r['fit_success'] and r['negative_timing_count']==5 and not r['fit_candidate'],'unexpected R6 result')
 rows,manifest=kit_rows(r6);rows.pop('SOURCE-SHA256SUMS');sdc=REV+'.sdc'
 old=rows[sdc];mark=b'# Candidate targeted physical CDC constraints for exact Document45 R2.'
 require(old.count(mark)==1,'unexpected original SDC')
 body=(ROOT/'Hardware/experimental/atlas_document45_cdc_r7.tcl').read_bytes()
 require(b'set_false_path -setup -from $clk -to $pin' in body and b'get_register_info -asynch_edges' in body and b'saved_data' not in body,'wrong R7 pin scope')
 rows[sdc]=old.split(mark)[0]+body+b'\natlas_d45_apply $sys_name $pix_name\n'
 scan='rtl/atlas_854_scanout.sv'
 rows[scan]=(ROOT/'Hardware/experimental/atlas_854_scanout.sv').read_bytes()
 require(b'expected_word_addr<=look_addr;' in rows[scan] and sha(rows[scan])!=manifest[scan],'missing pixel tag register')
 rows['build.sh']=rows['build.sh'].replace(b'Atlas16-Document45-HID-Fit-R6-Evidence.tar.gz',b'Atlas16-Document45-HID-Fit-R7-Evidence.tar.gz')
 rows['START-HIER.txt']=(f'ATLAS16 Document45 Fit R7 – Pixel-Tag-Register, exakte CLRN-Pins (nur Setup), unveränderte Takte/Bündel\nTerminal im separaten Ordner: bash build.sh\nErgebnis: {NAME}-Evidence.tar.gz\nKeine Assembler-/Programmer-Ausführung; unabhängige strikte Prüfung zwingend.\n').encode()
 meta=json.loads(rows['map-review.json']);meta['cdc_r7_candidate']=dict(r6_kit_sha256=BASE,r6_fit_sha256=EVIDENCE,r6_reset_experiment_sha256=EXPERIMENT,sdc_sha256=sha(rows[sdc]),scanout_sha256=sha(rows[scan]),control_groups=26,reset_pins=4,bundle_groups=9,setup_only=True,strict_postfit_required=True,physical_access_allowed=False)
 rows['map-review.json']=(json.dumps(meta,sort_keys=True,indent=2)+'\n').encode()
 require({n for n,b in rows.items() if sha(b)!=manifest[n]}=={sdc,scan,'build.sh','START-HIER.txt','map-review.json'},'unexpected R7 change')
 rows['SOURCE-SHA256SUMS']=''.join(f'{sha(b)}  {n}\n' for n,b in sorted(rows.items())).encode()
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted(rows.items()):
   i=zipfile.ZipInfo(NAME+'/'+n,(2027,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
 verified,_=kit_rows(out);require(verified==rows,'R7 archive mismatch')
 with tempfile.TemporaryDirectory() as td:
  with zipfile.ZipFile(out) as z:require(z.testzip() is None,'bad ZIP');z.extractall(td)
  p=Path(td)/NAME;subprocess.run(['python3','verify_source.py'],cwd=p,check=True);subprocess.run(['bash','-n','build.sh'],cwd=p,check=True)
 print('PASS R7 R6-experiment-bound candidate; 26 controls, 4 setup-only reset pins, 9 unchanged bundles',sha(out.read_bytes()))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('r6','fit','probe','out'):p.add_argument(n,type=Path)
 a=p.parse_args();package(a.r6,a.fit,a.probe,a.out)
