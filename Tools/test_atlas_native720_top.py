#!/usr/bin/env python3
"""Actual core + guarded DDR model and guest ROM, not a physical test."""
from pathlib import Path
import tempfile,subprocess,sys,argparse
root=Path(__file__).resolve().parents[1];hw=root/'Hardware';exp=hw/'experimental'
tool=root.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl'
p=argparse.ArgumentParser();p.add_argument("--sys-hz",type=int,choices=(45_000_000,50_000_000),default=50_000_000);a=p.parse_args()
with tempfile.TemporaryDirectory() as td:
    d=Path(td)
    subprocess.run([sys.executable,str(root/'Software/tools/hackasm.py'),str(root/'Tools/atlas_native720_top_probe.asm'),'-o',str(d/'probe.hack')],check=True)
    words=(d/'probe.hack').read_text().splitlines()
    (d/'probe.hex').write_text(''.join(f'{int(w,2):04x}\n' for w in words))
    sources=[*sorted(x for x in hw.glob('*.sv') if not x.name.startswith('tb_')),*sorted(exp.glob('atlas_*.sv'))]
    top='tb_atlas_native720_top';exe=d/'native.vvp'
    subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-I',str(hw),'-s',top,f'-P{top}.ROM_WORDS={len(words)}',f'-P{top}.SYS_HZ={a.sys_hz}',
                    f'-P{top}.FONT_FILE="{exp/"atlas_native12x21.hex"}"','-o',str(exe),*map(str,sources),str(exp/(top+'.sv'))],check=True)
    subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=900)
