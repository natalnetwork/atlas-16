#!/usr/bin/env python3
"""SDK source to actual native ATX interpreter, trusted drawing, DDR and pixels."""
from pathlib import Path
import argparse,struct,subprocess,tempfile,sys
from atlas_api_rom import enable_graphics_stage
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Software/sdk'))
from atlas_python import compile_source
from atlas_basic import compile_source as compile_basic
def main():
    cli=argparse.ArgumentParser();cli.add_argument("--loop",action="store_true");args=cli.parse_args()
    hw=ROOT/'Hardware';exp=hw/'experimental';tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl'
    py='import atlasos\natlasos.gfx_clear(3)\natlasos.fill_rect(101,100,7,4,224)\natlasos.present()\nprint("GRAPHICS OK")\nexit(42)'
    basic='GFXCLEAR 3\nFILLRECT 101,100,7,4,224\nPRESENT\nPRINT "GRAPHICS OK"\nEXIT 42'
    if args.loop:
        from atlas_c import compile_source as compile_c
        py=(ROOT/'Software/sdk/BARDEMO.py').read_text()
        basic=(ROOT/'Software/sdk/BARDEMO.BAS').read_text()
        good=compile_source(py,graphics=True)
        assert good==compile_basic(basic,graphics=True)==compile_c((ROOT/'Software/sdk/BARDEMO.c').read_text(),graphics=True)
    else:
        good=compile_source(py,graphics=True);assert good==compile_basic(basic,graphics=True)
    bad=compile_source('import atlasos\natlasos.gfx_clear(3)\nexit(42)',graphics=True)
    stage=enable_graphics_stage((ROOT/'Software/os/atx.asm').read_text(),(ROOT/'Software/os/atx_graphics_stage.asm').read_text())
    wrapper='''@STAGED
D=A
@9216
M=D
@ATX_RUN
0;JMP
(STAGED)
@DONE
D=A
@13762
M=D
@GFX_NATIVE_EXECUTE
0;JMP
(DONE)
@13760
M=1
(STOP)
@STOP
0;JMP
'''
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);src=d/'api.asm'
        src.write_text(wrapper+stage+'\n'+'\n'.join((ROOT/'Software/os'/n).read_text() for n in ('graphics_native_clip.asm','graphics_native_fill.asm','graphics_native_present.asm','graphics_native_execute.asm')))
        out=d/'api.hack';subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(src),'-o',str(out)],check=True)
        rom=[int(w,2) for w in out.read_text().splitlines()]
        (d/'api.hex').write_text(''.join(f'{w:04x}\n' for w in rom))
        files=[]
        for name,data in [('bad',bad),('good',good)]:
            words=struct.unpack(f'<{len(data)//2}H',data);files.append(len(words))
            (d/(name+'.hex')).write_text(''.join(f'{w:04x}\n' for w in words))
        sources=[*sorted(x for x in hw.glob('*.sv') if not x.name.startswith('tb_')),*sorted(exp.glob('atlas_*.sv'))]
        top='tb_atlas_native_graphics_api';exe=d/'api.vvp'
        subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-I',str(hw),'-s',top,
                        f'-P{top}.ROM_WORDS={len(rom)}',f'-P{top}.BAD_WORDS={files[0]}',f'-P{top}.GOOD_WORDS={files[1]}',f'-P{top}.FONT_FILE="{exp/"atlas_native12x21.hex"}"',f"-P{top}.LOOP_PROFILE={int(args.loop)}",
                        '-o',str(exe),*map(str,sources),str(exp/(top+'.sv'))],check=True)
        subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=1500)
if __name__=='__main__':main()
