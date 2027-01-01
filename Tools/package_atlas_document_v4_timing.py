#!/usr/bin/env python3
"""Read-only targeted timing evidence kit after actual complete combined R2 Fit.
No physical operation, constraints edits, recompilation or assembler.
"""
import argparse,hashlib,json,tarfile,tempfile,zipfile
from pathlib import Path,PurePosixPath
from package_atlas_document_v4_map import NAME_R2,OUTDIR,REV
from package_atlas_document_v4_rebuild_fit import NAME as BUILD,NAME_R2,FIT_RESULT
from review_atlas_document_v4_rebuild_fit import review as combined_review,FIT
from review_atlas_document_v4_fit import archive_rows
from package_atlas_document_v4_fit import VERIFY
NAME='Atlas16-Document-v4-Timing-R2';RESULT=NAME+'-Evidence.tar.gz'
TCL=Path(__file__).with_name('atlas_document_v4_timing_paths.tcl').read_text()
SCRIPT='''#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
here="$(cd "$(dirname "$0")" && pwd)"
project="${1:-$HOME/Downloads/@BUILD@/@MAP@}"
project="$(cd "$project" && pwd)"
sta="${QUARTUS_STA:-${QUARTUS_ROOTDIR:-$HOME/altera_lite/25.1std/quartus}/bin/quartus_sta}"
[[ -x "$sta" ]] || { echo "TimeQuest nicht gefunden";exit 2; }
cd "$project"
for p in document_timing_evidence @RESULT@;do
 [[ ! -e "$p" && ! -L "$p" ]] || { echo "Vorhandenes Ergebnis nicht ueberschreiben: $p";exit 2; }
done
python3 "$here/verify_local.py" "$project"
mkdir document_timing_evidence
cp "$here/map-gate.json" document_timing_evidence/
set +e
"$sta" -t "$here/paths.tcl" "$project/document_timing_evidence" 2>&1 | tee document_timing_evidence/timing.log
rc=${PIPESTATUS[0]}
printf '%s\\n' "$rc" > document_timing_evidence/timing.exit-code
python3 "$here/verify_local.py" "$project" > document_timing_evidence/postcheck.log 2>&1
check=$?
printf '%s\\n' "$check" > document_timing_evidence/postcheck.exit-code
set -e
tar -C document_timing_evidence -czf @RESULT@ .
printf '\\nErgebnis: %s/@RESULT@\\nBitte auch bei Fehlern zurueckschicken. Kein Programmer oder Assembler.\\n' "$PWD"
if [[ "$check" != 0 ]];then exit 3;fi
exit "$rc"
'''.replace('@BUILD@',BUILD).replace('@MAP@',NAME_R2).replace('@RESULT@',RESULT)
def package(combined,rebuild_kit,out):
 if out.exists() or out.is_symlink():raise ValueError('refusing overwrite')
 actual=combined_review(combined,rebuild_kit)
 fit=actual.get('fit',{})
 if not fit.get('integrity_ok') or not fit.get('fit_success') or not fit.get('timing_reports_available'):raise ValueError('no complete actual fitted evidence')
 with tempfile.TemporaryDirectory() as td:
  local=Path(td)/'fit.tar.gz'
  with tarfile.open(combined,'r:gz') as t:
   hits=[x for x in t.getmembers() if PurePosixPath(x.name).as_posix()==FIT]
   if len(hits)!=1:raise ValueError('ambiguous nested fit evidence')
   m=hits[0]
   if not m.isfile() or not 0<m.size<=128_000_000:raise ValueError('bad nested fit evidence')
   with t.extractfile(m) as f,local.open('xb') as w:
    for block in iter(lambda:f.read(1024*1024),b''):w.write(block)
  rows=archive_rows(local)
 gate=json.loads(rows['map-gate.json'])
 for n,b in rows.items():
  if n=='map-gate.json':continue
  rel=OUTDIR+'/'+n if n.startswith(REV+'.') or n=='hps_sdram_p0_summary.csv' else n
  gate['local_evidence_sha256'][rel]=hashlib.sha256(b).hexdigest()
 gate['fit_success']=True;gate['timing_reports_available']=True;gate['reviewed_setup_slack_ns']=fit['worst_setup_slack_ns'];gate['physical_access_allowed']=False
 files={'map-gate.json':json.dumps(gate,sort_keys=True,indent=2)+'\n','verify_local.py':VERIFY.replace('assert gate["map_success"] is True','assert gate["fit_success"] is True and gate["timing_reports_available"] is True and gate["map_success"] is True'),
        'paths.tcl':TCL,'timing.sh':SCRIPT,'START-HIER.txt':f'''ATLAS16 DOCUMENT v4 – NUR TIMING-DETAILBERICHTE\n\nAus diesem entpackten Ordner:\n  bash timing.sh ~/Downloads/{BUILD}/{NAME_R2}\n\nNur das unveraenderte, erfolgreich gefittete Projekt verwenden.\nErgebnis im bisherigen Projektordner: {RESULT}\nKeine Neu-Synthese, Fitter, QSF-/SDC-Aenderung oder Programmierung.\n'''}
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
  for n,s in files.items():z.writestr(NAME+'/'+n,s)
 with zipfile.ZipFile(out) as z:
  if z.testzip() is not None:raise ValueError('invalid report kit')
 print(out.name,out.stat().st_size,hashlib.sha256(out.read_bytes()).hexdigest())
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('combined',type=Path);p.add_argument('kit',type=Path);p.add_argument('out',type=Path);a=p.parse_args();package(a.combined,a.kit,a.out)
