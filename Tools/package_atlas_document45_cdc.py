#!/usr/bin/env python3
"""Package read-only post-fit CDC/timing details for exact Document45/AFSM5.

A successful Fitter with known clocks may be diagnosed even with negative
slack. This never authorizes programming, physical access or exceptions.
"""
import argparse,json,subprocess,tempfile,zipfile
from pathlib import Path
from review_atlas_document45_hid_fit import NAME as FIT,REV,OUTPUT,TOP,review,returned_rows,kit_rows,sha
from review_atlas_afsm_fit_evidence import native45_clock_profile,require
NAME=FIT+'-CDC';RESULT=NAME+'-Evidence.tar.gz'
TCL=r'''# Existing fitted database only. No source or constraint changes.
load_package sta
if {[llength $quartus(args)] != 3} {error "expected output directory and exact two clock names"}
set dest [file normalize [lindex $quartus(args) 0]]
set sysname [lindex $quartus(args) 1]
set pixname [lindex $quartus(args) 2]
project_open -revision @REV@ @REV@
create_timing_netlist -model slow -voltage 1100 -temperature -40
read_sdc
update_timing_netlist
# Clock names include vendor [0] indexing. Do not interpret an exact
# recorded name as a search glob; enumerate then compare literal names.
set syscount 0
set pixcount 0
foreach_in_collection clock [get_clocks *] {
    set name [get_clock_info -name $clock]
    if {$name eq $sysname} {set sys $clock;incr syscount}
    if {$name eq $pixname} {set pix $clock;incr pixcount}
}
if {$syscount != 1 || $pixcount != 1} {error "clock selection not unique"}
set status [open [file join $dest report_status.tsv] w]
puts $status "report\tstatus"
set failures 0
proc collect {name command} {
    global status failures
    if {[catch {uplevel 1 $command} message]} {
        incr failures
        puts $status "$name\tERROR"
        puts "ATLAS16 report failed $name : $message"
    } else {puts $status "$name\tOK"}
    flush $status
}
collect unconstrained [list report_ucp -file [file join $dest unconstrained.rpt]]
collect clock_setup [list report_clock_transfers -setup -file [file join $dest clock_setup.rpt]]
collect clock_hold [list report_clock_transfers -hold -file [file join $dest clock_hold.rpt]]
set out [open [file join $dest register_inventory.tsv] w]
puts $out "register\ttype"
set count 0
foreach_in_collection reg [get_registers] {
    puts $out "[get_register_info -name $reg]\t[get_register_info -type $reg]"
    incr count
}
close $out
puts "ATLAS16 REGISTER INVENTORY $count"
foreach {model temp suffix} {slow -40 slow_cold slow 100 slow_hot fast -40 fast_cold fast 100 fast_hot} {
    set_operating_conditions -model $model -voltage 1100 -temperature $temp
    update_timing_netlist
    puts "ATLAS16 CORNER $model 1100mV ${temp}C"
    collect mtbf_${suffix} [list report_metastability -nchains 2000 -file [file join $dest mtbf_${suffix}.rpt]]
    collect pulse_${suffix} [list report_min_pulse_width -file [file join $dest pulse_${suffix}.rpt]]
    foreach {label clk} [list sys $sys pix $pix] {
        foreach kind {setup hold recovery removal} {
            collect ${label}_${kind}_${suffix} [list report_timing -$kind -to_clock $clk -npaths 80 -nworst 1 -detail full_path -file [file join $dest ${label}_${kind}_${suffix}.rpt]]
        }
    }
}
close $status
delete_timing_netlist
project_close
puts "ATLAS16 DOCUMENT45 CDC REPORTS DONE; errors=$failures"
if {$failures != 0} {error "incomplete detail evidence"}
'''.replace('@REV@',REV)
VERIFY=r'''#!/usr/bin/env python3
import hashlib,json,sys
from pathlib import Path,PurePosixPath
here=Path(__file__).resolve().parent;project=Path(sys.argv[1]).resolve(strict=True)
g=json.loads((here/'gate.json').read_text())
def verify(n,h):
 p=PurePosixPath(n);f=project/n
 if p.is_absolute() or '..' in p.parts or not f.is_file() or f.is_symlink() or not f.resolve().is_relative_to(project):raise SystemExit('source/report missing or unsafe: '+n)
 dig=hashlib.sha256()
 with f.open('rb') as r:
  for b in iter(lambda:r.read(1048576),b''):dig.update(b)
 if dig.hexdigest()!=h:raise SystemExit('source/report changed: '+n)
for n,h in g['files'].items():verify(n,h)
print('PASS exact reviewed sources and Fit evidence',len(g['files']))
'''
RUN=r'''#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
here="$(cd "$(dirname "$0")" && pwd)"
project="$(cd "${1:-$HOME/Downloads/@FIT@}" && pwd)"
sta="${QUARTUS_STA:-${QUARTUS_ROOTDIR:-$HOME/altera_lite/25.1std/quartus}/bin/quartus_sta}"
[[ -x "$sta" ]] || { echo "TimeQuest nicht gefunden";exit 2; }
cd "$project"
for p in document45_cdc_evidence @RESULT@;do
 [[ ! -e "$p" && ! -L "$p" ]] || { echo "Vorhandenes Ergebnis nicht ueberschreiben: $p";exit 2; }
done
python3 "$here/verify_local.py" "$project"
mkdir document45_cdc_evidence
cp "$here/gate.json" document45_cdc_evidence/
mapfile -t clocks < <(python3 -c 'import json,sys;g=json.load(open(sys.argv[1]));print(g["system_clock"]);print(g["pixel_clock"])' "$here/gate.json")
[[ "${#clocks[@]}" == 2 ]]
set +e
"$sta" -t "$here/cdc.tcl" "$project/document45_cdc_evidence" "${clocks[0]}" "${clocks[1]}" 2>&1 | tee document45_cdc_evidence/cdc.log
rc=${PIPESTATUS[0]}
printf '%s\n' "$rc" > document45_cdc_evidence/cdc.exit-code
python3 "$here/verify_local.py" "$project" > document45_cdc_evidence/postcheck.log 2>&1
post=$?
printf '%s\n' "$post" > document45_cdc_evidence/postcheck.exit-code
set -e
tar -C document45_cdc_evidence -czf @RESULT@ .
printf '\nErgebnis: %s/@RESULT@\nBitte auch bei Fehlern senden; keine FPGA-Programmierung.\n' "$PWD"
if [[ "$post" != 0 ]];then exit 3;fi
exit "$rc"
'''.replace('@FIT@',FIT).replace('@RESULT@',RESULT)
def package(evidence,issued_kit,out):
 require(not out.exists() and not out.is_symlink(),'refusing overwrite')
 r=review(evidence,issued_kit)
 require(all(r.get(k) is True for k in ('integrity_ok','fit_success','structural_retention_ok','hid_structure_observed','pins_match','clock_periods_match','timing_reports_available','timing_complete')),'no exact successful fitted profile')
 rows=returned_rows(evidence);kit,manifest=kit_rows(issued_kit)
 ok,clocks=native45_clock_profile(rows[OUTPUT+'/'+REV+'.sta.rpt'].decode())
 require(ok and len(clocks)==2,'unknown actual fitted clocks')
 # If Quartus appended its known version line, bind the actual returned
 # QSF hash, not a new alternate; every other source and every report is exact.
 files=dict(manifest)
 for n,b in rows.items():files[n]=sha(b)
 g=dict(status='exact_document45_cdc_diagnostic_only',top=TOP[:-3],revision=REV,
        system_clock=clocks[0],pixel_clock=clocks[1],fit_candidate=r['fit_candidate'],
        physical_access_allowed=False,source_kit_sha256=sha(issued_kit.read_bytes()),
        fit_evidence_sha256=sha(evidence.read_bytes()),files=files)
 entries={'gate.json':json.dumps(g,sort_keys=True,indent=2)+'\n','verify_local.py':VERIFY,
          'cdc.tcl':TCL,'cdc.sh':RUN,'START-HIER.txt':f'ATLAS16 Dokument45 – nur Detailberichte\nAus entpacktem Ordner: bash cdc.sh ~/Downloads/{FIT}\nErgebnis im Fit-Ordner: {RESULT}\nKeine Änderungen, kein Assembler oder Programmer.\n'}
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted(entries.items()):z.writestr(NAME+'/'+n,b)
 with zipfile.ZipFile(out) as z:
  require(z.testzip() is None and all(z.read(NAME+'/'+n)==b.encode() for n,b in entries.items()),'CDC package mismatch')
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);(d/'cdc.sh').write_text(RUN);subprocess.run(['bash','-n',str(d/'cdc.sh')],check=True)
 print('PASS exact fit-bound CDC diagnostic kit',out.name,sha(out.read_bytes()))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('evidence','issued_kit','out'):p.add_argument(n,type=Path)
 a=p.parse_args();package(a.evidence,a.issued_kit,a.out)
