#!/usr/bin/env python3
"""Exact document-v4 R2 Map gate, Fitter and TimeQuest only. No bitstream."""
import argparse,hashlib,json,zipfile
from pathlib import Path
from package_atlas_document_v4_map import NAME_R2,NAME_R3,NAME_R4,NAME_R5,NAME_R6,NAME_R7,NAME_R8,OUTDIR,REV
from review_atlas_document_v4_map import review,get_evidence
from package_atlas_afsm_fit import VERIFY as BASE_VERIFY
NAME='Atlas16-Document-v4-Fit-R2';RESULT=NAME+'-Evidence.tar.gz'
VERIFY=BASE_VERIFY.replace('assert gate["map_success"] is True and gate["physical_access_allowed"] is False','assert gate["map_success"] is True and gate["fit_candidate"] is True and gate["structural_retention_ok"] is True and gate["physical_access_allowed"] is False')
SCRIPT='''#!/usr/bin/env bash
# Fitter and TimeQuest only. No assembler, programming or device access.
set -euo pipefail
export LC_ALL=C
here="$(cd "$(dirname "$0")" && pwd)"
project="${1:-$HOME/Downloads/@MAP@}"
project="$(cd "$project" && pwd)"
qroot="${QUARTUS_ROOTDIR:-$HOME/altera_lite/25.1std/quartus}"
fit="${QUARTUS_FIT:-$qroot/bin/quartus_fit}"
sta="${QUARTUS_STA:-$qroot/bin/quartus_sta}"
[[ -x "$fit" && -x "$sta" ]] || { echo "Quartus Fitter / TimeQuest nicht gefunden";exit 2; }
cd "$project"
for p in @RESULT@ fit.log sta.log fit.exit-code sta.exit-code fit_evidence fit-precheck.log fit-postcheck.log fit-postcheck.exit-code sta-postcheck.log sta-postcheck.exit-code @OUT@/@REV@.fit.summary @OUT@/@REV@.sta.summary; do
  [[ ! -e "$p" && ! -L "$p" ]] || { echo "Vorhandenes Ergebnis nicht ueberschreiben: $p";exit 2; }
done
python3 "$here/verify_local.py" "$project" | tee fit-precheck.log
set +e
"$fit" --read_settings_files=on --write_settings_files=off @REV@ -c @REV@ 2>&1 | tee fit.log
frc=${PIPESTATUS[0]}
printf '%s\\n' "$frc" > fit.exit-code
python3 "$here/verify_local.py" "$project" > fit-postcheck.log 2>&1
fcheck=$?
printf '%s\\n' "$fcheck" > fit-postcheck.exit-code
src=0
scheck=0
if [[ "$frc" == 0 && "$fcheck" == 0 ]];then
  "$sta" @REV@ -c @REV@ 2>&1 | tee sta.log
  src=${PIPESTATUS[0]}
  printf '%s\\n' "$src" > sta.exit-code
  python3 "$here/verify_local.py" "$project" > sta-postcheck.log 2>&1
  scheck=$?
  printf '%s\\n' "$scheck" > sta-postcheck.exit-code
else
  printf 'not-run\\n' > sta.exit-code
  printf 'TimeQuest not run because Fitter or integrity check failed.\\n' > sta.log
  printf 'not-run\\n' > sta-postcheck.exit-code
  printf 'Not run.\\n' > sta-postcheck.log
fi
set -e
mkdir fit_evidence
cp fit.log fit.exit-code sta.log sta.exit-code fit-precheck.log fit-postcheck.log fit-postcheck.exit-code sta-postcheck.log sta-postcheck.exit-code SOURCE-SHA256SUMS QSYS-SHA256SUMS "$here/map-gate.json" fit_evidence/
for f in @REV@.map.summary @REV@.map.rpt @REV@.fit.summary @REV@.fit.rpt @REV@.sta.summary @REV@.sta.rpt @REV@.pin hps_sdram_p0_summary.csv; do
  if [[ -f "@OUT@/$f" && ! -L "@OUT@/$f" ]];then cp -- "@OUT@/$f" fit_evidence/; fi
done
tar -C fit_evidence -czf @RESULT@ .
printf '\\nFitter Exit-Code: %s, TimeQuest Exit-Code: %s\\nErgebnis: %s/@RESULT@\\nBitte auch bei Fehlern zurueckschicken. Kein Assembler oder Programmer gestartet.\\n' "$frc" "$(cat sta.exit-code)" "$PWD"
if [[ "$fcheck" != 0 || "$scheck" != 0 ]];then exit 3;fi
if [[ "$frc" != 0 ]];then exit "$frc";fi
exit "$src"
'''.replace('@MAP@',NAME_R2).replace('@RESULT@',RESULT).replace('@OUT@',OUTDIR).replace('@REV@',REV)
def build_gate(map_archive,map_kit,profile=NAME_R2):
 gate=review(map_archive,map_kit)
 if not gate['fit_candidate'] or gate['physical_access_allowed']:raise ValueError('no retained exact Map; no fit package')
 rows=get_evidence(map_archive);meta=json.loads(rows['map-review.json'])
 if meta.get('kit_name')!=profile:raise ValueError('exact selected Map profile required')
 gate['local_evidence_sha256']={}
 for n,b in rows.items():
  if n.startswith('handoff/'):continue
  rel=OUTDIR+'/'+n if n.startswith(REV+'.') else 'evidence/'+n if n.startswith('post-') else n
  gate['local_evidence_sha256'][rel]=hashlib.sha256(b).hexdigest()
 gate['revision']=REV;gate['map_kit_name']=profile
 return gate
def package(map_archive,map_kit,out,profile=NAME_R2):
 if out.exists() or out.is_symlink():raise ValueError('refusing overwrite')
 gate=build_gate(map_archive,map_kit,profile)
 suffix={NAME_R2:'R2',NAME_R3:'R3',NAME_R4:'R4',NAME_R5:'R5',NAME_R6:'R6',NAME_R7:'R7',NAME_R8:'R8'}.get(profile)
 if suffix is None:raise ValueError('unknown Map profile')
 folder=NAME.replace('R2',suffix)
 files={'map-gate.json':json.dumps(gate,sort_keys=True,indent=2)+'\n','verify_local.py':VERIFY,'fit.sh':SCRIPT.replace('R2',suffix),'START-HIER.txt':f'''ATLAS16 DOCUMENT v4 – FITTER UND TIMEQUEST

Nur fuer den erfolgreich analysierten und unveraenderten R2-Map-Ordner.
Im entpackten Verzeichnis ausfuehren:

  bash fit.sh ~/Downloads/{NAME_R2}

Das Skript prueft Quellen, Qsys-Dateien, originale Map-Berichte und
nach jedem Werkzeug die Integritaet. Kein Assembler, keine Programmierung.
Der FPGA muss nicht angeschlossen sein. Ergebnis entsteht im Map-Ordner:

  {RESULT}

Bitte auch bei Fehlern zurueckschicken. Kein Hardware-/Boot-Nachweis.
'''}
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
  for n,s in files.items():z.writestr(folder+'/'+n,s)
 with zipfile.ZipFile(out) as z:
  if z.testzip() is not None:raise ValueError('corrupt fit kit')
  for n,s in files.items():assert z.read(folder+'/'+n)==s.encode()
 print('PASS gated exact document v4 R2 fit kit',out.name,out.stat().st_size,hashlib.sha256(out.read_bytes()).hexdigest())
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('map_archive',type=Path);p.add_argument('map_kit',type=Path);p.add_argument('out',type=Path);a=p.parse_args();package(a.map_archive,a.map_kit,a.out)
