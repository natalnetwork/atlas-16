#!/usr/bin/env python3
"""Generate review-only video-first full-board Quartus project.
No physical programming or generated vendor IP is created here.
"""
import csv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HW=ROOT/'Hardware'
BOARD=HW/'hps_ddr_board'
QPF='QUARTUS_VERSION = "25.1"\nPROJECT_REVISION = "atlas_hps_full_fit"\n'

# The supported Qsys guard/backend/agent are supplied by the existing QIP.
# Exclude old Stage A top, standalone diagnostics and offline-only NE2000
# work until the NIC acquires an actual canonical core/HPS route.
EXCLUDE={'atlas_hps_ddr_guard.sv','atlas_hps_ddr_backend.sv','atlas_hps_ddr_diag_core.sv','atlas_xsd_full_memtest.sv','atlas_xsd_memtest_screen.sv','atlas_diag_snapshot.sv','hack_top_a.sv','hack_ram_a.sv','mlab_sdp.sv'}
def source_paths():
    src={p.name:p for p in HW.glob('*.sv') if not p.name.startswith(('tb_', 'atlas_ne2000_')) and p.name not in EXCLUDE}
    for p in (BOARD/'atlas_hps_ddr_board_top.sv',HW/'video_selftest/atlas_diag_hdmi_init.sv'):
        assert p.is_file() and p.name not in src
        src[p.name]=p
    return dict(sorted(src.items()))

def render_qsf():
    q=['# Review-only full Atlas+ source fit: external XSD absent; no programming.',
    'set_global_assignment -name FAMILY "Cyclone V"',
    'set_global_assignment -name DEVICE 5CSEBA6U23I7',
    'set_global_assignment -name TOP_LEVEL_ENTITY atlas_hps_ddr_board_top',
    'set_global_assignment -name PROJECT_OUTPUT_DIRECTORY output_files_HPS_FULL',
    'set_global_assignment -name NUM_PARALLEL_PROCESSORS 4',
    'set_global_assignment -name VERILOG_INPUT_VERSION SYSTEMVERILOG_2005',
    'set_global_assignment -name RESERVE_ALL_UNUSED_PINS_WEAK_PULLUP "AS INPUT TRI-STATED"',
    'set_global_assignment -name SDC_FILE atlas_hps_full_fit.sdc',
    'set_global_assignment -name QIP_FILE qsys/atlas_ddr_hps/synthesis/atlas_ddr_hps.qip',
    '# First full profile is video-only, no PLL or external legacy audio.',
    'set_parameter -name ENABLE_HDMI_AUDIO 0',
    'set_parameter -name ENABLE_LEGACY_GPIO_AUDIO 0']
    for n in source_paths():q.append(f'set_global_assignment -name SYSTEMVERILOG_FILE rtl/{n}')
    q.append('# FPGA pin assignments from reviewed DE10-Nano manifest.')
    with (BOARD/'full_board_fpga_pin_manifest.csv').open() as f:
        for r in csv.DictReader(f):
            q.append(f'set_location_assignment {r["pin"]} -to {r["port"]}')
            q.append(f'set_instance_assignment -name IO_STANDARD "{r["io_standard"]}" -to {r["port"]}')
    q.extend(['# Unconnected serial RX input idle-high; no external cable assumed.',
    'set_instance_assignment -name WEAK_PULL_UP_RESISTOR ON -to GPIO_1_UART_RX',
    'set_instance_assignment -name WEAK_PULL_UP_RESISTOR ON -to GPIO_1_MIDI_RX',
    '# The exact existing generated HPS electrical constraints.'])
    reference=(HW/'hps_ddr_selftest/hps_ddr_diag.qsf').read_text()
    hps=[l for l in reference.splitlines() if l.startswith('set_instance_assignment ') and ' -to HPS_' in l]
    assert len(hps)==304;q.extend(hps)
    return '\n'.join(q)+'\n'

def render_sdc():
    reference=(HW/'hps_ddr_selftest/hps_ddr_diag.sdc').read_text()
    assert '-edges {2 4 6}' in reference and '-divide_by 1 -invert' in reference
    return (
        '# REVIEW-ONLY full board video-first timing intent. No programming approval.\n'
        '# Full wrapper opts into the diagnostic falling-edge pixel clock phase.\n'
        + reference +
        '\n# UART/MIDI inputs are asynchronous, GPIO0 high-Z, audio pins idle.\n'
        '# Review exact synchronizer endpoints, reset paths, HPS peripheral\n'
        '# timing/ignored assignments and all actual PVT reports after fit.\n'
        '# AV profile with a real PLL requires a separate generated-clock and\n'
        '# source-synchronous I2S output delay review; it is disabled here.\n')

def main():
    for name,content in [('atlas_hps_full_fit.qsf',render_qsf()),('atlas_hps_full_fit.sdc',render_sdc()),('atlas_hps_full_fit.qpf',QPF)]:
        (BOARD/name).write_text(content)
if __name__=='__main__':main()
