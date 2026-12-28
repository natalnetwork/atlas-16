#!/usr/bin/env python3
"""Compile local diagnostic fixtures; validate board wrapper against real Qsys port declarations."""
from pathlib import Path
import re,sys,subprocess,tempfile,argparse
ROOT=Path(__file__).resolve().parents[1]

def declarations(source,module):
    s=re.sub(r'/\*.*?\*/|//[^\n]*','',source,flags=re.S)
    head=re.search(r'\bmodule\s+'+re.escape(module)+r'\s*(?:#\s*\([^()]*\)\s*)?\((.*?)\)\s*;',s,re.S)
    assert head is not None, module
    ports={}
    direction=None;width=None
    for token in head[1].split(','):
        t=token.strip();m=re.fullmatch(r'(?:(input|output|inout)\s+(?:wire|logic|reg)\s*(\[\s*\d+:\d+\s*\])?\s*)?(\w+)',t)
        assert m,t
        if m[1]:direction=m[1];width=abs(int(m[2].split(':')[0].strip('[ '))-int(m[2].split(':')[1].strip('] ')))+1 if m[2] else 1
        assert direction and m[3] not in ports,t;ports[m[3]]=(direction,width)
    return ports

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('actual_generated_v',type=Path);args=p.parse_args()
    hw=ROOT/'Hardware';board=hw/'hps_ddr_selftest';qsf=(board/'hps_ddr_diag.qsf').read_text();real=declarations(args.actual_generated_v.read_text(),'atlas_ddr_hps');wrapper=(board/'atlas_hps_ddr_board_diag_top.sv').read_text();outer=declarations(wrapper,'atlas_hps_ddr_board_diag_top')
    inst=re.search(r'atlas_ddr_hps\s+hps_sys\s*\((.*?)\)\s*;',wrapper,re.S)[1]
    actual=re.findall(r'\.(\w+)\s*\(([^()]*)\)',inst);mapping=dict(actual)
    assert len(actual)==len(mapping)==len(real)==99 and set(mapping)==set(real),(set(real)-set(mapping),set(mapping)-set(real))
    stage=(hw/'hack_top_a.sv').read_text();base=re.findall(r'\.(memory_\w+|hps_0_hps_io_\w+)\s*\(([^)]*)\)',stage)
    assert len(base)==64
    for name,value in base:
        assert mapping[name].strip()==value.strip(),(name,mapping[name],value)
        signal=value.split('[')[0].strip();d,w=outer[signal]
        if '[' in value:w=1
        assert (d,w)==real[name],(name,outer[signal],real[name])
    pins={n:p for p,n in re.findall(r'^set_location_assignment PIN_(\w+) -to (\S+)$',qsf,re.M)}
    full=(hw/'sdram_selftest/xsd_full_diag.qsf').read_text()
    expected={n:p for p,n in re.findall(r'^set_location_assignment PIN_(\w+) -to (\S+)$',full,re.M) if not n.startswith('SDRAM_')}
    assert pins==expected and len(pins)==38 and len(set(pins.values()))==38
    for n in pins:assert f'IO_STANDARD "3.3-V LVTTL" -to {n}' in qsf
    hps_lines=lambda t:[l for l in t.splitlines() if l.startswith('set_instance_assignment ') and ' -to HPS_' in l]
    assert hps_lines(qsf)==hps_lines((hw/'stage_a/hack.qsf').read_text()) and len(hps_lines(qsf))==304
    assert 'SDRAM_' not in qsf and 'AS INPUT TRI-STATED' in qsf
    fullpath=hw/'hps_ddr_board/atlas_hps_ddr_board_top.sv'
    fullwrapper=fullpath.read_text()
    fullouter=declarations(fullwrapper,'atlas_hps_ddr_board_top')
    fullinst=re.search(r'atlas_ddr_hps\s+hps_sys\s*\((.*?)\)\s*;',fullwrapper,re.S)[1]
    fullactual=re.findall(r'\.(\w+)\s*\(([^()]*)\)',fullinst)
    fullmapping=dict(fullactual)
    assert len(fullactual)==len(fullmapping)==len(real)==99 and fullmapping==mapping
    for name,value in base:
        signal=value.split('[')[0].strip();d,w=fullouter[signal]
        if '[' in value:w=1
        assert (d,w)==real[name],(name,fullouter[signal],real[name])
    assert not any(n.startswith('SDRAM_') for n in fullouter)
    for n in ('HDMI_MCLK','HDMI_SCLK','HDMI_LRCLK','HDMI_I2S0'):assert fullouter[n]==('output',1)
    assert 'HPS_BOOT_HALT(1)' in fullwrapper and 'USE_HPS_DDR(1)' in fullwrapper
    print('PASS full-board source: identical 99 HPS connections and 64 hard-I/O bindings; no exposed XSD ports',flush=True)
    print('PASS 99 actual generated ports, 64 reused HPS bindings, 38 exact FPGA pins, 304 HPS electrical assignments',flush=True)
    tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl';base=[hw/x for x in ['atlas_hps_ddr_backend.sv','atlas_hps_ddr_guard.sv','atlas_ddr_host_control.sv','atlas_ddr_client_bridge.sv','atlas_hps_ddr_diag_core.sv','atlas_xsd_full_memtest.sv','atlas_video_clock.sv','atlas_diag_snapshot.sv','atlas_xsd_memtest_screen.sv','video_selftest/atlas_diag_hdmi_init.sv']]
    with tempfile.TemporaryDirectory() as d:
        d=Path(d)
        for name in ('tb_ddr_host_control','tb_ddr_diag_core'):
            out=d/(name+'.vvp');subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s',name,'-o',str(out),*map(str,base),str(hw/(name+'.sv'))],check=True);subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(out)],check=True)
        # Real guard/backend/bridge with separate clock qualification.
        name='tb_hps_wide_clock'
        out=d/(name+'.vvp')
        subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s',name,'-o',str(out),
          *map(str,base),str(fullpath),str(hw/(name+'.sv'))],check=True)
        subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(out)],check=True)
        # Private stub from the actual port declarations only; no vendor
        # RTL simulation, no public generated-IP file, no FPGA fit claim.
        stub=d/'atlas_ddr_hps_stub.v';stub.write_text('module atlas_ddr_hps(\n'+',\n'.join(f'{direction} wire '+(f'[{width-1}:0] ' if width>1 else '')+name for name,(direction,width) in real.items())+'\n); endmodule\n')
        compile=subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s','atlas_hps_ddr_board_diag_top','-o',str(d/'board.vvp'),str(stub),str(board/'atlas_hps_ddr_board_diag_top.sv'),*map(str,base)],text=True,capture_output=True,check=True)
        assert not re.search(r'Port \d+ .*expects|not a port|Padding|Pruning',compile.stderr),compile.stderr
        print('PASS board wrapper elaborates against exact generated-interface stub; NOT Quartus fitting')
        sources=sorted(x for x in hw.glob('*.sv') if not x.name.startswith('tb_'))
        compile=subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-I',str(hw),'-DATLAS_BEHAVIORAL_XSD_PHY','-s','atlas_hps_ddr_board_top','-o',str(d/'full-board.vvp'),str(stub),str(fullpath),*map(str,sources),str(hw/'video_selftest/atlas_diag_hdmi_init.sv')],text=True,capture_output=True,check=True)
        assert not re.search(r'Port \d+ .*expects|not a port|Padding|Pruning',compile.stderr),compile.stderr
        print('PASS full board source elaborates with actual generated-interface stub; NO full board FPGA fit')
        compile=subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-I',str(hw),'-DATLAS_BEHAVIORAL_XSD_PHY','-s','atlas_hps_ddr_board_top','-Patlas_hps_ddr_board_top.ENABLE_HDMI_AUDIO=1','-o',str(d/'full-board-av.vvp'),str(stub),str(fullpath),*map(str,sources),str(hw/'video_selftest/atlas_diag_hdmi_init.sv'),str(hw/'sim/atlas_audio_pll_fixture.sv')],text=True,capture_output=True,check=True)
        assert not re.search(r'Port \d+ .*expects|not a port|Padding|Pruning',compile.stderr),compile.stderr
        print('PASS optional AV board source elaborates with generated HPS interface and explicit simulation-only PLL fixture; NO real PLL or fit')
        compile=subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-I',str(hw),'-DATLAS_BEHAVIORAL_XSD_PHY',
            '-s','atlas_hps_ddr_board_top','-Patlas_hps_ddr_board_top.WIDE_720=1','-o',str(d/'full-board-wide.vvp'),
            str(stub),str(fullpath),*map(str,sources),str(hw/'video_selftest/atlas_diag_hdmi_init.sv'),str(hw/'sim/atlas_pixel_pll_fixture.sv')],
            text=True,capture_output=True,check=True)
        assert not re.search(r'Port \d+ .*expects|not a port|Padding|Pruning',compile.stderr),compile.stderr
        print('PASS 720x480 board source elaborates with exact HPS interface and simulation-only pixel PLL fixture; NO real PLL or fit')
        native_sources=sorted((hw/'experimental').glob('atlas_*.sv'))
        for av in (0,1):
            compile=subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-I',str(hw),'-DATLAS_BEHAVIORAL_XSD_PHY',
              '-s','atlas_hps_ddr_board_top','-Patlas_hps_ddr_board_top.NATIVE_720P=1',f'-Patlas_hps_ddr_board_top.ENABLE_HDMI_AUDIO={av}',
              '-o',str(d/f'full-board-native-{av}.vvp'),str(stub),str(fullpath),*map(str,sources),*map(str,native_sources),
              str(hw/'video_selftest/atlas_diag_hdmi_init.sv'),str(hw/'sim/atlas_text_pixel_pll_fixture.sv'),
              str(hw/'sim/atlas_audio_pll_fixture.sv')],text=True,capture_output=True,check=True)
            assert not re.search(r'Port \d+ .*expects|not a port|Padding|Pruning',compile.stderr),compile.stderr
            print(f'PASS native 720p board AV={av} source elaboration with actual HPS port contract and simulation PLLs; NOT fit')
if __name__=='__main__':main()
