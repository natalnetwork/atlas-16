#!/usr/bin/env python3
"""Source-bound R6 fit only: pixel-local row arithmetic and precise reset paths.

Keep all payload max/min/skew bounds, ROM, pins, PLL and HPS hardware intact.
Independent actual postfit proof/coverage and provider/boot approval required.
"""
import argparse,json,subprocess,tempfile,zipfile
from pathlib import Path
from review_atlas_document45_hid_fit import kit_rows,review,REV,sha
from review_atlas_afsm_fit_evidence import require
ROOT=Path(__file__).resolve().parents[1]
BASE='8fa6cbfe09108c488f1a166210927f91c9ac7cdf302ec7279a88ec775a4f4239'
EVIDENCE='4c7bc9368965e6dd3e37971579d0344b3ca3f44dfaa6e34c163d610816aa8efd'
COVERAGE='d41a83db745e2630509559a0eba9739d762f0b4a17df653cfee3bb01c4a1a25a'
NAME='Atlas16-Document45-HID-Fit-R6'
def package(r5,fit,cov,out):
 require(not out.exists() and not out.is_symlink(),'refuse overwrite')
 require(sha(r5.read_bytes())==BASE and sha(fit.read_bytes())==EVIDENCE and sha(cov.read_bytes())==COVERAGE,'wrong exact R5 kit or evidence')
 r=review(fit,r5)
 require(r['integrity_ok'] and r['fit_success'] and r['negative_timing_count']==5 and not r['fit_candidate'],'unexpected R5 result')
 rows,manifest=kit_rows(r5);rows.pop('SOURCE-SHA256SUMS');sdc=REV+'.sdc'
 old=rows[sdc];mark=b'# Candidate targeted physical CDC constraints for exact Document45 R2.'
 require(old.count(mark)==1,'unexpected original SDC')
 body=(ROOT/'Hardware/experimental/atlas_document45_cdc_r6.tcl').read_bytes()
 rows[sdc]=old.split(mark)[0]+body+b'\natlas_d45_apply $sys_name $pix_name\n'
 pool='rtl/atlas_854_line_pool.sv'
 rows[pool]=(ROOT/'Hardware/experimental/atlas_854_line_pool.sv').read_bytes()
 require(b'logic [2:0] offset_ready;' in rows[pool] and sha(rows[pool])!=manifest[pool],'row capture stage missing')
 rows['build.sh']=rows['build.sh'].replace(b'Atlas16-Document45-HID-Fit-R5-Evidence.tar.gz',b'Atlas16-Document45-HID-Fit-R6-Evidence.tar.gz')
 rows['START-HIER.txt']=(f'ATLAS16 Document45 Fit R6 – Pixel-Zeilenarithmetik und Reset-Grenzen; unabhängige strikte Taktprüfung nach Fit zwingend\nTerminal im separaten Ordner: bash build.sh\nErgebnis: {NAME}-Evidence.tar.gz\nKeine Assembler-/Programmer-Ausführung.\n').encode()
 meta=json.loads(rows['map-review.json']);meta['cdc_r6_candidate']=dict(r5_kit_sha256=BASE,r5_fit_sha256=EVIDENCE,r5_coverage_sha256=COVERAGE,sdc_sha256=sha(rows[sdc]),row_pool_sha256=sha(rows[pool]),control_groups=30,bundle_groups=9,strict_postfit_required=True,physical_access_allowed=False)
 rows['map-review.json']=(json.dumps(meta,sort_keys=True,indent=2)+'\n').encode()
 require({n for n,b in rows.items() if sha(b)!=manifest[n]}=={sdc,pool,'build.sh','START-HIER.txt','map-review.json'},'unexpected R6 change')
 rows['SOURCE-SHA256SUMS']=''.join(f'{sha(b)}  {n}\n' for n,b in sorted(rows.items())).encode()
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted(rows.items()):
   i=zipfile.ZipInfo(NAME+'/'+n,(2027,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
 verified,_=kit_rows(out);require(verified==rows,'R6 archive mismatch')
 with tempfile.TemporaryDirectory() as td:
  with zipfile.ZipFile(out) as z:require(z.testzip() is None,'bad ZIP');z.extractall(td)
  p=Path(td)/NAME;subprocess.run(['python3','verify_source.py'],cwd=p,check=True);subprocess.run(['bash','-n','build.sh'],cwd=p,check=True)
 print('PASS R6 exact R5-bound diagnostic candidate; row arithmetic + reset boundaries',sha(out.read_bytes()))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('r5','fit','coverage','out'):p.add_argument(n,type=Path)
 a=p.parse_args();package(a.r5,a.fit,a.coverage,a.out)
