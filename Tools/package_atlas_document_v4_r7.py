#!/usr/bin/env python3
"""Placement-only R7: verified best R6 logic, seed 3, no timing exceptions."""
import argparse, io, json, zipfile
from pathlib import Path
from package_atlas_document_v4_map import NAME_R2, NAME_R6, NAME_R7, REV
from package_atlas_document_v4_rebuild_fit import NAME as BUILD, standalone_map_verifier, RUN
from package_atlas_document_v4_fit import VERIFY, SCRIPT
from review_atlas_document_v4_rebuild_fit import review
from review_atlas_document_v4_map import require, manifest
from package_atlas_document_v4_r4 import sha, read_kit
from review_atlas_document_v4_timing import review as timing_review
from review_atlas_document_v4_unconstrained import review as ucp_review
NAME=BUILD.replace('R2','R7');MAP_NAME=NAME_R7;RESULT=NAME+'-Evidence.tar.gz'
R6_SHA='b019de57d0bb0b9f635ddf9949756feb4dd25da9dd9e6d8044d906dca91fe888'
DETAIL_SHA='293207fbe19058c65d3e668d20ac838874490d6d8cd53f085a9da17dc6986a47'
DETAIL_KIT_SHA='6b874563460e0c23556f9366923b72bef6cca793e94647d9fba25e0e40d68681'
def package(r6,evidence,detail,detailkit,out):
 require(not out.exists() and not out.is_symlink(),'refusing overwrite')
 b=read_kit(r6,R6_SHA);fit=review(evidence,r6,NAME_R6).get('fit',{})
 require(all(fit.get(k) for k in ('fit_success','integrity_ok','timing_reports_available','timing_complete','pins_match')),'not complete exact R6 fit')
 require(fit['placement_seed']==2 and fit['worst_setup_slack_ns']==-0.232 and fit['negative_timing_count']==1,'unexpected observed R6 timing')
 require(sha(detail.read_bytes())==DETAIL_SHA and sha(detailkit.read_bytes())==DETAIL_KIT_SHA,'wrong actual R6 targeted evidence')
 tr=timing_review(detail,detailkit);u=ucp_review(detail,detailkit)
 require(tr['integrity_ok'] and tr['reports_complete'] and tr['paths']['sys_setup_slow_hot']['negative_count']==80,'unexpected R6 targeted timing')
 require(u['setup']['input_path_sources']['KEY[0]']==u['hold']['input_path_sources']['KEY[0]']==3,'unexpected R6 raw reset fanout')
 with zipfile.ZipFile(io.BytesIO(b)) as z:base=z.read(BUILD.replace('R2','R6')+'/source-map-r6.zip')
 with zipfile.ZipFile(io.BytesIO(base)) as z:
  names=z.namelist();require(len(names)==len(set(names)) and all(n.startswith(NAME_R6+'/') and '..' not in Path(n).parts for n in names),'bad embedded base names')
  files={n[len(NAME_R6)+1:]:z.read(n) for n in names}
 expected=manifest(files.pop('SOURCE-SHA256SUMS'));require(set(files)==set(expected) and all(sha(v)==expected[n] for n,v in files.items()),'R6 input hash mismatch')
 qsf=files[REV+'.qsf'];old=b'set_global_assignment -name SEED 2\n';require(qsf.endswith(old) and qsf.count(old)==1 and qsf.count(b'set_global_assignment -name NUM_PARALLEL_PROCESSORS 4\n')==1,'unexpected base placement seed or cores')
 files[REV+'.qsf']=qsf[:-len(old)]+b'set_global_assignment -name SEED 3\n'
 meta=json.loads(files['map-review.json']);require(meta.get('kit_name')==NAME_R6 and meta.get('placement_seed')==2 and meta.get('key_reset_qualified') is True,'not exact R6 Map profile')
 meta.update(kit_name=NAME_R7,placement_seed=3);files['map-review.json']=(json.dumps(meta,sort_keys=True,indent=2)+'\n').encode()
 files['synth.sh']=files['synth.sh'].replace(b'R6',b'R7');files['START-HIER.txt']='ATLAS16 R7 – R6-LOGIK UNVERÄNDERT, NUR FITTER-SEED 3\n'.encode()
 for n,v in files.items():
  if n not in (REV+'.qsf','map-review.json','synth.sh','START-HIER.txt'):require(sha(v)==expected[n],'unexpected source change')
 files['SOURCE-SHA256SUMS']=''.join(f'{sha(v)}  {n}\n' for n,v in sorted(files.items())).encode()
 buf=io.BytesIO()
 with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
  for n,v in sorted(files.items()):z.writestr(NAME_R7+'/'+n,v)
 data=buf.getvalue()
 outer={'source-map-r7.zip':data,'rebuild.py':standalone_map_verifier(sha(data)).replace(NAME_R2,NAME_R7).replace('original R2 kit','original R7 kit').encode(),
        'verify_local.py':VERIFY.encode(),'fit.sh':SCRIPT.replace('R2','R7').encode(),
        'run.sh':RUN.replace('R2','R7').replace('source-map-r2.zip','source-map-r7.zip').encode(),
        'START-HIER.txt':f'''ATLAS16 R7 – R6-LOGIK UNVERÄNDERT, NUR FITTER-SEED 3\n\nAus diesem entpackten Ordner:\n  bash run.sh ~/Downloads/Atlas16-Document-Qsys-Evidence.tar.gz\n\nR6: -0,232 ns bei 100 C, 50 MHz bei -40 C; KEY0 nur drei Pfade. R7 verwendet exakt R6 RTL,\nnur Initialplatzierung Seed 3, unveränderte SDC, Qsys, Pins, Takte, 4 CPU-Kerne.\nMap -> Retention-Gate -> Fitter -> TimeQuest.\nErgebnis im selben Ordner: {RESULT}\nKein FPGA-Anschluss, Assembler oder Programmer.\n'''.encode()}
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
  for n,v in outer.items():z.writestr(NAME+'/'+n,v)
 with zipfile.ZipFile(out) as z:require(z.testzip() is None,'invalid kit readback')
 print('PASS R7 placement-only kit',out.name,out.stat().st_size,sha(out.read_bytes()))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('r6',type=Path);p.add_argument('evidence',type=Path);p.add_argument('detail',type=Path);p.add_argument('detailkit',type=Path);p.add_argument('out',type=Path);a=p.parse_args();package(a.r6,a.evidence,a.detail,a.detailkit,a.out)
