#!/usr/bin/env python3
"""Package targeted read-only TimeQuest reports bound to the fitted design."""
import argparse,hashlib,json,zipfile
from pathlib import Path
from package_atlas_afsm_fit import VERIFY
from review_atlas_afsm_fit_evidence import archive_rows,review,REV
NAME="Atlas16-AFSM-Timing"
TCL=r'''# Post-fit TimeQuest only. No settings, Fitter, assembler or hardware.
load_package sta
if {[llength $quartus(args)] != 1} {error "expected output directory"}
set dest [file normalize [lindex $quartus(args) 0]]
project_open -revision atlas_afsm_map atlas_afsm_map
create_timing_netlist -model slow -voltage 1100 -temperature -40
read_sdc
update_timing_netlist
foreach {temp suffix} {-40 cold 100 hot} {
    if {$temp != -40} {
        set_operating_conditions -model slow -voltage 1100 -temperature $temp
        update_timing_netlist
    }
    puts "ATLAS16 CORNER slow 1100mV ${temp}C"
    report_timing -setup -from_clock sys_clk -to_clock sys_clk -npaths 80 -nworst 1 -detail full_path -file [file join $dest "sys_${suffix}.rpt"]
    report_timing -setup -to_clock sys_clk -npaths 50 -nworst 1 -detail full_path -file [file join $dest "to_sys_${suffix}.rpt"]
}
delete_timing_netlist
project_close
puts "ATLAS16 TARGETED REPORTS DONE"
'''
SCRIPT=r'''#!/usr/bin/env bash
# Existing post-fit design only, no programming or recompilation.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
project="${1:-$HOME/Downloads/Atlas16-AFSM-Map-R2}"
project="$(cd "$project" && pwd)"
sta="${QUARTUS_STA:-${QUARTUS_ROOTDIR:-$HOME/altera_lite/25.1std/quartus}/bin/quartus_sta}"
[[ -x "$sta" ]] || { echo "TimeQuest nicht gefunden";exit 2; }
cd "$project"
for p in timing_evidence Atlas16-AFSM-Timing-Evidence.tar.gz; do
  [[ ! -e "$p" ]] || { echo "Vorhandenes Ergebnis nicht ueberschreiben: $p";exit 2; }
done
python3 "$here/verify_local.py" "$project"
mkdir timing_evidence
cp "$here/map-gate.json" timing_evidence/
set +e
"$sta" -t "$here/paths.tcl" "$project/timing_evidence" 2>&1 | tee timing_evidence/timing.log
rc=${PIPESTATUS[0]}
set -e
printf '%s\n' "$rc" > timing_evidence/timing.exit-code
tar -C timing_evidence -czf Atlas16-AFSM-Timing-Evidence.tar.gz .
printf '\nTimeQuest Exit-Code: %s\nBitte Atlas16-AFSM-Timing-Evidence.tar.gz zurueckschicken, auch bei Fehlern.\n' "$rc"
exit "$rc"
'''
def package(evidence,fit_kit,out):
    result=review(evidence,fit_kit)
    if not result["fit_success"] or not result["timing_reports_available"]:raise ValueError("No complete fitted evidence")
    rows=archive_rows(evidence);gate=json.loads(rows["map-gate.json"])
    for n in ("fit.exit-code","sta.exit-code","fit.log","sta.log",REV+".fit.summary",REV+".fit.rpt",REV+".sta.summary",REV+".sta.rpt",REV+".pin"):
        gate["local_evidence_sha256"][("output_files_AFSM_MAP/" if n.startswith(REV+".") else "")+n]=hashlib.sha256(rows[n]).hexdigest()
    files={"map-gate.json":json.dumps(gate,indent=2,sort_keys=True)+"\n","verify_local.py":VERIFY,"paths.tcl":TCL,"timing.sh":SCRIPT,
      "START-HIER.txt":"""ATLAS16 – KRITISCHE TIMINGPFADE
In diesem entpackten Verzeichnis:
  bash timing.sh ~/Downloads/Atlas16-AFSM-Map-R2
Den bisherigen Projektordner ggf. anpassen. Nur das unveraenderte,
bereits gefittete Projekt verwenden. Kein erneuter Fitter, kein
Assembler, keine Programmierung; keine Aenderung der RTL/QSF/SDC.
Das Ergebnis Atlas16-AFSM-Timing-Evidence.tar.gz im bisherigen
Projektordner bitte auch bei Fehlern zurueckschicken.
"""}
    with zipfile.ZipFile(out,"x",zipfile.ZIP_DEFLATED) as z:
        for n,s in files.items():z.writestr(NAME+"/"+n,s)
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
        for n,s in files.items():assert z.read(NAME+"/"+n)==s.encode()
    print(out,out.stat().st_size,hashlib.sha256(out.read_bytes()).hexdigest())
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("fit_evidence",type=Path);p.add_argument("fit_kit",type=Path);p.add_argument("archive",type=Path);a=p.parse_args()
    package(a.fit_evidence,a.fit_kit,a.archive)
