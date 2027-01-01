#!/usr/bin/env python3
"""Source-bound R6 detailed coverage, narrowly normalized QSF metadata only."""
import argparse,json,subprocess,tempfile,zipfile
from pathlib import Path
from review_atlas_document45_hid_fit import REV,TOP,OUTPUT,review,returned_rows,kit_rows,sha
from review_atlas_afsm_fit_evidence import require,native45_clock_profile
from package_atlas_document45_cdc import VERIFY as BASE_VERIFY,RUN as BASE_RUN
from package_atlas_document45_r5_coverage import tcl as r5_tcl
NAME='Atlas16-Document45-HID-Fit-R6-Coverage';RESULT=NAME+'-Evidence.tar.gz'
FIT='Atlas16-Document45-HID-Fit-R6'
BASE='b8339ba53264990e1c430e04905edffd801efad8c03ae4223dd2edd8745a9584'
META=b'\nset_global_assignment -name LAST_QUARTUS_VERSION "25.1std.0 Lite Edition"'
def canonical_qsf_hashes(qsf):
 require(META not in qsf,'unexpected version annotation in original issued QSF')
 return [sha(b) for b in (qsf,qsf+META,qsf+META+b'\n')]
OLD=" if dig.hexdigest()!=h:raise SystemExit('source/report changed: '+n)"
NEW=""" accepted=[h]
 if n=='atlas_document45_hid.qsf':
  accepted=g['qsf_accepted_sha256']
  if len(accepted)!=3 or len(set(accepted))!=3 or h not in accepted:raise SystemExit('invalid QSF identity')
 if dig.hexdigest() not in accepted:raise SystemExit('source/report changed: '+n)"""
assert BASE_VERIFY.count(OLD)==1
VERIFY=BASE_VERIFY.replace(OLD,NEW).replace('PASS exact reviewed sources and Fit evidence','PASS exact reviewed sources and Fit evidence (single canonical QSF annotation only)')
def tcl():
 s=r5_tcl()
 assert s.count('[llength $atlas_d45_cuts]!=28')==1
 return s.replace('[llength $atlas_d45_cuts]!=28','[llength $atlas_d45_cuts]!=30')
def package(ev,kit,out):
 require(not out.exists() and not out.is_symlink() and sha(kit.read_bytes())==BASE,'not exact R6 kit or output exists')
 r=review(ev,kit)
 require(all(r.get(k) is True for k in ('integrity_ok','fit_success','structural_retention_ok','hid_structure_observed','pins_match','clock_periods_match','timing_reports_available','timing_complete')),'no qualified fitted identity')
 rows=returned_rows(ev);original,manifest=kit_rows(kit)
 ok,clocks=native45_clock_profile(rows[OUTPUT+'/'+REV+'.sta.rpt'].decode())
 require(ok,'clock inventory mismatch');files=dict(manifest);files.update({n:sha(b) for n,b in rows.items()})
 accepted=canonical_qsf_hashes(original[REV+'.qsf'])
 require(files[REV+'.qsf'] in accepted,'returned QSF differs outside allowed annotation')
 g=dict(status='exact_r6_coverage_diagnostic_only',top=TOP[:-3],revision=REV,system_clock=clocks[0],pixel_clock=clocks[1],fit_candidate=False,physical_access_allowed=False,source_kit_sha256=sha(kit.read_bytes()),fit_evidence_sha256=sha(ev.read_bytes()),files=files,qsf_accepted_sha256=accepted)
 run=BASE_RUN.replace('Atlas16-Document45-HID-Fit-CDC-Evidence.tar.gz',RESULT).replace('Downloads/Atlas16-Document45-HID-Fit}',f'Downloads/Atlas16-Document45-HID-Fit/{FIT}'+'}').replace('document45_cdc_evidence','document45_r6_coverage_evidence')
 entries={'gate.json':json.dumps(g,sort_keys=True,indent=2)+'\n','verify_local.py':VERIFY,'cdc.tcl':tcl(),'cdc.sh':run,'START-HIER.txt':f'ATLAS16 R6 Detail-Coverage. Vorhandenes Fit-Projekt, kein neuer Build.\nbash cdc.sh ~/Downloads/Atlas16-Document45-HID-Fit/{FIT}\nErgebnis: {RESULT}\nKeine Programmierung.\n'}
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted(entries.items()):z.writestr(NAME+'/'+n,b)
 with zipfile.ZipFile(out) as z:require(z.testzip() is None,'bad coverage kit')
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);(d/'cdc.sh').write_text(run);subprocess.run(['bash','-n',str(d/'cdc.sh')],check=True)
 print('PASS source-bound R6 coverage candidate',sha(out.read_bytes()))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('ev','kit','out'):p.add_argument(n,type=Path)
 a=p.parse_args();package(a.ev,a.kit,a.out)
