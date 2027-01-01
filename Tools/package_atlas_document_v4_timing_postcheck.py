#!/usr/bin/env python3
"""Read-only full postcheck after an exact vendor QSF version metadata append.
Never treat an arbitrary QSF change or failed source check as timing evidence.
"""
import argparse,hashlib,json,tempfile,zipfile
from pathlib import Path
from package_atlas_document_v4_timing import NAME as TIMING
from package_atlas_document_v4_map import NAME_R2,REV
from package_atlas_document_v4_rebuild_fit import NAME as BUILD
from package_atlas_document_v4_handoff_preflight import package as preflight_package,NAME as PREFLIGHT
from review_atlas_document_v4_timing import read_archive
from package_atlas_afsm_cdc_details import reviewed_qsf
NAME='Atlas16-Document-v4-Postcheck-R2';RESULT='Atlas16-Document-v4-Postcheck-R2-Evidence.json';HANDOFF='Atlas16-Document-v4-Handoff-Preflight-R2-Evidence.zip'
QSF=REV+'.qsf'
DRIFT=('source/report changed: '+QSF+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def package(combined,rebuild,mapkit,timingkit,actual,observed,out):
 if out.exists() or out.is_symlink():raise ValueError('refusing overwrite')
 with zipfile.ZipFile(mapkit) as z:original=z.read(NAME_R2+'/'+QSF)
 qsf=reviewed_qsf(original,observed.read_bytes())
 with zipfile.ZipFile(timingkit) as z:raw=z.read(TIMING+'/map-gate.json');verifier=z.read(TIMING+'/verify_local.py').decode()
 rows=read_archive(actual)
 if rows['map-gate.json']!=raw or rows['postcheck.exit-code']!=b'1\n' or rows['postcheck.log']!=DRIFT or rows['timing.exit-code']!=b'0\n':raise ValueError('not the exact known QSF postcheck failure')
 with tempfile.TemporaryDirectory() as td:
  pp=Path(td)/'p.zip';preflight_package(combined,rebuild,mapkit,pp)
  with zipfile.ZipFile(pp) as z:p=json.loads(z.read(PREFLIGHT+'/preflight-gate.json'));preflight=z.read(PREFLIGHT+'/preflight.py')
 gate=json.loads(raw);gate['reviewed_qsf_metadata_append']=qsf;gate['timing_archive_sha256']=sha(actual.read_bytes())
 for n,b in rows.items():gate['local_evidence_sha256']['document_timing_evidence/'+n]=sha(b)
 gate['local_evidence_sha256'][actual.name]=gate['timing_archive_sha256']
 anchor='        seen.add(name);verified(base,name,digest)'
 substitution='''        seen.add(name)
        if manifest=="SOURCE-SHA256SUMS" and name=="@QSF@":
            review=gate["reviewed_qsf_metadata_append"]
            if digest!=review["original"]:raise SystemExit("original QSF manifest differs")
            verified(base,name,review["observed"])
        else:verified(base,name,digest)'''.replace('@QSF@',QSF)
 if verifier.count(anchor)!=1:raise ValueError('unexpected verifier source')
 verifier=verifier.replace(anchor,substitution)
 gate_bytes=(json.dumps(gate,sort_keys=True,indent=2)+'\n').encode();p['pins'][QSF]=qsf['observed'];p['postcheck_gate_sha256']=sha(gate_bytes)
 runner='''#!/usr/bin/env python3
import hashlib,json,subprocess,sys
from pathlib import Path
from preflight import collect
here=Path(__file__).resolve().parent;project=Path(sys.argv[1]).resolve(strict=True)
gate=(here/'map-gate.json').read_bytes();p=json.loads((here/'preflight-gate.json').read_text());result=here/'@RESULT@';handoff=here/'@HANDOFF@'
if result.exists() or handoff.exists():raise SystemExit('Existing output refused: extract a fresh kit')
def check():
 r=subprocess.run([sys.executable,str(here/'verify_local.py'),str(project)],capture_output=True,text=True)
 return {'exit_code':r.returncode,'stdout':r.stdout,'stderr':r.stderr}
first=check();h=None;error=None
if first['exit_code']==0:
 try:h=collect(project,p,handoff)
 except (ValueError,OSError) as exc:error=str(exc)
second=check() if first['exit_code']==0 else None
summary={'gate_sha256':hashlib.sha256(gate).hexdigest(),'first':first,'second':second,'handoff_manifest':h,'handoff_error':error,'physical_access_allowed':False,'boot_qualified':False}
with result.open('x') as f:json.dump(summary,f,indent=2,sort_keys=True);f.write('\\n')
print('Ergebnis:',result)
if h is not None:print('Handoff-Inventar:',handoff)
if first['exit_code'] or second is None or second['exit_code']:raise SystemExit(2)
if error:raise SystemExit(3)
'''.replace('@RESULT@',RESULT).replace('@HANDOFF@',HANDOFF)
 files={'map-gate.json':gate_bytes,'verify_local.py':verifier.encode(),'preflight-gate.json':(json.dumps(p,sort_keys=True,indent=2)+'\n').encode(),'preflight.py':preflight,'check.py':runner.encode(),'START-HIER.txt':f'''ATLAS16 – VOLLSTÄNDIGE NACHPRÜFUNG, KEIN QUARTUS-LAUF\n\nAus diesem Ordner:\n  python3 check.py ~/Downloads/{BUILD}/{NAME_R2}\n\nVorhandene Detailberichte, Quellen und Qsys gegen Original/Metadaten-Append geprüft.\nSende {RESULT} und, falls vorhanden, {HANDOFF} aus diesem Ordner.\n'''.encode()}
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
  for n,b in files.items():z.writestr(NAME+'/'+n,b)
 with zipfile.ZipFile(out) as z:
  if z.testzip() is not None:raise ValueError('bad postcheck zip')
 print(out.name,out.stat().st_size,sha(out.read_bytes()))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('combined','rebuild','mapkit','timingkit','actual','observed','output'):p.add_argument(n,type=Path)
 a=p.parse_args();package(a.combined,a.rebuild,a.mapkit,a.timingkit,a.actual,a.observed,a.output)
