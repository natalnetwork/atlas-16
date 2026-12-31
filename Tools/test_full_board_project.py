#!/usr/bin/env python3
"""Check fit-only QSF/SDC source choices and actual reference pin coverage."""
import csv,re,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HW=ROOT/'Hardware'
from generate_hps_full_board_project import render_qsf,render_sdc,QPF
board=HW/'hps_ddr_board'
def main():
    q=render_qsf();s=render_sdc()
    expected={r['port']:r['pin'] for r in csv.DictReader((board/'full_board_fpga_pin_manifest.csv').open())}
    actual={n:p for p,n in re.findall(r'^set_location_assignment (PIN_\w+) -to (\S+)$',q,re.M)}
    assert actual==expected and len(actual)==52
    reference=(HW/'hps_ddr_selftest/hps_ddr_diag.qsf').read_text()
    hps=lambda body:[l for l in body.splitlines() if l.startswith('set_instance_assignment ') and ' -to HPS_' in l]
    assert hps(q)==hps(reference) and len(hps(q))==304
    srcs=re.findall(r'^set_global_assignment -name SYSTEMVERILOG_FILE rtl/(\S+)$',q,re.M)
    assert srcs and len(srcs)==len(set(srcs)) and all(not n.startswith('tb_') and 'fixture' not in n for n in srcs)
    assert not any(n.startswith(('atlas_ne2000_', 'atlas_file_')) for n in srcs)
    assert not {'atlas_overlay_transport.sv','atlas_sha256_block.sv','atlas_sha256_stream.sv','atlas_overlay_register_bridge.sv',
                'atlas_overlay_register_bridge_v2.sv','atlas_overlay_register_cdc.sv'} & set(srcs)
    assert 'atlas_hps_ddr_backend.sv' not in srcs and 'atlas_hps_ddr_guard.sv' not in srcs
    assert 'atlas_hps_ddr_board_top.sv' in srcs and 'atlas16_top.sv' in srcs
    assert 'atlas_ddr_full_profile.sv' in srcs and 'atlas_hdmi_av_transport.sv' in srcs
    assert 'QIP_FILE qsys/atlas_ddr_hps/synthesis/atlas_ddr_hps.qip' in q
    assert 'ENABLE_HDMI_AUDIO 0' in q and 'ENABLE_LEGACY_GPIO_AUDIO 0' in q
    assert 'AS INPUT TRI-STATED' in q and 'WEAK_PULL_UP_RESISTOR ON -to GPIO_1_UART_RX' in q
    assert 'create_clock -name sys_clk -period 20.000' in s and '-edges {2 4 6}' in s and '-divide_by 1 -invert' in s
    assert 'set_output_delay -clock' in s and '-max 3.8' in s and '-min -3.3' in s
    # Active timing directives may not blanket-exempt core/HDMI clocks.
    commands=[l for l in s.splitlines() if not l.startswith('#')]
    assert not any('set_false_path' in l or 'set_clock_groups' in l for l in commands)
    for n,body in [('atlas_hps_full_fit.qsf',q),('atlas_hps_full_fit.sdc',s),('atlas_hps_full_fit.qpf',QPF)]:
        assert (board/n).read_text()==body,n
    print('PASS 52 FPGA pins, 304 hard-HPS electrical assignments, full video-only fit project and specific timing intent')
if __name__=='__main__':main()
