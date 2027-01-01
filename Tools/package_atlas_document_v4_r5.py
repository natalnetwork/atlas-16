#!/usr/bin/env python3
"""Placement-only R5: verified best R4 logic, seed 3, no timing exceptions."""
import argparse, io, json, zipfile
from pathlib import Path
from package_atlas_document_v4_map import NAME_R2, NAME_R4, NAME_R5, REV
from package_atlas_document_v4_rebuild_fit import NAME as BUILD, standalone_map_verifier, RUN
from package_atlas_document_v4_fit import VERIFY, SCRIPT
from review_atlas_document_v4_rebuild_fit import review
from review_atlas_document_v4_map import require, manifest
from package_atlas_document_v4_r4 import sha, read_kit
NAME=BUILD.replace('R2','R5');MAP_NAME=NAME_R5;RESULT=NAME+'-Evidence.tar.gz'
R4_SHA='1394980ab0ea9280508c3d2bc35324aa08ec0688762012504d9431d2f40be0b0'
def package(r4,evidence,out):
 require(not out.exists() and not out.is_symlink(),'refusing overwrite')
 b=read_kit(r4,R4_SHA);fit=review(evidence,r4,NAME_R4).get('fit',{})
 require(all(fit.get(k) for k in ('fit_success','integrity_ok','timing_reports_available','timing_complete','pins_match')),'not complete exact R4 fit')
 require(fit['placement_seed']==2 and fit['worst_setup_slack_ns']==-0.488 and fit['negative_timing_count']==1,'unexpected observed R4 timing')
 with zipfile.ZipFile(io.BytesIO(b)) as z:base=z.read(BUILD.replace('R2','R4')+'/source-map-r4.zip')
 with zipfile.ZipFile(io.BytesIO(base)) as z:
  names=z.namelist();require(len(names)==len(set(names)) and all(n.startswith(NAME_R4+'/') and '..' not in Path(n).parts for n in names),'bad embedded base names')
  files={n[len(NAME_R4)+1:]:z.read(n) for n in names}
 expected=manifest(files.pop('SOURCE-SHA256SUMS'));require(set(files)==set(expected) and all(sha(v)==expected[n] for n,v in files.items()),'R4 input hash mismatch')
 qsf=files[REV+'.qsf'];old=b'set_global_assignment -name SEED 2\n';require(qsf.endswith(old) and qsf.count(old)==1,'unexpected base placement seed')
 files[REV+'.qsf']=qsf[:-len(old)]+b'set_global_assignment -name SEED 3\n'
 meta=json.loads(files['map-review.json']);require(meta.get('kit_name')==NAME_R4 and meta.get('placement_seed')==2,'not exact R4 Map profile')
 meta.update(kit_name=NAME_R5,placement_seed=3);files['map-review.json']=(json.dumps(meta,sort_keys=True,indent=2)+'\n').encode()
 files['synth.sh']=files['synth.sh'].replace(b'R4',b'R5');files['START-HIER.txt']='ATLAS16 R5 – R4-LOGIK UNVERÄNDERT, NUR FITTER-SEED 3\n'.encode()
 for n,v in files.items():
  if n not in (REV+'.qsf','map-review.json','synth.sh','START-HIER.txt'):require(sha(v)==expected[n],'unexpected source change')
 files['SOURCE-SHA256SUMS']=''.join(f'{sha(v)}  {n}\n' for n,v in sorted(files.items())).encode()
 buf=io.BytesIO()
 with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
  for n,v in sorted(files.items()):z.writestr(NAME_R5+'/'+n,v)
 data=buf.getvalue()
 outer={'source-map-r5.zip':data,'rebuild.py':standalone_map_verifier(sha(data)).replace(NAME_R2,NAME_R5).replace('original R2 kit','original R5 kit').encode(),
        'verify_local.py':VERIFY.encode(),'fit.sh':SCRIPT.replace('R2','R5').encode(),
        'run.sh':RUN.replace('R2','R5').replace('source-map-r2.zip','source-map-r5.zip').encode(),
        'START-HIER.txt':f'''ATLAS16 R5 – R4-LOGIK UNVERÄNDERT, NUR FITTER-SEED 3\n\nAus diesem entpackten Ordner:\n  bash run.sh ~/Downloads/Atlas16-Document-Qsys-Evidence.tar.gz\n\nR4: -0,488 ns bei 100 C, 50 MHz bei -40 C. R5 verwendet exakt R4 RTL,\nnur Initialplatzierung Seed 3, unveränderte SDC, Qsys, Pins und Takte.\nMap -> Retention-Gate -> Fitter -> TimeQuest.\nErgebnis im selben Ordner: {RESULT}\nKein FPGA-Anschluss, Assembler oder Programmer.\n'''.encode()}
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
  for n,v in outer.items():z.writestr(NAME+'/'+n,v)
 with zipfile.ZipFile(out) as z:require(z.testzip() is None,'invalid kit readback')
 print('PASS R5 placement-only kit',out.name,out.stat().st_size,sha(out.read_bytes()))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('r4',type=Path);p.add_argument('evidence',type=Path);p.add_argument('out',type=Path);a=p.parse_args();package(a.r4,a.evidence,a.out)
