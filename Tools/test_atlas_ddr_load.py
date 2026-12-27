#!/usr/bin/env python3
"""Four full VGA frames; synthetic native DDR latency plus all five masters."""
from pathlib import Path
import argparse,subprocess,tempfile
ROOT=Path(__file__).resolve().parents[1]

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--read-delay',type=int,default=4);p.add_argument('--wait-cycles',type=int,default=2,help='wide fixture: blocked cycles per seven, 0..6');p.add_argument('--wide',action='store_true',help='720x480 experimental 27 MHz profile');p.add_argument('--quantum',type=int,choices=(16,32),default=None);p.add_argument('--align-native',action='store_true',help='experimental 16-word aligned wide Q32');a=p.parse_args()
    if not 0<=a.read_delay<=128:p.error('synthetic read delay outside 0..128 cycles')
    if not 0<=a.wait_cycles<=6:p.error('synthetic wait window outside 0..6 cycles')
    if not a.wide and a.wait_cycles!=2:p.error('variable wait window is available only for --wide')
    quantum=a.quantum if a.quantum is not None else (32 if a.wide else 16)
    if a.align_native and (not a.wide or quantum!=32):p.error('native alignment requires --wide Q32')
    hw=ROOT/'Hardware';tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl';name='tb_vga_720_ddr_audio_sprite_pipeline' if a.wide else 'tb_vga_ddr_audio_sprite_pipeline'
    with tempfile.TemporaryDirectory() as d:
        out=Path(d)/'load.vvp'
        sources=sorted(x for x in hw.glob('*.sv') if not x.name.startswith('tb_'))
        extra=[f'-P{name}.WAIT_CYCLES={a.wait_cycles}',f'-P{name}.ALIGN_NATIVE={int(a.align_native)}'] if a.wide else []
        subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s',name,'-I',str(hw),f'-P{name}.READ_DELAY={a.read_delay}',f'-P{name}.QUANTUM={quantum}',*extra,'-o',str(out),*map(str,sources),str(hw/f'{name}.sv')],check=True)
        subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(out)],check=True)
if __name__=='__main__':main()
