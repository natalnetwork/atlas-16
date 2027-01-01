#!/usr/bin/env python3
"""R7 independent exact-fit coverage, 26 controls/4 reset pins/9 bundles.
No fit/assembler/programmer; independently measure the retained reset paths.
"""
import argparse,json,subprocess,tempfile,zipfile
from pathlib import Path
from review_atlas_document45_hid_fit import REV,TOP,OUTPUT,review,returned_rows,kit_rows,sha
from review_atlas_afsm_fit_evidence import require,native45_clock_profile
from package_atlas_document45_cdc import RUN as BASE_RUN
from package_atlas_document45_r6_coverage import tcl as r6_tcl,VERIFY,canonical_qsf_hashes
NAME='Atlas16-Document45-HID-Fit-R7-Coverage';RESULT=NAME+'-Evidence.tar.gz'
FIT='Atlas16-Document45-HID-Fit-R7'
BASE='885a5add266fc56a5ccaae1de7fc9d0a85ecc295ec670cbb82afe00c6f641203'
R8_BASE='d5058df661c15362d35b61c61390988de0cb6791a8a1d1bb2da674398c445c81'

def identity(variant):
 if variant=='r7':return NAME,RESULT,FIT,BASE
 if variant=='r8':
  fit='Atlas16-Document45-HID-Fit-R8-Seed3';name=fit+'-Coverage'
  return name,name+'-Evidence.tar.gz',fit,R8_BASE
 raise ValueError('unknown coverage variant')
RESET=r'''
set reset_out [open [file join $dest reset_pins.tsv] w]
puts $reset_out "register\tpin\tsource_clock\tkind"
set reset_regs {}
foreach boundary $atlas_d45_reset_pins {
    lassign $boundary clk pin regname pinname
    if {[get_collection_size $clk]!=1 || [get_collection_size $pin]!=1} {error "invalid reset pin proof"}
    foreach_in_collection c $clk {set clock_name [get_clock_info -name $c]}
    if {$clock_name ne [get_clock_info -name $sys]} {error "reset source clock mismatch"}
    set reg [get_registers -nowarn [list $regname]]
    if {[get_collection_size $reg]!=1} {error "nonunique reset stage"}
    dict set reset_regs $regname $reg
    puts $reset_out "$regname\t$pinname\t$clock_name\tsetup_only"
}
close $reset_out
set reset_paths [open [file join $dest reset_path_pairs.tsv] w]
puts $reset_paths "corner\tregister\tdomain\tkind\tcount\tslack\tfrom\tto"
proc capture_reset_path_pairs {corner name domain kind paths} {
    global reset_paths
    set n [get_collection_size $paths]
    if {$n==0} {puts $reset_paths "$corner\t$name\t$domain\t$kind\t0\t-\t-\t-"}
    foreach_in_collection path $paths {
        puts $reset_paths "$corner\t$name\t$domain\t$kind\t$n\t[get_path_info -slack $path]\t[get_node_info -name [get_path_info -from $path]]\t[get_node_info -name [get_path_info -to $path]]"
    }
}
'''
MEASURE=r'''
    # Individually measure every exact conditioner with the vendor-proven
    # four-corner get_timing_paths -pairs_only method, not a summary guess.
    dict for {name reg} $reset_regs {
        foreach {domain clk} [list sys $sys pix $pix] {
            foreach k {setup hold recovery removal} {
                set paths [get_timing_paths -$k -from_clock $clk -to $reg -npaths 2000 -nworst 2000 -pairs_only]
                capture_reset_path_pairs $suffix $name $domain $k $paths
            }
        }
    }
    foreach k {recovery removal} {
        set paths [get_timing_paths -$k -from_clock $pix -to_clock $pix -npaths 10000 -nworst 10000 -pairs_only]
        capture_reset_path_pairs $suffix local pix $k $paths
    }
    flush $reset_paths
'''
def tcl():
 s=r6_tcl()
 s=s.replace('[llength $atlas_d45_cuts]!=30 || [llength $atlas_d45_bundles]!=9','[llength $atlas_d45_cuts]!=26 || [llength $atlas_d45_reset_pins]!=4 || [llength $atlas_d45_bundles]!=9')
 mark='close $endpoints\n'
 require(s.count(mark)==1,'R7 reset inventory anchor')
 s=s.replace(mark,mark+RESET)
 mark='    collect max_skew_${suffix}'
 require(s.count(mark)==1,'R7 corner anchor')
 s=s.replace(mark,MEASURE+mark)
 mark='project_close\n'
 require(s.count(mark)==1,'R7 close anchor')
 return s.replace(mark,'close $reset_paths\n'+mark)
def package(ev,kit,out,*,variant='r7'):
 name,result,fit_name,base=identity(variant)
 require(not out.exists() and not out.is_symlink() and sha(kit.read_bytes())==base,'not exact R7 kit or output exists')
 r=review(ev,kit)
 require(all(r.get(k) is True for k in ('integrity_ok','fit_success','structural_retention_ok','hid_structure_observed','pins_match','clock_periods_match','timing_reports_available','timing_complete')),'no qualified fitted identity')
 rows=returned_rows(ev);original,manifest=kit_rows(kit)
 ok,clocks=native45_clock_profile(rows[OUTPUT+'/'+REV+'.sta.rpt'].decode());require(ok,'clock inventory mismatch')
 files=dict(manifest);files.update({n:sha(b) for n,b in rows.items()})
 accepted=canonical_qsf_hashes(original[REV+'.qsf']);require(files[REV+'.qsf'] in accepted,'QSF identity')
 g=dict(status=f'exact_{variant}_coverage_diagnostic_only',top=TOP[:-3],revision=REV,system_clock=clocks[0],pixel_clock=clocks[1],fit_candidate=False,physical_access_allowed=False,source_kit_sha256=base,fit_evidence_sha256=sha(ev.read_bytes()),files=files,qsf_accepted_sha256=accepted)
 run=BASE_RUN.replace('Atlas16-Document45-HID-Fit-CDC-Evidence.tar.gz',result).replace('Downloads/Atlas16-Document45-HID-Fit}',f'Downloads/Atlas16-Document45-HID-Fit/{fit_name}'+'}').replace('document45_cdc_evidence',f'document45_{variant}_coverage_evidence')
 entries={'gate.json':json.dumps(g,sort_keys=True,indent=2)+'\n','verify_local.py':VERIFY,'cdc.tcl':tcl(),'cdc.sh':run,'START-HIER.txt':f'ATLAS16 {variant.upper()} Detail-Coverage. Vorhandenes Fit-Projekt, kein neuer Build.\nbash cdc.sh ~/Downloads/Atlas16-Document45-HID-Fit/{fit_name}\nErgebnis: {result}\nKeine Programmierung.\n'}
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted(entries.items()):z.writestr(name+'/'+n,b)
 with zipfile.ZipFile(out) as z:require(z.testzip() is None,'bad coverage kit')
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);(d/'cdc.sh').write_text(run);subprocess.run(['bash','-n',str(d/'cdc.sh')],check=True)
 print(f'PASS source-bound {variant.upper()} coverage candidate',sha(out.read_bytes()))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('ev','kit','out'):p.add_argument(n,type=Path)
 p.add_argument('--variant',choices=['r7','r8'],default='r7');a=p.parse_args();package(a.ev,a.kit,a.out,variant=a.variant)
