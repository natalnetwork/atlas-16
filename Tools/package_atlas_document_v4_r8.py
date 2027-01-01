#!/usr/bin/env python3
"""R8 source-only: exact R6 with isolated legacy sector write data cone."""
import argparse,io,json,zipfile
from pathlib import Path
from package_atlas_document_v4_map import NAME_R2,NAME_R6,NAME_R7,NAME_R8,REV,TOP
from package_atlas_document_v4_rebuild_fit import NAME as BUILD,standalone_map_verifier,RUN
from package_atlas_document_v4_fit import VERIFY,SCRIPT
from review_atlas_document_v4_rebuild_fit import review
from review_atlas_document_v4_map import require,manifest
from package_atlas_document_v4_r4 import sha,read_kit
from package_atlas_document_v4_r6 import elaborate
from package_atlas_document_v4_r7 import R6_SHA,DETAIL_SHA,DETAIL_KIT_SHA
from review_atlas_document_v4_timing import review as timing_review
from review_atlas_document_v4_unconstrained import review as ucp_review
from prepare_file_document_sector_store import patch_cpu,patch_top,once
NAME=BUILD.replace('R2','R8');MAP_NAME=NAME_R8;RESULT=NAME+'-Evidence.tar.gz'
R7_SHA='c36d3d923d3354f4e26ee79de3a98a11455db76b950506ad151f2b698935b02c'
R7_RESULT_SHA='29e1adff91fb6d08a3eafc79cf99cc6304502226c03963da856b399c54115622'
def package(r6,r6e,r6detail,r6detailkit,r7,r7e,qsys,iv,out):
 require(not out.exists() and not out.is_symlink(),'refusing overwrite')
 base=read_kit(r6,R6_SHA);fit=review(r6e,r6,NAME_R6).get('fit',{})
 require(all(fit.get(k) for k in ('fit_success','integrity_ok','timing_reports_available','timing_complete','pins_match')) and fit.get('placement_seed')==2 and fit.get('worst_setup_slack_ns')==-0.232,'not exact R6 fit')
 require(sha(r6detail.read_bytes())==DETAIL_SHA and sha(r6detailkit.read_bytes())==DETAIL_KIT_SHA,'wrong actual R6 targeted evidence')
 tr=timing_review(r6detail,r6detailkit);u=ucp_review(r6detail,r6detailkit)
 require(tr['integrity_ok'] and tr['reports_complete'] and tr['paths']['sys_setup_slow_hot']['negative_count']==80,'unexpected R6 targeted report')
 require(u['setup']['input_path_sources']['KEY[0]']==u['hold']['input_path_sources']['KEY[0]']==3,'unexpected R6 KEY0 fanout')
 read_kit(r7,R7_SHA);require(sha(r7e.read_bytes())==R7_RESULT_SHA,'not exact returned R7 evidence')
 late=review(r7e,r7,NAME_R7).get('fit',{})
 require(all(late.get(k) for k in ('fit_success','integrity_ok','timing_reports_available','timing_complete','pins_match')) and late.get('placement_seed')==3 and late.get('worst_setup_slack_ns')==-0.605 and late.get('negative_timing_count')==2,'unexpected actual R7 status')
 with zipfile.ZipFile(io.BytesIO(base)) as z:base_map=z.read(BUILD.replace('R2','R6')+'/source-map-r6.zip')
 with zipfile.ZipFile(io.BytesIO(base_map)) as z:
  names=z.namelist();require(len(names)==len(set(names)) and all(n.startswith(NAME_R6+'/') and '..' not in Path(n).parts for n in names),'bad embedded base names')
  files={n[len(NAME_R6)+1:]:z.read(n) for n in names}
 expected=manifest(files.pop('SOURCE-SHA256SUMS'));require(set(files)==set(expected) and all(sha(v)==expected[n] for n,v in files.items()),'R6 input hash mismatch')
 cpu='rtl/hack_cpu.sv';top='rtl/atlas16_top.sv';shell='rtl/'+TOP+'.sv'
 files[cpu]=patch_cpu(files[cpu].decode()).encode()
 files[top]=patch_top(files[top].decode()).encode()
 require(b'FILE_DOCUMENT_READ_PIPELINE' not in files[top],'R3 pipeline must not return')
 old_shell=files[shell]
 files[shell]=once(old_shell.decode(),'.FILE_DOCUMENT_CANDIDATE(1),','.FILE_DOCUMENT_CANDIDATE(1),.FILE_DOCUMENT_SECTOR_STORE(1),').encode()
 collector='collect_atlas_document_qts_bsp.py';old_sha=sha(old_shell).encode()
 require(files[collector].count(old_sha)==1,'unexpected collector source pin')
 files[collector]=files[collector].replace(old_sha,sha(files[shell]).encode(),1)
 meta=json.loads(files['map-review.json']);require(meta.get('kit_name')==NAME_R6 and meta.get('placement_seed')==2 and meta.get('key_reset_qualified') is True,'not R6 profile')
 meta.update(kit_name=NAME_R8,placement_seed=2,sector_store_isolated=True,board_shell_sha256=sha(files[shell]))
 files['map-review.json']=(json.dumps(meta,sort_keys=True,indent=2)+'\n').encode()
 files['synth.sh']=files['synth.sh'].replace(b'R6',b'R8')
 files['START-HIER.txt']='ATLAS16 R8 – SEKTOR-DATENPFAD ISOLIERT; KEINE PROGRAMMIERUNG\n'.encode()
 qsf=files[REV+'.qsf'];require(qsf.endswith(b'set_global_assignment -name SEED 2\n') and qsf.count(b'set_global_assignment -name NUM_PARALLEL_PROCESSORS 4\n')==1,'R6 seed/cores changed')
 allowed={cpu,top,shell,collector,'map-review.json','synth.sh','START-HIER.txt'}
 require({n for n,v in files.items() if sha(v)!=expected[n]}==allowed,'unexpected source delta, missing intentional change')
 # Actual generated declaration stub and complete exact source elaboration.
 elaborate(files,qsys,iv)
 files['SOURCE-SHA256SUMS']=''.join(f'{sha(v)}  {n}\n' for n,v in sorted(files.items())).encode()
 buf=io.BytesIO()
 with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
  for n,v in sorted(files.items()):z.writestr(NAME_R8+'/'+n,v)
 data=buf.getvalue()
 outer={'source-map-r8.zip':data,'rebuild.py':standalone_map_verifier(sha(data)).replace(NAME_R2,NAME_R8).replace('original R2 kit','original R8 kit').encode(),
        'verify_local.py':VERIFY.encode(),'fit.sh':SCRIPT.replace('R2','R8').encode(),
        'run.sh':RUN.replace('R2','R8').replace('source-map-r2.zip','source-map-r8.zip').encode(),
        'START-HIER.txt':f'''ATLAS16 R8 – GEZIELTE RTL-KORREKTUR DES SEKTOR-DATENPFADS

Aus diesem entpackten Ordner:
  bash run.sh ~/Downloads/Atlas16-Document-Qsys-Evidence.tar.gz

Basis R6: -0,232 ns bei 100 C. R7 Seed 3 war schlechter (-0,605 ns).
R8 trennt nur die kombinatorische ALU fuer den Legacy-Sektor-Schreibwert
vom allgemeinen Peripherie-Lesemultiplexer. Alle Schreibfreigaben,
RMW- und Owner-/Widerrufsbedingungen bleiben unveraendert. Keine neuen
Wartegrenzen; R6 Reset, Seed 2, vier CPU-Kerne, SDC, Qsys, Pins und Takte
bleiben genau gleich. Map -> Retention-Gate -> Fitter -> TimeQuest.
Ergebnis im selben Ordner: {RESULT}
Kein FPGA-Anschluss, Assembler oder Programmer.
'''.encode()}
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
  for n,v in outer.items():z.writestr(NAME+'/'+n,v)
 with zipfile.ZipFile(out) as z:require(z.testzip() is None,'invalid kit readback')
 print('PASS R8 exact sector operand candidate',out.name,out.stat().st_size,sha(out.read_bytes()))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for name in ('r6','r6e','r6detail','r6detailkit','r7','r7e','qsys','iv','out'):p.add_argument(name,type=Path)
 a=p.parse_args();package(a.r6,a.r6e,a.r6detail,a.r6detailkit,a.r7,a.r7e,a.qsys,a.iv,a.out)
