#!/usr/bin/env python3
"""Actual protected native video after CPU-only HPS ROM reload."""
from pathlib import Path
import subprocess,tempfile,sys
ROOT=Path(__file__).resolve().parents[1]
def main():
    hw=ROOT/'Hardware';exp=hw/'experimental';tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl'
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        present=(ROOT/'Software/os/graphics_native_present.asm').read_text()
        init=(ROOT/'Software/os/graphics_native_init.asm').read_text()
        wrappers={
            'present':'''@13721
M=0
@2
D=A
@13722
M=D
@13744
M=1
@FIRST_DONE
D=A
@13745
M=D
@GFX_NATIVE_PRESENT
0;JMP
(FIRST_DONE)
@13760
M=1
(FIRST_STOP)
@FIRST_STOP
0;JMP
'''+present,
            'init':'''@13760
M=0
@INIT_DONE
D=A
@13745
M=D
@GFX_NATIVE_INIT
0;JMP
(INIT_DONE)
@2
D=A
@13760
M=D
(INIT_STOP)
@INIT_STOP
0;JMP
'''+init+'\n'+present}
        counts={}
        for name,content in wrappers.items():
            asm=d/(name+'.asm');out=d/(name+'.hack');asm.write_text(content)
            subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(asm),'-o',str(out)],check=True)
            rom=[int(w,2) for w in out.read_text().splitlines()];counts[name]=len(rom)
            (d/(name+'.hex')).write_text(''.join(f'{w:04x}\n' for w in rom))
        sources=[*sorted(x for x in hw.glob('*.sv') if not x.name.startswith('tb_')),*sorted(exp.glob('atlas_*.sv'))]
        top='tb_atlas_native_graphics_init';exe=d/'init.vvp'
        subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-I',str(hw),'-s',top,
                        f'-P{top}.PRESENT_WORDS={counts["present"]}',f'-P{top}.INIT_WORDS={counts["init"]}',f'-P{top}.FONT_FILE="{exp/"atlas_native12x21.hex"}"',
                        '-o',str(exe),*map(str,sources),str(exp/(top+'.sv'))],check=True)
        subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=1500)
if __name__=='__main__':main()
