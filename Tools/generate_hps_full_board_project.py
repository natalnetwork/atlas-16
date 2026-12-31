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
# The typed instruction loader and its SHA core are logical-only until a
# distinct HPS transport and fit are reviewed; keep default QSF unchanged.
EXCLUDE={'atlas_hps_ddr_guard.sv','atlas_hps_ddr_backend.sv','atlas_hps_ddr_diag_core.sv','atlas_xsd_full_memtest.sv','atlas_xsd_memtest_screen.sv','atlas_diag_snapshot.sv','hack_top_a.sv','hack_ram_a.sv','mlab_sdp.sv','atlas_overlay_transport.sv','atlas_sha256_block.sv','atlas_sha256_stream.sv','atlas_overlay_register_bridge.sv','atlas_overlay_register_bridge_v2.sv','atlas_overlay_register_cdc.sv','atlas_file_hps_windows.sv','atlas_file_board_authority.sv','atlas_file_board_services.sv'}
# Keep the already reviewed legacy fit source inventory frozen. The
# newer file-document reset/continuity modules are explicit opt-in
# additions of the document-v4 Map kit, not an implicit legacy update.
DOCUMENT_V4_ONLY={'atlas_board_key_reset.sv','atlas_fpga_continuity_guard.sv',
                  'atlas_native_doc_code_guard.sv','atlas_native_doc_hps_service.sv',
                  'atlas_native_doc_wire_scope.sv','atlas_native_doc_witness_cdc.sv',
                  'atlas_native_doc_witness_window.sv'}
EXCLUDE |= DOCUMENT_V4_ONLY
NATIVE_RTL = (
    'atlas_720_cell_coords.sv','atlas_720_classic_scanout.sv','atlas_720_display_mmio.sv',
    'atlas_720_display_select.sv','atlas_720_shared_display.sv','atlas_720_text_mode.sv',
    'atlas_854_burst_prefetch.sv','atlas_854_line_pool.sv','atlas_854_line_slot.sv',
    'atlas_854_pipeline.sv','atlas_854_progress.sv','atlas_854_scanout.sv','atlas_854_text_mmio.sv',
)
def source_paths(native=False):
    src={p.name:p for p in HW.glob('*.sv') if not p.name.startswith(('tb_', 'atlas_ne2000_', 'atlas_file_')) and p.name not in EXCLUDE}
    for p in (BOARD/'atlas_hps_ddr_board_top.sv',HW/'video_selftest/atlas_diag_hdmi_init.sv'):
        assert p.is_file() and p.name not in src
        src[p.name]=p
    if native:
        for name in NATIVE_RTL:
            p=HW/'experimental'/name
            assert p.is_file() and name not in src
            src[name]=p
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

WIDE_QPF=QPF.replace("atlas_hps_full_fit","atlas_hps_wide_fit")
def render_wide_qsf():
    return (render_qsf()
        .replace("# Review-only full Atlas+ source fit: external XSD absent; no programming.",
                 "# Review-only 720x480 Hack+ source fit: external XSD absent; no programming.")
        .replace("output_files_HPS_FULL","output_files_HPS_WIDE")
        .replace("atlas_hps_full_fit.sdc","atlas_hps_wide_fit.sdc")
        .replace("# First full profile is video-only, no PLL or external legacy audio.",
                 "# Wide video-only profile. Generate actual Cyclone V PLL using Quartus IP Catalog.\n"
                 "set_global_assignment -name QIP_FILE pll/atlas_pixel_pll.qip\n"
                 "set_parameter -name WIDE_720 1"))

def render_wide_sdc():
    return """# REVIEW-ONLY 720x480 timing intent. No programming approval.
# Derive the actual Cyclone V PLL clock; do NOT substitute an ideal source.
create_clock -name sys_clk -period 20.000 [get_ports CLOCK_50]
derive_pll_clocks
# The fitted PLL hierarchy is tool-dependent. Require exactly one derived
# clock from wide_pixel.pll and one target; reject missing/ambiguous clocks.
set candidates [get_clocks {*wide_pixel*pll*}]
if {[get_collection_size $candidates] != 1} {error "Atlas16 wide PLL clock missing or ambiguous; inspect report_clocks"}
foreach_in_collection candidate $candidates {
    set pll_period [get_clock_info -period $candidate]
    set pll_waveform [get_clock_info -waveform $candidate]
    set pll_target [get_clock_info -targets $candidate]
    set pll_name [get_clock_info -name $candidate]
}
if {abs($pll_period - 1000.0/27.0) > 0.010} {error "Atlas16 wide PLL is not 27 MHz"}
if {abs([lindex $pll_waveform 0]) > 0.10 || abs([lindex $pll_waveform 1]-[lindex $pll_waveform 0]-$pll_period/2.0) > 0.10} {error "Atlas16 wide PLL phase/duty differs from 0 degrees/50 percent"}
if {[get_collection_size $pll_target] != 1} {error "Atlas16 PLL target missing or ambiguous"}
# Forwarded clock is inverted in board RTL, not an unrelated virtual clock.
create_generated_clock -name hdmi_fwd -source $pll_target -master_clock $pll_name -divide_by 1 -invert [get_ports HDMI_TX_CLK]
# ADV7513 Rev B: setup 1.8ns + provisional 2ns board skew,
# hold 1.3ns + provisional 2ns board skew.
set hdmi_data [get_ports {HDMI_TX_D[*] HDMI_TX_DE HDMI_TX_HS HDMI_TX_VS}]
if {[get_collection_size $hdmi_data] != 27} {error "Incomplete HDMI data pin collection"}
set_output_delay -clock [get_clocks hdmi_fwd] -max 3.8 $hdmi_data
set_output_delay -clock [get_clocks hdmi_fwd] -min -3.3 $hdmi_data
derive_clock_uncertainty
# 50 and 27 MHz derive from one reference, but cross-domain data must
# satisfy the real CDC contracts. No broad exceptions. Review exact fitted
# synchronizers, bundles, recovery/removal, DDR timing and every PVT corner.
# This may initially report negative cross-domain slack; never waive it
# simply to obtain a green result. AV is intentionally not enabled.
"""

NATIVE_QPF=QPF.replace("atlas_hps_full_fit","atlas_hps_native_fit")
def render_native_qsf():
    q=(render_qsf()
        .replace("# Review-only full Atlas+ source fit: external XSD absent; no programming.",
                 "# Review-only native 720p AV Hack+ source fit; no programming.")
        .replace("output_files_HPS_FULL","output_files_HPS_NATIVE")
        .replace("atlas_hps_full_fit.sdc","atlas_hps_native_fit.sdc")
        .replace("# First full profile is video-only, no PLL or external legacy audio.",
                 "# Actual two Quartus IP PLLs required, plus atlas_native12x21.hex in project root.\n"
                 "set_global_assignment -name QIP_FILE pll/atlas_text_pixel_pll.qip\n"
                 "set_global_assignment -name QIP_FILE pll/atlas_audio_pll.qip\n"
                 "set_parameter -name NATIVE_720P 1")
        .replace("set_parameter -name ENABLE_HDMI_AUDIO 0","set_parameter -name ENABLE_HDMI_AUDIO 1"))
    q+='\n# One coherent video launch register per external data/control signal.\n'
    for port in ('HDMI_TX_HS','HDMI_TX_VS','HDMI_TX_DE',*(f'HDMI_TX_D[{i}]' for i in range(24))):
        q+=f'set_instance_assignment -name FAST_OUTPUT_REGISTER ON -to {port}\n'
    q+='\n# Native raster/MMIO source set; no test fixtures.\n'
    for n in NATIVE_RTL:q+=f'set_global_assignment -name SYSTEMVERILOG_FILE rtl/{n}\n'
    return q

def render_native_sdc():
    return """# REVIEW-ONLY: native 720p + 48kHz HDMI AV. Real TimeQuest evidence required.
create_clock -name sys_clk -period 20.000 [get_ports CLOCK_50]
derive_pll_clocks
# Scope both clocks to their respective FPGA PLL instances. HPS clocks
# are not substitutes. Check real fitted clock identity and waveform.
proc atlas_native_pll {pattern mhz tolerance} {
    set candidates [get_clocks $pattern]
    if {[get_collection_size $candidates] != 1} {error "Atlas16 missing/ambiguous PLL: $pattern"}
    foreach_in_collection candidate $candidates {
        set period [get_clock_info -period $candidate]
        set waveform [get_clock_info -waveform $candidate]
        set target [get_clock_info -targets $candidate]
        set name [get_clock_info -name $candidate]
    }
    if {abs($period - 1000.0/$mhz) > $tolerance} {error "Atlas16 unexpected PLL frequency: $name"}
    if {abs([lindex $waveform 0]) > 0.10 || abs([lindex $waveform 1]-[lindex $waveform 0]-$period/2.0) > 0.10} {error "Atlas16 PLL phase/duty mismatch: $name"}
    if {[get_collection_size $target] != 1} {error "Atlas16 PLL target missing/ambiguous: $name"}
    return [list $name $target]
}
lassign [atlas_native_pll {*native_pixel*PLL_OUTPUT_COUNTER|divclk} 74.25 0.002] pix_name pix_target
# Small PLL frequency tolerance for 48kHz nominal PCM; report actual
# MCLK and resulting sample rate. Do not substitute a logic clock.
lassign [atlas_native_pll {*av*PLL_OUTPUT_COUNTER|divclk} 12.288 0.050] aud_name aud_target
if {$pix_name eq $aud_name} {error "Atlas16 video/audio PLL clocks aliased"}
create_generated_clock -name hdmi_fwd -source $pix_target -master_clock $pix_name -divide_by 1 -invert [get_ports HDMI_TX_CLK]
set hdmi_data [get_ports {HDMI_TX_D[*] HDMI_TX_DE HDMI_TX_HS HDMI_TX_VS}]
if {[get_collection_size $hdmi_data] != 27} {error "Incomplete HDMI video port collection"}
# ADV7513 Rev B p.3: 1.8ns setup, 1.3ns hold, provisional +/-2ns PCB skew.
set_output_delay -clock [get_clocks hdmi_fwd] -max 3.8 $hdmi_data
set_output_delay -clock [get_clocks hdmi_fwd] -min -3.3 $hdmi_data
create_generated_clock -name hdmi_audio_mclk -source $aud_target -master_clock $aud_name -divide_by 1 [get_ports HDMI_MCLK]
# RTL I2S serializer: reset divider=0/BCLK=0, nominal first rising
# BCLK on second MCLK rising edge, falling on fourth. Data/LR change
# on falling BCLK only. Clock-enable and reset-phase paths must be
# reviewed in actual STA; keep conservative MCLK analysis, no waiver.
create_generated_clock -name hdmi_audio_sclk -source $aud_target -master_clock $aud_name -edges {3 7 11} [get_ports HDMI_SCLK]
set audio_data [get_ports {HDMI_I2S0 HDMI_LRCLK}]
if {[get_collection_size $audio_data] != 2} {error "Incomplete HDMI audio data port collection"}
# ADV7513 Rev B p.4: 2ns setup, 2ns hold for I2S and LRCLK.
# Provisional +/-2ns board skew envelope, to be verified on hardware.
set_output_delay -clock [get_clocks hdmi_audio_sclk] -max 4.0 $audio_data
set_output_delay -clock [get_clocks hdmi_audio_sclk] -min -4.0 $audio_data
derive_clock_uncertainty
# First full native fit: no broad groups, false paths or multicycle rules.
# Enumerate actual fitted CDC synchronizers and reset recovery endpoints,
# then constrain only the reviewed first-stage endpoints/bundle contracts.
# Report all corners, DDR, IO, clocks, unconstrained paths and ignored
# assignments. Negative slack or an ambiguous clock blocks programming.
"""

POINTER_QPF=NATIVE_QPF.replace("atlas_hps_native_fit","atlas_hps_native_pointer_fit")
def render_pointer_qsf():
    return (render_native_qsf()
        .replace("output_files_HPS_NATIVE","output_files_HPS_NATIVE_POINTER")
        .replace("atlas_hps_native_fit.sdc","atlas_hps_native_pointer_fit.sdc")
        .replace("set_parameter -name NATIVE_720P 1","set_parameter -name NATIVE_720P 1\nset_parameter -name NATIVE_POINTER 1\nset_parameter -name NATIVE_CURSOR 1")
        .replace("# Review-only native 720p AV Hack+ source fit; no programming.","# Review-only native desktop AV + pointer ABI 1.1 source fit; no programming."))
def render_pointer_sdc():
    return render_native_sdc()

def main():
    for name,content in [
        ('atlas_hps_full_fit.qsf',render_qsf()),('atlas_hps_full_fit.sdc',render_sdc()),('atlas_hps_full_fit.qpf',QPF),
        ('atlas_hps_wide_fit.qsf',render_wide_qsf()),('atlas_hps_wide_fit.sdc',render_wide_sdc()),('atlas_hps_wide_fit.qpf',WIDE_QPF),
        ('atlas_hps_native_fit.qsf',render_native_qsf()),('atlas_hps_native_fit.sdc',render_native_sdc()),('atlas_hps_native_fit.qpf',NATIVE_QPF),
        ('atlas_hps_native_pointer_fit.qsf',render_pointer_qsf()),('atlas_hps_native_pointer_fit.sdc',render_pointer_sdc()),('atlas_hps_native_pointer_fit.qpf',POINTER_QPF)
    ]:
        (BOARD/name).write_text(content)
if __name__=='__main__':main()
