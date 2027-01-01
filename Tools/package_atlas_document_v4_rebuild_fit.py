#!/usr/bin/env python3
"""One private immutable source kit for a fresh Map -> gated Fit -> STA.
Uses the same verifier as returned R2 evidence, not a bypass for a failed Map.
"""
import argparse,hashlib,inspect,json,zipfile
from pathlib import Path
import review_atlas_document_v4_map as review_mod
from review_atlas_afsm_map_evidence import field,number,FIELDS
from collect_atlas_document_qts_bsp import HANDOFF_FILES
from package_atlas_document_v4_map import NAME as MAP_NAME,NAME_R2,NAME_R3,NAME_R4,NAME_R5,NAME_R6,NAME_R7,NAME_R8,REV,TOP,OUTDIR
from package_atlas_document_v4_fit import NAME as FIT_NAME,RESULT as FIT_RESULT,VERIFY,SCRIPT,build_gate
NAME='Atlas16-Document-v4-Rebuild-Fit-R2';RESULT=NAME+'-Evidence.tar.gz';MAP_RESULT=NAME_R2+'-Evidence.tar.gz'
def standalone_map_verifier(sha):
 header='''#!/usr/bin/env python3
import argparse,hashlib,json,re,tarfile,zipfile,stat
from pathlib import Path,PurePosixPath
'''
 constants={'NAME':MAP_NAME,'NAME_R2':NAME_R2,'NAME_R3':NAME_R3,'NAME_R4':NAME_R4,'NAME_R5':NAME_R5,'NAME_R6':NAME_R6,'NAME_R7':NAME_R7,'NAME_R8':NAME_R8,'REV':REV,'TOP':TOP,'OUTDIR':OUTDIR,'FIELDS':FIELDS,'HANDOFF_FILES':HANDOFF_FILES,'REQ':review_mod.REQ,'OPT':review_mod.OPT,'EXPECTED_KIT_SHA256':sha}
 code=header+''.join(f'{k}={v!r}\n' for k,v in constants.items())
 code+='\n'.join(inspect.getsource(f) for f in (review_mod.require,review_mod.sha,field,number,review_mod.get_evidence,review_mod.manifest,review_mod.kit_data,review_mod.code,review_mod.post_ok,review_mod.retention,review_mod.review,build_gate))
 code+='''
def main():
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('extract','gate'));p.add_argument('kit',type=Path);p.add_argument('target',type=Path);p.add_argument('--archive',type=Path);a=p.parse_args()
 require(a.kit.is_file() and not a.kit.is_symlink() and sha(a.kit.read_bytes())==EXPECTED_KIT_SHA256,'original R2 kit changed')
 if a.mode=='extract':
  require(a.target.is_dir() and not (a.target/NAME_R2).exists() and not (a.target/NAME_R2).is_symlink(),'fresh Map project required')
  kit_data(a.kit)
  with zipfile.ZipFile(a.kit) as z:
   for e in z.infolist():
    n=PurePosixPath(e.filename)
    require(not n.is_absolute() and '..' not in n.parts and n.parts[0]==NAME_R2 and len(n.parts)>1 and not stat.S_ISLNK(e.external_attr>>16),'bad source zip member')
    require(0<e.file_size<8_000_000 and not e.is_dir(),'invalid source kit entry')
    dest=a.target.joinpath(*n.parts);dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open('xb') as f:f.write(z.read(e))
  print('PASS: exact R2 kit extracted into fresh project')
 else:
  require(a.archive is not None,'missing new Map report')
  gate=build_gate(a.archive,a.kit)
  with a.target.open('x') as f:f.write(json.dumps(gate,sort_keys=True,indent=2)+'\\n')
  print('PASS: actual new Map retained complete overlay, CPU, bridge; Fitter allowed')
if __name__=='__main__':main()
'''
 return code
RUN='''#!/usr/bin/env bash
# Fresh source-only Map, then gated Fitter and TimeQuest. No assembler/programmer.
set -euo pipefail
export LC_ALL=C
cd "$(dirname "$0")"
here="$PWD"
if [[ $# != 1 ]];then echo 'Bitte Pfad zum bisherigen Qsys-Ergebnisarchiv angeben.';exit 2;fi
qsys="$(realpath -e -- "$1")" || { echo 'Qsys-Datei/Ordner nicht gefunden.';exit 2; }
for p in @MAP@ map-gate.json gate.log @RESULT@;do
 [[ ! -e "$p" && ! -L "$p" ]] || { echo 'Bitte frisches ZIP-Verzeichnis verwenden: '"$p";exit 2; }
done
python3 rebuild.py extract source-map-r2.zip "$here"
set +e
bash "$here/@MAP@/synth.sh" "$qsys"
mrc=$?
grc=1
frc=1
if [[ "$mrc" == 0 ]];then
 python3 rebuild.py gate source-map-r2.zip map-gate.json --archive "$here/@MAP@/@MAP_RESULT@" 2>&1 | tee gate.log
 grc=${PIPESTATUS[0]}
 if [[ "$grc" == 0 ]];then bash fit.sh "$here/@MAP@";frc=$?;fi
else
 printf 'Map failed: %s\\n' "$mrc" > gate.log
fi
set -e
files=(gate.log)
[[ ! -f "@MAP@/@MAP_RESULT@" ]] || files+=("@MAP@/@MAP_RESULT@")
[[ ! -f "@MAP@/@FIT_RESULT@" ]] || files+=("@MAP@/@FIT_RESULT@")
tar -czf @RESULT@ "${files[@]}"
printf '\\nErgebnis: %s/@RESULT@\\nBitte auch bei Fehlern zurueckschicken. Kein Programmer/Assembler.\\n' "$here"
if [[ "$mrc" != 0 ]];then exit "$mrc";fi
if [[ "$grc" != 0 ]];then exit 3;fi
exit "$frc"
'''.replace('@MAP_RESULT@',MAP_RESULT).replace('@FIT_RESULT@',FIT_RESULT).replace('@MAP@',NAME_R2).replace('@RESULT@',RESULT)
def package(archive,kit,out):
 if out.exists() or out.is_symlink():raise ValueError('refusing overwrite')
 build_gate(archive,kit) # only exact observed R2 sources may be rebuilt
 data=kit.read_bytes();files={'source-map-r2.zip':data,'rebuild.py':standalone_map_verifier(hashlib.sha256(data).hexdigest()).encode(),'verify_local.py':VERIFY.encode(),'fit.sh':SCRIPT.encode(),'run.sh':RUN.encode(),'START-HIER.txt':f'''ATLAS16 – NEUER MAP- UND FITTER-LAUF AUS EINEM PAKET\n\nIn diesem entpackten Ordner:\n  bash run.sh ~/Downloads/Atlas16-Document-Qsys-Evidence.tar.gz\n\nAlternativ der zuvor erzeugte originale Qsys-Quellordner.\nR2 wird frisch ausgepackt, Analysis & Synthesis laeuft, danach nur bei\nverifizierter vollstaendiger ROM/CPU/Bridge Fitter und TimeQuest.\n\nErgebnis im selben Ordner: {RESULT}\nBitte auch bei Fehlern schicken. Kein FPGA-Anschluss oder Programmer.\n'''.encode()}
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
  for n,b in files.items():z.writestr(NAME+'/'+n,b)
 with zipfile.ZipFile(out) as z:
  if z.testzip() is not None:raise ValueError('corrupt rebuild kit')
 print('PASS combined exact R2 rebuild kit',out.name,out.stat().st_size,hashlib.sha256(out.read_bytes()).hexdigest())
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('map_archive',type=Path);p.add_argument('map_kit',type=Path);p.add_argument('out',type=Path);a=p.parse_args();package(a.map_archive,a.map_kit,a.out)
