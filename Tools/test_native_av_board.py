#!/usr/bin/env python3
"""Actual wrapper + CPU + guarded fixture + AV/pixel pins.
Requires owner-supplied generated Qsys HDL for the port declarations ONLY.
No Quartus/real HPS hardware is used.
"""
from pathlib import Path
import argparse,re,shutil,subprocess,sys,tempfile
from test_hps_ddr_board import declarations
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('actual_generated_v',type=Path);a=p.parse_args()
    hw=ROOT/'Hardware';exp=hw/'experimental';tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl'
    ports=declarations(a.actual_generated_v.read_text(),'atlas_ddr_hps')
    assert len(ports)==99
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);stub=d/'fixture.sv'
        stub.write_text('module atlas_ddr_hps(\n'+',\n'.join(f'{direction} wire '+(f'[{width-1}:0] ' if width>1 else '')+name for name,(direction,width) in ports.items())+'\n);\n'+(hw/'sim/atlas_ddr_hps_board_fixture.svh').read_text()+'\nendmodule\n')
        prog=d/'probe.asm';prog.write_text('// generic signed square PCM register test\n@4\nD=A\n@25344\nM=D\n@1\nD=A\n@25345\nM=D\n'+(ROOT/'Tools/atlas_native720_top_probe.asm').read_text())
        subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(prog),'-o',str(d/'probe.hack')],check=True)
        words=(d/'probe.hack').read_text().splitlines()
        (d/'probe.hex').write_text(''.join(f'{int(x,2):04x}\n' for x in words))
        shutil.copyfile(exp/'atlas_native12x21.hex',d/'atlas_native12x21.hex')
        sources=[*sorted(x for x in hw.glob('*.sv') if not x.name.startswith('tb_')),*sorted(exp.glob('atlas_*.sv')),
                 hw/'hps_ddr_board/atlas_hps_ddr_board_top.sv',hw/'video_selftest/atlas_diag_hdmi_init.sv',
                 hw/'hps_extended/atlas_hps_avalon_agent.sv',hw/'sim/atlas_text_pixel_pll_fixture.sv',hw/'sim/atlas_audio_pll_fixture.sv']
        top='tb_atlas_hps_native_av_board';exe=d/'native.vvp'
        r=subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-DATLAS_BEHAVIORAL_XSD_PHY','-I',str(hw),'-s',top,
                          f'-P{top}.ROM_WORDS={len(words)}','-o',str(exe),str(stub),*map(str,sources),str(hw/(top+'.sv'))],capture_output=True,text=True)
        if r.returncode or re.search(r'Port \d+ .*expects|not a port|Padding|Pruning',r.stderr):raise RuntimeError(r.stderr)
        subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=900)
if __name__=='__main__':main()
