#!/usr/bin/env python3
"""Fit-only bounded clock-buffer traversal and strict deferred proof gate, no RTL change."""
import argparse,json,subprocess,tempfile,zipfile
from pathlib import Path
from review_atlas_document45_hid_fit import kit_rows,returned_rows,review,REV,sha
from review_atlas_afsm_fit_evidence import require
ROOT=Path(__file__).resolve().parents[1]
BASE='f4376cb9788b415118dd1c69b34720222af96311880511c5f3f6f9fc0e07e7c9'
EVIDENCE='b1218e76648dae272371357dcc42431dbb41ecfe46fc1ac92bdfc172f176e736'
TRACE='89e1d037ca5cbba0d49167b70084502200097c6439f54bc3d80f9ffb8352ff34'
NAME='Atlas16-Document45-HID-Fit-R5'
def package(r4,failed,trace,out):
 require(not out.exists() and not out.is_symlink(),'refuse overwrite')
 require(sha(r4.read_bytes())==BASE and sha(failed.read_bytes())==EVIDENCE and sha(trace.read_bytes())==TRACE,'wrong R4 kit/evidence')
 r=review(failed,r4)
 require(r['map_success'] and r['integrity_ok'] and r['structural_retention_ok'] and r['fit_exit_code']==3 and r['fit_errors']==2,'unexpected R4 failure')
 log=returned_rows(failed)['fit.log'].decode()
 require('332000' in log and 'Document45 CDC unknown clock driver' in log,'not the demonstrated SDC failure')
 rows,manifest=kit_rows(r4);rows.pop('SOURCE-SHA256SUMS');sdc=REV+'.sdc'
 old=rows[sdc];mark=b'# Candidate targeted physical CDC constraints for exact Document45 R2.'
 require(old.count(mark)==1 and b'get_register_info -clock_edges' in old,'unexpected original candidate')
 body=(ROOT/'Hardware/experimental/atlas_document45_cdc_candidate.tcl').read_bytes()
 require(b'get_register_info -clock_edges' in body and b'get_node_info -synch_edges' in body and b'atlas_d45_clock_deferred' in body,'clock traversal missing')
 rows[sdc]=old.split(mark)[0]+body+b'\natlas_d45_apply $sys_name $pix_name\n'
 rows['build.sh']=rows['build.sh'].replace(b'Atlas16-Document45-HID-Fit-R4-Evidence.tar.gz',b'Atlas16-Document45-HID-Fit-R5-Evidence.tar.gz')
 rows['START-HIER.txt']=(f'ATLAS16 Document45 Fit R5 – Quartus 25.1 Taktpuffer; unabhängige strikte Taktprüfung nach Fit zwingend\nTerminal im separaten Ordner: bash build.sh\nErgebnis: {NAME}-Evidence.tar.gz\nKeine Assembler-/Programmer-Ausführung.\n').encode()
 meta=json.loads(rows['map-review.json']);meta['cdc_r5_candidate']=dict(r4_kit_sha256=BASE,r4_failed_fit_sha256=EVIDENCE,sdc_sha256=sha(rows[sdc]),clock_trace_sha256=TRACE,strict_postfit_required=True,physical_access_allowed=False)
 rows['map-review.json']=(json.dumps(meta,sort_keys=True,indent=2)+'\n').encode()
 require({n for n,b in rows.items() if sha(b)!=manifest[n]}=={sdc,'build.sh','START-HIER.txt','map-review.json'},'unexpected R5 change')
 rows['SOURCE-SHA256SUMS']=''.join(f'{sha(b)}  {n}\n' for n,b in sorted(rows.items())).encode()
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted(rows.items()):
   i=zipfile.ZipInfo(NAME+'/'+n,(2027,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
 verified,_=kit_rows(out);require(verified==rows,'R5 archive mismatch')
 with tempfile.TemporaryDirectory() as td:
  with zipfile.ZipFile(out) as z:require(z.testzip() is None,'bad ZIP');z.extractall(td)
  p=Path(td)/NAME;subprocess.run(['python3','verify_source.py'],cwd=p,check=True);subprocess.run(['bash','-n','build.sh'],cwd=p,check=True)
 print('PASS R5 SDC-only patch; exact same hardware source/clock/pin/profile',sha(out.read_bytes()))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('r4','failed','trace','out'):p.add_argument(n,type=Path)
 a=p.parse_args();package(a.r4,a.failed,a.trace,a.out)
