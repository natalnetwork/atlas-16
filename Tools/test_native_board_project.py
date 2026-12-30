#!/usr/bin/env python3
"""Structural and Tcl checks of the separate native AV fit profile.
No vendor tools are executed; exact fitted clock and pin timing are separate.
"""
from pathlib import Path
import re,shutil,subprocess,tempfile
from generate_hps_full_board_project import (render_qsf,render_native_qsf,
    render_native_sdc,NATIVE_QPF,source_paths)
ROOT=Path(__file__).resolve().parents[1]
BOARD=ROOT/'Hardware/hps_ddr_board'
def main():
    q,s=render_native_qsf(),render_native_sdc()
    assert 'PROJECT_REVISION = "atlas_hps_native_fit"' in NATIVE_QPF
    assert 'PROJECT_OUTPUT_DIRECTORY output_files_HPS_NATIVE' in q
    assert 'SDC_FILE atlas_hps_native_fit.sdc' in q
    for x in ('NATIVE_720P 1','ENABLE_HDMI_AUDIO 1','ENABLE_LEGACY_GPIO_AUDIO 0'):
        assert f'set_parameter -name {x}' in q
    for ip in ('qsys/atlas_ddr_hps/synthesis/atlas_ddr_hps.qip',
               'pll/atlas_text_pixel_pll.qip','pll/atlas_audio_pll.qip'):
        assert f'QIP_FILE {ip}' in q
    assigns=lambda t: [l for l in t.splitlines() if l.startswith(('set_location_assignment','set_instance_assignment')) and 'FAST_OUTPUT_REGISTER' not in l]
    assert assigns(q)==assigns(render_qsf()),'all previous pin and electrical assignments retained'
    regs=re.findall(r'^set_instance_assignment -name FAST_OUTPUT_REGISTER ON -to (\S+)$',q,re.M)
    assert set(regs)=={'HDMI_TX_HS','HDMI_TX_VS','HDMI_TX_DE',*(f'HDMI_TX_D[{i}]' for i in range(24))}
    sources=re.findall(r'^set_global_assignment -name SYSTEMVERILOG_FILE rtl/(\S+)$',q,re.M)
    assert set(sources)==set(source_paths(native=True)) and len(sources)==len(set(sources))
    assert {'atlas_720_text_mode.sv','atlas_720_shared_display.sv','atlas_720_classic_scanout.sv',
            'atlas_854_pipeline.sv','atlas_854_scanout.sv','atlas_854_text_mmio.sv'}<=set(sources)
    assert not any('fixture' in n or n.startswith('tb_') for n in sources)
    assert not {'atlas_overlay_register_bridge.sv','atlas_overlay_register_bridge_v2.sv',
                'atlas_overlay_register_cdc.sv','atlas_overlay_transport.sv','atlas_sha256_block.sv'} & set(sources)
    assert 'atlas_native12x21.hex' in q
    assert not re.search(r'^\s*(set_false_path|set_clock_groups|set_multicycle_path)',s,re.M)
    for n,body in [('atlas_hps_native_fit.qsf',q),('atlas_hps_native_fit.sdc',s),('atlas_hps_native_fit.qpf',NATIVE_QPF)]:
        assert (BOARD/n).read_text()==body,n
    harness=r'''
set pix [lindex $argv 1]
set aud [lindex $argv 2]
set pp [lindex $argv 3]
set ap [lindex $argv 4]
set pw [lindex $argv 5]
set aw [lindex $argv 6]
set pt [lindex $argv 7]
set at [lindex $argv 8]
set vd [lindex $argv 9]
set ad [lindex $argv 10]
set created {}
set delays {}
proc get_ports {name} {
    if {$name eq "CLOCK_50" || $name eq "HDMI_TX_CLK" || $name eq "HDMI_SCLK" || $name eq "HDMI_MCLK"} {return [list $name]}
    if {[string first HDMI_TX_D $name]>=0} {return $::vd}
    if {[string first HDMI_I2S0 $name]>=0} {return $::ad}
    error "unexpected port $name"
}
proc create_clock {args} {}
proc derive_pll_clocks {} {}
proc get_clocks {name} {
    if {[string first native_pixel $name]>=0} {return $::pix}
    if {[string first av $name]>=0} {return $::aud}
    if {$name eq "hdmi_fwd" || $name eq "hdmi_audio_sclk"} {return $name}
    error "unexpected clock $name"
}
proc get_collection_size {objects} {llength $objects}
proc foreach_in_collection {var collection body} {uplevel 1 [list foreach $var $collection $body]}
proc get_clock_info {option clock} {
    set ispix [expr {[lsearch -exact $::pix $clock]>=0}]
    switch -- $option {
        -period {return [expr {$ispix?$::pp:$::ap}]}
        -waveform {if {$ispix} {return $::pw};return $::aw}
        -targets {if {$ispix} {return $::pt};return $::at}
        -name {return $clock}
        default {error "bad field $option"}
    }
}
proc create_generated_clock {args} {lappend ::created $args}
proc set_output_delay {args} {lappend ::delays $args}
proc derive_clock_uncertainty {} {}
if {[catch {source [lindex $argv 0]} msg]} {puts stderr $msg;exit 1}
if {[llength $created]!=3 || [llength $delays]!=4} {error "missing native video/audio constraints"}
if {[lsearch -exact [lindex $created 0] -invert]<0 || [lindex [lindex $created 0] end] ne "HDMI_TX_CLK"} {error "video phase"}
if {[lindex [lindex $created 1] end] ne "HDMI_MCLK" || [lindex [lindex $created 2] end] ne "HDMI_SCLK"} {error "audio clocks"}
if {[lsearch -exact [lindex $created 2] {3 7 11}]<0} {error "SCLK phase"}
puts PASS
'''
    tcl=shutil.which('tclsh'); assert tcl
    normal=['native_pixel|pll|counter','av|pll|counter','13.469','81.380208','0 6.7345',
            '0 40.690104','pixpin','audpin',' '.join(f'v{i}' for i in range(27)),'HDMI_I2S0 HDMI_LRCLK']
    cases=[(normal,True)]
    for index,value in [(0,''),(0,'pix0 pix1'),(1,''),(1,'aud0 aud1'),(2,'37.037'),(3,'83.0'),
                        (4,'0 5'),(5,'1 41.69'),(6,''),(7,'p0 p1'),(8,'v0'),(9,'HDMI_I2S0')]:
        altered=normal.copy();altered[index]=value;cases.append((altered,False))
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'fixture.tcl';p.write_text(harness)
        for args,expected in cases:
            r=subprocess.run([tcl,str(p),str(BOARD/'atlas_hps_native_fit.sdc'),*args],capture_output=True,text=True)
            assert (r.returncode==0)==expected,(args,r.stdout,r.stderr)
    print(f'PASS separate native AV project, unchanged pin/electrical assignments, 27 video launch FFs, {len(cases)} SDC Tcl fixture cases')
if __name__=='__main__':main()
