#!/usr/bin/env python3
"""Read-only CDC evidence from the exact fitted TimingFix project.
No fitter, assembler, constraints, or programming changes.
"""
import argparse,json,hashlib,zipfile
from pathlib import Path,PurePosixPath
from package_atlas_afsm_fit import VERIFY
from review_atlas_afsm_timing_fix import review,get_rows,REV
NAME="Atlas16-AFSM-CDC-Details"
TCL=r'''# Existing fitted database; no changes to project settings.
load_package sta
if {[llength $quartus(args)] != 1} {error "expected output directory"}
set dest [file normalize [lindex $quartus(args) 0]]
project_open -revision atlas_afsm_map atlas_afsm_map
create_timing_netlist -model slow -voltage 1100 -temperature -40
read_sdc
update_timing_netlist
report_ucp -file [file join $dest unconstrained.rpt]
report_clock_transfers -setup -file [file join $dest clock_setup.rpt]
report_clock_transfers -hold -file [file join $dest clock_hold.rpt]
foreach {model temp suffix} {slow -40 slow_cold slow 100 slow_hot fast -40 fast_cold fast 100 fast_hot} {
    set_operating_conditions -model $model -voltage 1100 -temperature $temp
    update_timing_netlist
    puts "ATLAS16 CDC CORNER $model 1100mV ${temp}C"
    report_metastability -nchains 2000 -file [file join $dest "mtbf_${suffix}.rpt"]
}
# The fit's register inventory is evidence of which source-level
# synchronizer declarations actually survived mapping. Do not prescribe
# assignments based only on a name or the automatic result.
set out [open [file join $dest register_inventory.tsv] w]
puts $out "register\ttype"
set count 0
foreach_in_collection reg [get_registers] {
    set name [get_register_info -name $reg]
    set stage [get_register_info -type $reg]
    puts $out "$name\t$stage"
    incr count
}
close $out
puts "ATLAS16 REGISTER INVENTORY $count"
delete_timing_netlist
project_close
puts "ATLAS16 CDC REPORTS DONE"
'''
SCRIPT=r'''#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
project="${1:-$HOME/Downloads/PROJECT_NAME}"
project="$(cd "$project" && pwd)"
sta="${QUARTUS_STA:-${QUARTUS_ROOTDIR:-$HOME/altera_lite/25.1std/quartus}/bin/quartus_sta}"
[[ -x "$sta" ]] || { echo "TimeQuest nicht gefunden";exit 2; }
cd "$project"
for p in cdc_evidence Atlas16-AFSM-CDC-Evidence.tar.gz; do
  [[ ! -e "$p" ]] || { echo "Vorhandenes Ergebnis nicht ueberschreiben: $p";exit 2; }
done
python3 "$here/verify_local.py" "$project"
mkdir cdc_evidence
cp "$here/map-gate.json" cdc_evidence/
set +e
"$sta" -t "$here/cdc.tcl" "$project/cdc_evidence" 2>&1 | tee cdc_evidence/cdc.log
rc=${PIPESTATUS[0]}
set -e
printf '%s\n' "$rc" > cdc_evidence/cdc.exit-code
tar -C cdc_evidence -czf Atlas16-AFSM-CDC-Evidence.tar.gz .
printf '\nTimeQuest Exit-Code: %s\nERGEBNISDATEI: %s/Atlas16-AFSM-CDC-Evidence.tar.gz\nBitte genau diese Datei senden, auch bei Fehlern.\n' "$rc" "$project"
exit "$rc"
'''
QUARTUS_QSF_SUFFIX=b'\nset_global_assignment -name LAST_QUARTUS_VERSION "25.1std.0 Lite Edition"'
def reviewed_qsf(original,observed):
    if observed!=original+QUARTUS_QSF_SUFFIX:
        raise ValueError("QSF differs beyond exact reviewed version metadata")
    return {"original":hashlib.sha256(original).hexdigest(),
            "observed":hashlib.sha256(observed).hexdigest()}
def package(source,evidence,out,observed_qsf=None):
    result=review(evidence,source)
    if not result["fit_success"] or not result["timing_reports_available"]:raise ValueError("no complete fitted evidence")
    rows=get_rows(evidence)
    with zipfile.ZipFile(source) as z:
        prefix={PurePosixPath(n).parts[0] for n in z.namelist()}.pop()
    gate={"map_success":True,"physical_access_allowed":False,"project":prefix,"reviewed_setup_slack_ns":result["worst_setup_slack_ns"],
          "local_evidence_sha256":{}}
    for n in ("SOURCE-SHA256SUMS","QSYS-SHA256SUMS","map.log","fit.log","sta.log",REV+".map.summary",REV+".map.rpt",REV+".fit.summary",REV+".fit.rpt",REV+".sta.summary",REV+".sta.rpt",REV+".pin"):
        gate["local_evidence_sha256"][("output_files_AFSM_MAP/" if n.startswith(REV+".") else "")+n]=hashlib.sha256(rows[n]).hexdigest()
    verifier=VERIFY
    folder=NAME
    if observed_qsf is not None:
        with zipfile.ZipFile(source) as z:
            original=z.read(prefix+"/"+REV+".qsf")
        qsf=reviewed_qsf(original,observed_qsf.read_bytes())
        gate["reviewed_qsf_metadata_append"]=qsf
        old='        seen.add(name);verified(base,name,digest)'
        new='''        seen.add(name)
        if manifest=="SOURCE-SHA256SUMS" and name=="atlas_afsm_map.qsf":
            review=gate["reviewed_qsf_metadata_append"]
            if digest!=review["original"]:raise SystemExit("original QSF manifest differs")
            verified(base,name,review["observed"])
        else:
            verified(base,name,digest)'''
        if verifier.count(old)!=1:raise ValueError("verifier layout changed")
        verifier=verifier.replace(old,new)
        folder=NAME+"-"+prefix.rsplit("-",1)[-1]+"-Verified"
    files={"map-gate.json":json.dumps(gate,indent=2,sort_keys=True)+"\n","verify_local.py":verifier,"cdc.tcl":TCL,"cdc.sh":SCRIPT.replace("PROJECT_NAME",prefix),
           "START-HIER.txt":f"""ATLAS16 – DETAILLIERTE CDC UND I/O ZEITANALYSE
Aus dem entpackten Verzeichnis:
  bash cdc.sh ~/Downloads/{prefix}
Nur das unveraenderte, bereits gefittete Projekt. Der Befehl erzeugt
Register-, Metastabilitaets-, Clock-Transfer- und Unconstrained-Berichte.
Keine Neu-Synthese, keine QSF/SDC-Aenderung, keine FPGA-Programmierung.
Atlas16-AFSM-CDC-Evidence.tar.gz bitte auch bei Fehlern zurueckschicken.
"""}
    with zipfile.ZipFile(out,"x",zipfile.ZIP_DEFLATED) as z:
        for n,s in files.items():z.writestr(folder+"/"+n,s)
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
        for n,s in files.items():assert z.read(folder+"/"+n)==s.encode()
    print(out,out.stat().st_size,hashlib.sha256(out.read_bytes()).hexdigest())
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source",type=Path);p.add_argument("evidence",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--observed-qsf",type=Path)
    a=p.parse_args();package(a.source,a.evidence,a.output,a.observed_qsf)
