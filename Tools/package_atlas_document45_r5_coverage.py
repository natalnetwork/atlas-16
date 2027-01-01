#!/usr/bin/env python3
"""Source-bound detailed coverage for a completed Document45 R5 Fit.

Read only, no fitter/assembler/programmer. Evaluate actual SDC collections,
actual exception reports, per-bundle delay and skew, same-clock critical
paths and unconstrained ports. Not a physical release gate.
"""
import argparse,json,subprocess,tempfile,zipfile
from pathlib import Path
from review_atlas_document45_hid_fit import REV,TOP,OUTPUT,review,returned_rows,kit_rows,sha
from review_atlas_afsm_fit_evidence import require,native45_clock_profile
from package_atlas_document45_cdc import VERIFY,RUN as BASE_RUN,TCL as BASE_TCL
NAME='Atlas16-Document45-HID-Fit-R5-Coverage';RESULT=NAME+'-Evidence.tar.gz'
FIT='Atlas16-Document45-HID-Fit-R5'
BASE='8fa6cbfe09108c488f1a166210927f91c9ac7cdf302ec7279a88ec775a4f4239'
# Reuse proven Tcl for exact clock selection, four corners and status
# collection, but add current timing constraints and same-domain paths.
ANCHOR='collect unconstrained [list report_ucp -file [file join $dest unconstrained.rpt]]'
EXTRA=r'''
if {![info exists atlas_d45_clock_deferred] || [dict size $atlas_d45_clock_deferred]!=0} {error "strict post-fit clock proof incomplete"}
if {![info exists atlas_d45_cuts] || ![info exists atlas_d45_bundles]} {error "missing actual applied Document45 constraint inventory"}
if {[llength $atlas_d45_cuts]!=28 || [llength $atlas_d45_bundles]!=9} {error "actual constraint group count differs"}
set endpoints [open [file join $dest constraint_endpoints.tsv] w]
puts $endpoints "kind\tgroup\trole\tregister"
proc endpoint_rows {kind group role collection} {
    global endpoints
    foreach_in_collection r $collection {puts $endpoints "$kind\t$group\t$role\t[get_register_info -name $r]"}
}
set idx 0
foreach pair $atlas_d45_cuts {
    lassign $pair a b
    endpoint_rows control $idx source $a
    endpoint_rows control $idx destination $b
    incr idx
}
set idx 0
foreach bundle $atlas_d45_bundles {
    lassign $bundle a b per
    endpoint_rows bundle $idx source $a
    endpoint_rows bundle $idx destination $b
    incr idx
}
close $endpoints
set clocks_out [open [file join $dest buffer_paths.tsv] w]
puts $clocks_out "register\tclock_buffer_path"
dict for {reg path} $atlas_d45_clock_paths {
    puts $clocks_out "$reg\t$path"
}
close $clocks_out
# Quartus Standard 25.1 report_exceptions does not support the Pro
# -valid/-ignored/-detail switches. Capture all and each exact pair.
# Status OK here means report invocation succeeded, not proof the
# exception was applied. Assess report_sdc, paths and actual contents.
foreach kind {setup hold} {
    collect exceptions_$kind [list report_exceptions -$kind -file [file join $dest exceptions_$kind.rpt]]
    set idx 0
    foreach pair $atlas_d45_cuts {
        lassign $pair a b
        collect control_${idx}_${kind}_exceptions [list report_exceptions -$kind -from $a -to $b -file [file join $dest control_${idx}_${kind}_exceptions.rpt]]
        incr idx
    }
    set idx 0
    foreach bundle $atlas_d45_bundles {
        lassign $bundle a b per
        collect bundle_${idx}_${kind}_exceptions [list report_exceptions -$kind -from $a -to $b -file [file join $dest bundle_${idx}_${kind}_exceptions.rpt]]
        incr idx
    }
}
collect actual_sdc [list report_sdc -file [file join $dest actual_sdc.rpt]]
collect ignored_sdc [list report_sdc -ignored -file [file join $dest ignored_sdc.rpt]]
collect clocks [list report_clocks -file [file join $dest clocks.rpt]]
'''
CORNERS=r'''
    collect max_skew_${suffix} [list report_max_skew -file [file join $dest max_skew_${suffix}.rpt]]
    foreach {label clk} [list sys $sys pix $pix] {
        collect same_${label}_${suffix} [list report_timing -setup -from_clock $clk -to_clock $clk -npaths 20 -nworst 1 -detail full_path -file [file join $dest same_${label}_${suffix}.rpt]]
    }
    set idx 0
    foreach bundle $atlas_d45_bundles {
        lassign $bundle a b per
        foreach kind {setup hold} {
            collect bundle_${idx}_${kind}_${suffix} [list report_timing -$kind -from $a -to $b -npaths 5 -nworst 1 -detail full_path -file [file join $dest bundle_${idx}_${kind}_${suffix}.rpt]]
        }
        incr idx
    }
'''
def tcl():
 require(BASE_TCL.count(ANCHOR)==1,'coverage Tcl anchor')
 s=BASE_TCL.replace('\nread_sdc\n','\nset atlas_d45_strict_clock 1\nread_sdc\n').replace(ANCHOR,ANCHOR+'\n'+EXTRA)
 a='    collect mtbf_${suffix}'
 require(s.count(a)==1,'coverage corner anchor')
 return s.replace(a,CORNERS+'\n'+a,1)
def package(ev,kit,out):
 require(not out.exists() and sha(kit.read_bytes())==BASE,'not exact R5 kit or output exists')
 r=review(ev,kit)
 require(all(r.get(k) is True for k in ('integrity_ok','fit_success','structural_retention_ok','hid_structure_observed','pins_match','clock_periods_match','timing_reports_available','timing_complete')),'no qualified fitted identity')
 rows=returned_rows(ev);_,manifest=kit_rows(kit);ok,clocks=native45_clock_profile(rows[OUTPUT+'/'+REV+'.sta.rpt'].decode())
 require(ok,'clock inventory mismatch');files=dict(manifest);files.update({n:sha(b) for n,b in rows.items()})
 g=dict(status='exact_r5_coverage_diagnostic_only',top=TOP[:-3],revision=REV,system_clock=clocks[0],pixel_clock=clocks[1],fit_candidate=r['fit_candidate'],physical_access_allowed=False,source_kit_sha256=sha(kit.read_bytes()),fit_evidence_sha256=sha(ev.read_bytes()),files=files)
 run=BASE_RUN.replace('Atlas16-Document45-HID-Fit-CDC-Evidence.tar.gz',RESULT).replace('Downloads/Atlas16-Document45-HID-Fit}',f'Downloads/Atlas16-Document45-HID-Fit/{FIT}'+'}').replace('document45_cdc_evidence','document45_coverage_evidence')
 entries={'gate.json':json.dumps(g,sort_keys=True,indent=2)+'\n','verify_local.py':VERIFY,'cdc.tcl':tcl(),'cdc.sh':run,'START-HIER.txt':f'ATLAS16 R5 Detail-Coverage. Vorhandenes Fit-Projekt (kein neuer Build).\nbash cdc.sh ~/Downloads/Atlas16-Document45-HID-Fit/{FIT}\nErgebnis im bestehenden R5-Projekt: {RESULT}\nKeine Programmierung.\n'}
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted(entries.items()):z.writestr(NAME+'/'+n,b)
 with zipfile.ZipFile(out) as z:require(z.testzip() is None,'bad coverage kit')
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);(d/'cdc.sh').write_text(run);subprocess.run(['bash','-n',str(d/'cdc.sh')],check=True)
 print('PASS source-bound R5 coverage candidate',sha(out.read_bytes()))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('ev','kit','out'):p.add_argument(n,type=Path)
 a=p.parse_args();package(a.ev,a.kit,a.out)
