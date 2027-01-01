#!/usr/bin/env python3
"""Read-only targeted timing evidence kit after actual complete combined R2 Fit.
No physical operation, constraints edits, recompilation or assembler.
"""
import argparse,hashlib,io,json,tarfile,tempfile,zipfile
from pathlib import Path,PurePosixPath
from package_atlas_document_v4_map import NAME_R2,NAME_R3,NAME_R4,NAME_R5,NAME_R6,NAME_R7,NAME_R8,OUTDIR,REV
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
def package(combined,rebuild_kit,out,profile=NAME_R2):
 if out.exists() or out.is_symlink():raise ValueError('refusing overwrite')
 suffix={NAME_R2:'R2',NAME_R3:'R3',NAME_R4:'R4',NAME_R5:'R5',NAME_R6:'R6',NAME_R7:'R7',NAME_R8:'R8'}.get(profile)
 if suffix is None:raise ValueError('unknown timing profile')
 name=NAME.replace('R2',suffix);result=RESULT.replace('R2',suffix);build=BUILD.replace('R2',suffix)
 actual=combined_review(combined,rebuild_kit,profile)
 fit=actual.get('fit',{})
 if not fit.get('integrity_ok') or not fit.get('fit_success') or not fit.get('timing_reports_available'):raise ValueError('no complete actual fitted evidence')
 with tempfile.TemporaryDirectory() as td:
  local=Path(td)/'fit.tar.gz'
  with tarfile.open(combined,'r:gz') as t:
   hits=[x for x in t.getmembers() if PurePosixPath(x.name).as_posix()==FIT.replace('R2',suffix)]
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
 verifier=VERIFY.replace('assert gate["map_success"] is True','assert gate["fit_success"] is True and gate["timing_reports_available"] is True and gate["map_success"] is True')
 if suffix!='R2':
  # TimeQuest R2 actually appended only this literal version metadata.
  # Bind both allowed byte hashes to the exact returned source manifest;
  # neither an arbitrary QSF edit nor a changed manifest/report passes.
  with zipfile.ZipFile(rebuild_kit) as z:embedded=z.read(build+'/source-map-'+suffix.lower()+'.zip')
  with zipfile.ZipFile(io.BytesIO(embedded)) as z:qsf=z.read(profile+'/'+REV+'.qsf')
  qname=REV+'.qsf';original=hashlib.sha256(qsf).hexdigest()
  from review_atlas_document_v4_map import manifest
  if manifest(rows['SOURCE-SHA256SUMS']).get(qname)!=original:raise ValueError('QSF manifest does not match delivered source')
  observed=hashlib.sha256(qsf+b'\nset_global_assignment -name LAST_QUARTUS_VERSION "25.1std.0 Lite Edition"').hexdigest()
  gate['allowed_qsf_metadata_append']={'original':original,'observed':observed}
  verifier=verifier.replace('def verified(base,name,digest,limit=120_000_000):','def verified(base,name,digest,limit=120_000_000,alternate=None):').replace('if h.hexdigest()!=digest:', 'if h.hexdigest()!=digest and h.hexdigest()!=alternate:')
  anchor='        seen.add(name);verified(base,name,digest)'
  if verifier.count(anchor)!=1:raise ValueError('unexpected verifier source')
  verifier=verifier.replace(anchor,'''        seen.add(name)
        if manifest=="SOURCE-SHA256SUMS" and name=="@QSF@":
            v=gate["allowed_qsf_metadata_append"]
            if digest!=v["original"]:raise SystemExit("original QSF manifest differs")
            verified(base,name,digest,alternate=v["observed"])
        else:verified(base,name,digest)'''.replace('@QSF@',qname))
 files={'map-gate.json':json.dumps(gate,sort_keys=True,indent=2)+'\n','verify_local.py':verifier,
        'paths.tcl':TCL,'timing.sh':SCRIPT.replace('R2',suffix),'START-HIER.txt':f'''ATLAS16 DOCUMENT v4 – NUR TIMING-DETAILBERICHTE\n\nAus diesem entpackten Ordner:\n  bash timing.sh ~/Downloads/{build}/{profile}\n\nNur das unveraenderte, erfolgreich gefittete Projekt verwenden.\nErgebnis im bisherigen Projektordner: {result}\nKeine Neu-Synthese, Fitter, QSF-/SDC-Aenderung oder Programmierung.\n'''}
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
  for n,s in files.items():z.writestr(name+'/'+n,s)
 with zipfile.ZipFile(out) as z:
  if z.testzip() is not None:raise ValueError('invalid report kit')
 print(out.name,out.stat().st_size,hashlib.sha256(out.read_bytes()).hexdigest())
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('combined',type=Path);p.add_argument('kit',type=Path);p.add_argument('out',type=Path);g=p.add_mutually_exclusive_group();g.add_argument('--r3',action='store_true');g.add_argument('--r4',action='store_true');g.add_argument('--r5',action='store_true');g.add_argument('--r6',action='store_true');g.add_argument('--r7',action='store_true');g.add_argument('--r8',action='store_true');a=p.parse_args();package(a.combined,a.kit,a.out,NAME_R8 if a.r8 else NAME_R7 if a.r7 else NAME_R6 if a.r6 else NAME_R5 if a.r5 else NAME_R4 if a.r4 else NAME_R3 if a.r3 else NAME_R2)
