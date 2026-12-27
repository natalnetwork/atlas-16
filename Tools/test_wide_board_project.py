#!/usr/bin/env python3
"""Fit-only profile contract: legacy unchanged, generated wide IP required.
This does not execute Quartus; Tcl fixture checks selection/constraints only.
"""
from pathlib import Path
import re,shutil,subprocess,tempfile
from generate_hps_full_board_project import render_qsf,render_sdc,render_wide_qsf,render_wide_sdc,WIDE_QPF

ROOT=Path(__file__).resolve().parents[1]
BOARD=ROOT/'Hardware/hps_ddr_board'

def main():
    q,s=render_wide_qsf(),render_wide_sdc()
    legacy=render_qsf()
    assert (BOARD/'atlas_hps_full_fit.qsf').read_text()==legacy
    assert (BOARD/'atlas_hps_full_fit.sdc').read_text()==render_sdc()
    pins=lambda t:[l for l in t.splitlines() if l.startswith(('set_location_assignment','set_instance_assignment'))]
    assert pins(q)==pins(legacy)
    assert 'TOP_LEVEL_ENTITY atlas_hps_ddr_board_top' in q
    assert 'PROJECT_OUTPUT_DIRECTORY output_files_HPS_WIDE' in q
    assert 'SDC_FILE atlas_hps_wide_fit.sdc' in q
    assert 'QIP_FILE pll/atlas_pixel_pll.qip' in q
    assert 'QIP_FILE qsys/atlas_ddr_hps/synthesis/atlas_ddr_hps.qip' in q
    assert 'set_parameter -name WIDE_720 1' in q and 'ENABLE_HDMI_AUDIO 0' in q
    assert not re.search('^set_.*(?:fixture|atlas_audio_pll)',q,re.M)
    assert 'PROJECT_REVISION = "atlas_hps_wide_fit"' in WIDE_QPF
    assert 'clk_25' not in s and 'derive_pll_clocks' in s
    assert 'create_generated_clock -name hdmi_fwd' in s
    assert '-divide_by 1 -invert' in s and '-max 3.8' in s and '-min -3.3' in s
    assert not re.search(r'^\s*(set_false_path|set_clock_groups|set_multicycle_path)',s,re.M)
    for name,body in (('atlas_hps_wide_fit.qsf',q),('atlas_hps_wide_fit.sdc',s),('atlas_hps_wide_fit.qpf',WIDE_QPF)):
        assert (BOARD/name).read_text()==body
    # Emulate only the reviewed TimeQuest command ABI. This tests the Tcl
    # script's fail-closed behavior, not fitted hierarchy or timing arcs.
    harness=r'''
set clocks [lindex $argv 1]
set period [lindex $argv 2]
set wave [lindex $argv 3]
set targets [lindex $argv 4]
set data_ports [lindex $argv 5]
set forwarded 0
set delays {}
proc get_ports {name} { if {$name eq "CLOCK_50" || $name eq "HDMI_TX_CLK"} {return [list $name]}
    return $::data_ports }
proc create_clock {args} {}
proc derive_pll_clocks {} {}
proc get_clocks {name} {if {$name eq "hdmi_fwd"} {return hdmi_fwd}; return $::clocks}
proc get_collection_size {objects} {llength $objects}
proc foreach_in_collection {var collection body} {uplevel 1 [list foreach $var $collection $body]}
proc get_clock_info {option clock} {
    switch -- $option {
      -period {return $::period}
      -waveform {return $::wave}
      -targets {return $::targets}
      -name {return $clock}
      default {error "unhandled field $option"}
    }
}
proc create_generated_clock {args} {
    if {[lsearch -exact $args -invert]<0 || [lsearch -exact $args -source]<0 ||
       [lindex $args end] ne "HDMI_TX_CLK"} {error "bad forwarded clock"}
    incr ::forwarded
}
proc set_output_delay {args} {lappend ::delays $args}
proc derive_clock_uncertainty {} {}
if {[catch {source [lindex $argv 0]} msg]} {puts stderr $msg; exit 1}
if {$forwarded!=1 || [llength $delays]!=2} {error "missing constraints"}
puts PASS
'''
    tcl=shutil.which('tclsh');assert tcl
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'fixture.tcl';p.write_text(harness)
        data=' '.join([f'd{i}' for i in range(27)])
        cases=[('pll|outclk0','37.037','0 18.5185','pin0',data,True),
               ('','37.037','0 18.5185','pin0',data,False),
               ('pll0 pll1','37.037','0 18.5185','pin0',data,False),
               ('pll0','40.000','0 20.000','pin0',data,False),
               ('pll0','37.037','0 15.000','pin0',data,False),
               ('pll0','37.037','1 19.5185','pin0',data,False),
               ('pll0','37.037','0 18.5185','',data,False),
               ('pll0','37.037','0 18.5185','pin0 pin1',data,False),
               ('pll0','37.037','0 18.5185','pin0','d0',False)]
        for clk,period,wave,target,ports,pass_expected in cases:
            r=subprocess.run([tcl,str(p),str(BOARD/'atlas_hps_wide_fit.sdc'),clk,period,wave,target,ports],capture_output=True,text=True)
            assert (r.returncode==0)==pass_expected,(clk,period,wave,target,ports,r.stdout,r.stderr)
    print('PASS isolated wide QSF, exact original pins, 9 SDC Tcl fixture cases (not actual TimeQuest)')
if __name__=='__main__':main()
