#!/usr/bin/env python3
"""Placement-only R4: exact better R2 logic, seed 2, no timing exceptions."""
import argparse, hashlib, io, json, re, tarfile, zipfile
from pathlib import Path
from package_atlas_document_v4_map import NAME_R2, NAME_R3, NAME_R4, REV
from package_atlas_document_v4_rebuild_fit import NAME as BUILD, standalone_map_verifier, RUN
from package_atlas_document_v4_fit import VERIFY, SCRIPT
from review_atlas_document_v4_rebuild_fit import review, require_seed
from review_atlas_document_v4_map import kit_data, require, manifest
NAME=BUILD.replace('R2','R4');MAP_NAME=NAME_R4;RESULT=NAME+'-Evidence.tar.gz'
R2_SHA='121c80cd0640f3591a8fdea77732979bf3a0dc8bd963d886efe1635953215b52'
R3_SHA='25ec683fec5f0449e594da21d25c50aff7f0b8c32a4d046f8c442859ad26cbe5'
def sha(b):return hashlib.sha256(b).hexdigest()
def read_kit(path,want):
 require(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<4_000_000,'invalid source kit')
 b=path.read_bytes();require(sha(b)==want,'not exact delivered source kit');return b

def seed_from_evidence(path,suffix):
 member='Atlas16-Document-v4-Map-'+suffix+'/Atlas16-Document-v4-Fit-'+suffix+'-Evidence.tar.gz'
 with tarfile.open(path,'r:gz') as t:
  rows=[m for m in t if m.name==member];require(len(rows)==1 and rows[0].isfile() and 0<rows[0].size<128_000_000,'no exact nested fit report')
  raw=t.extractfile(rows[0]).read()
 with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as t:
  rows=[m for m in t if m.name in ('./'+REV+'.fit.rpt',REV+'.fit.rpt')];require(len(rows)==1 and rows[0].isfile() and 0<rows[0].size<64_000_000,'missing actual Fitter report')
  return require_seed(t.extractfile(rows[0]).read(),1)
def package(r2,r2e,r3,r3e,out):
 require(not out.exists() and not out.is_symlink(),'refusing overwrite')
 b=read_kit(r2,R2_SHA);read_kit(r3,R3_SHA)
 f2=review(r2e,r2).get('fit',{});f3=review(r3e,r3,NAME_R3).get('fit',{})
 require(all(f.get('fit_success') and f.get('integrity_ok') and f.get('timing_reports_available') and f.get('timing_complete') and f.get('pins_match') for f in (f2,f3)),'not complete exact R2/R3 results')
 require(f2['worst_setup_slack_ns']==-0.692 and f3['worst_setup_slack_ns']==-3.166 and f2['negative_timing_count']==f3['negative_timing_count']==2,'unexpected observed timing pair')
 seed_from_evidence(r2e,'R2');seed_from_evidence(r3e,'R3')
 with zipfile.ZipFile(io.BytesIO(b)) as z:base=z.read(BUILD+'/source-map-r2.zip')
 with zipfile.ZipFile(io.BytesIO(base)) as z:
  names=z.namelist();require(len(names)==len(set(names)) and all(n.startswith(NAME_R2+'/') and '..' not in Path(n).parts for n in names),'bad embedded base names')
  files={n[len(NAME_R2)+1:]:z.read(n) for n in names}
 expected=manifest(files.pop('SOURCE-SHA256SUMS'));require(set(files)==set(expected) and all(sha(v)==expected[n] for n,v in files.items()),'R2 input hash mismatch')
 qsf=files[REV+'.qsf'];require(qsf.endswith(b'\n') and not re.search(rb'(?im)^\s*set_global_assignment\s+-name\s+SEED\b',qsf),'unexpected base seed assignment')
 files[REV+'.qsf']=qsf+b'set_global_assignment -name SEED 2\n'
 meta=json.loads(files['map-review.json']);require(meta.get('kit_name')==NAME_R2,'not exact R2 Map profile')
 meta.update(kit_name=NAME_R4,placement_seed=2)
 files['map-review.json']=(json.dumps(meta,sort_keys=True,indent=2)+'\n').encode()
 files['synth.sh']=files['synth.sh'].replace(b'R2',b'R4')
 files['START-HIER.txt']='ATLAS16 R4 – R2 LOGIK UNVERÄNDERT, NUR FITTER-SEED 2\n'.encode()
 for n,v in files.items():
  if n not in (REV+'.qsf','map-review.json','synth.sh','START-HIER.txt'):require(sha(v)==expected[n],'unexpected source change')
 files['SOURCE-SHA256SUMS']=''.join(f'{sha(v)}  {n}\n' for n,v in sorted(files.items())).encode()
 buf=io.BytesIO()
 with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
  for n,v in sorted(files.items()):z.writestr(NAME_R4+'/'+n,v)
 data=buf.getvalue()
 outer={'source-map-r4.zip':data,'rebuild.py':standalone_map_verifier(sha(data)).replace(NAME_R2,NAME_R4).replace('original R2 kit','original R4 kit').encode(),
        'verify_local.py':VERIFY.encode(),'fit.sh':SCRIPT.replace('R2','R4').encode(),
        'run.sh':RUN.replace('R2','R4').replace('source-map-r2.zip','source-map-r4.zip').encode(),
        'START-HIER.txt':f'''ATLAS16 R4 – BESSERE R2-LOGIK, NUR FITTER-SEED 2\n\nAus diesem entpackten Ordner:\n  bash run.sh ~/Downloads/Atlas16-Document-Qsys-Evidence.tar.gz\n\nR2: -0,692 ns; R3: -3,166 ns. R4 verwendet wieder exakt R2 RTL mit\nveränderter Initialplatzierung, unveränderte SDC, Qsys, Pins und Takte.\nMap -> Retention-Gate -> Fitter -> TimeQuest.\nErgebnis im selben Ordner: {RESULT}\nKein FPGA-Anschluss, Assembler oder Programmer.\n'''.encode()}
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
  for n,v in outer.items():z.writestr(NAME+'/'+n,v)
 with zipfile.ZipFile(out) as z:require(z.testzip() is None,'invalid kit readback')
 print('PASS R4 placement-only kit',out.name,out.stat().st_size,sha(out.read_bytes()))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('r2','r2e','r3','r3e','out'):p.add_argument(n,type=Path)
 a=p.parse_args();package(a.r2,a.r2e,a.r3,a.r3e,a.out)
