#!/usr/bin/env python3
"""Stage Fitter + TimeQuest only, gated by an accepted exact Map report.

No generated HDL, bitstream, vendor program, physical MMIO or assembler.
Runs only on the owner's existing successful Map project.
"""
import argparse,hashlib,json,tempfile,zipfile
from pathlib import Path
from review_atlas_afsm_map_evidence import review,get_evidence,REV
NAME="Atlas16-AFSM-Fit"
VERIFY='''#!/usr/bin/env python3
import hashlib,json,sys
from pathlib import Path,PurePosixPath
project=Path(sys.argv[1]).resolve(strict=True)
gate=json.loads(Path(__file__).with_name("map-gate.json").read_text())
assert gate["map_success"] is True and gate["physical_access_allowed"] is False
def verified(base,name,digest,limit=120_000_000):
    rel=PurePosixPath(name)
    if rel.is_absolute() or ".." in rel.parts or str(rel)!=name:raise SystemExit("invalid path")
    path=base.joinpath(*rel.parts)
    if any((base.joinpath(*rel.parts[:i])).is_symlink() for i in range(1,len(rel.parts)+1)):raise SystemExit("symlink refused: "+name)
    if not path.is_file() or path.stat().st_size>limit:raise SystemExit("missing/oversize: "+name)
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    if h.hexdigest()!=digest:raise SystemExit("source/report changed: "+name)
    return path
for name,h in gate["local_evidence_sha256"].items():
    verified(project,name,h)
for manifest,base in (("SOURCE-SHA256SUMS",project),("QSYS-SHA256SUMS",project/"qsys")):
    seen=set()
    for line in (project/manifest).read_text().splitlines():
        digest,name=line.split("  ",1)
        if name in seen:raise SystemExit("duplicate manifest path")
        seen.add(name);verified(base,name,digest)
    if not seen:raise SystemExit("empty source list")
print("PASS: verified matching Map evidence and all source/Qsys hashes")
'''
SCRIPT='''#!/usr/bin/env bash
# Fitter and TimeQuest only. Never invoke assembler/programmer.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
project="${1:-$HOME/Downloads/Atlas16-AFSM-Map-R2}"
project="$(cd "$project" && pwd)"
qroot="${QUARTUS_ROOTDIR:-$HOME/altera_lite/25.1std/quartus}"
fit="${QUARTUS_FIT:-$qroot/bin/quartus_fit}"
sta="${QUARTUS_STA:-$qroot/bin/quartus_sta}"
[[ -x "$fit" && -x "$sta" ]] || { echo "Quartus Fitter / TimeQuest nicht gefunden";exit 2; }
cd "$project"
for p in Atlas16-AFSM-Fit-Evidence.tar.gz fit.log sta.log fit.exit-code sta.exit-code fit_evidence output_files_AFSM_MAP/atlas_afsm_map.fit.summary output_files_AFSM_MAP/atlas_afsm_map.sta.summary; do
  [[ ! -e "$p" ]] || { echo "Vorhandenes Ergebnis nicht ueberschreiben: $p";exit 2; }
done
python3 "$here/verify_local.py" "$project"
set +e
"$fit" --read_settings_files=on --write_settings_files=off atlas_afsm_map -c atlas_afsm_map 2>&1 | tee fit.log
frc=${PIPESTATUS[0]}
printf '%s\n' "$frc" > fit.exit-code
src=0
if [[ "$frc" == 0 ]];then
  "$sta" atlas_afsm_map -c atlas_afsm_map 2>&1 | tee sta.log
  src=${PIPESTATUS[0]}
  printf '%s\n' "$src" > sta.exit-code
else
  printf 'not-run\n' > sta.exit-code
  printf 'TimeQuest not run because Fitter failed.\n' > sta.log
fi
set -e
mkdir fit_evidence
cp fit.log fit.exit-code sta.log sta.exit-code SOURCE-SHA256SUMS QSYS-SHA256SUMS "$here/map-gate.json" fit_evidence/
for f in atlas_afsm_map.map.summary atlas_afsm_map.fit.summary atlas_afsm_map.fit.rpt atlas_afsm_map.sta.summary atlas_afsm_map.sta.rpt atlas_afsm_map.pin hps_sdram_p0_summary.csv; do
  if [[ -f "output_files_AFSM_MAP/$f" ]];then cp -- "output_files_AFSM_MAP/$f" fit_evidence/; fi
done
tar -C fit_evidence -czf Atlas16-AFSM-Fit-Evidence.tar.gz .
printf '\nFitter Exit-Code: %s, TimeQuest Exit-Code: %s\nBitte Atlas16-AFSM-Fit-Evidence.tar.gz zurueckschicken. Kein Assembler oder Programmer gestartet.\n' "$frc" "$(cat sta.exit-code)"
if [[ "$frc" != 0 ]];then exit "$frc";fi
exit "$src"
'''
def package(map_archive,map_kit,out):
    if out.exists():raise ValueError("refusing overwrite")
    result=review(map_archive,map_kit)
    if not result["map_success"] or result["physical_access_allowed"]:raise ValueError("no accepted successful Map; no fit package")
    rows=get_evidence(map_archive)
    result["local_evidence_sha256"]={("output_files_AFSM_MAP/" if n.startswith(REV+".") else "")+n:hashlib.sha256(b).hexdigest() for n,b in rows.items()}
    files={"map-gate.json":json.dumps(result,indent=2,sort_keys=True)+"\n","verify_local.py":VERIFY,"fit.sh":SCRIPT,
      "START-HIER.txt":"""ATLAS16 AFSM – NUR FITTER UND TIMEQUEST
Nur fur den erfolgreich analysierten, unveranderten Map-Ordner.
Im entpackten Verzeichnis ausfuehren:
  bash fit.sh ~/Downloads/Atlas16-AFSM-Map-R2
Den genauen bisherigen Map-Ordner ggf. anpassen.
Das Skript prueft Map-Berichte und Quellhashes, startet Fitter und
bei Erfolg Timing Analyzer. Kein Assembler, keine Programmierung.
Den FPGA nicht anschliessen. Ergebnisarchiv entsteht im Map-Ordner:
Atlas16-AFSM-Fit-Evidence.tar.gz, bitte auch bei Fehlern zurueckschicken.
Das ist ein Pruefstand, keine Freigabe zur Nutzung auf Hardware.
"""}
    with zipfile.ZipFile(out,"x",zipfile.ZIP_DEFLATED) as z:
        for n,s in files.items():z.writestr(NAME+"/"+n,s)
    with zipfile.ZipFile(out) as z:
        if z.testzip() is not None:raise ValueError("corrupt fit kit")
        for n,s in files.items():assert z.read(NAME+"/"+n)==s.encode()
    print("PASS gated Fitter/TimeQuest script kit",out.name,out.stat().st_size,hashlib.sha256(out.read_bytes()).hexdigest())
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("map_evidence",type=Path);p.add_argument("map_kit",type=Path);p.add_argument("output_zip",type=Path);a=p.parse_args()
    package(a.map_evidence,a.map_kit,a.output_zip)
if __name__=="__main__":main()
