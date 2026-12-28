#!/usr/bin/env python3
"""Guest assembly rectangle clip and relative bank address on the Hack CPU."""
from pathlib import Path
import random,tempfile,subprocess,sys
from hack_ref import Hack
ROOT=Path(__file__).resolve().parents[1]
BASE=13700
class BoundedHack(Hack):
    def write(self,address,value):
        assert BASE+5<=address<=BASE+14,f'out-of-scratch write {address}'
        super().write(address,value)
def reference(values):
    x,y,w,h,c=values
    if w>32767 or h>32767 or c>255:return (2,0,0,0,0,0,0,0)
    x0,y0=max(0,x),max(0,y)
    x1,y1=min(854,x+w),min(480,y+h)
    if x1<=x0 or y1<=y0:return (1,0,0,0,0,0,0,0)
    offset=y0*427+x0//2
    return (0,x0,y0,x1-x0,y1-y0,offset//4096,offset%4096,x0%2)
def main():
    rng=random.Random(854)
    cases=[(0,0,854,480,255),(853,479,1,1,0),(852,479,32767,32767,154),
           (505,9,4,2,175),(506,9,4,2,175),(-3,-5,19,22,3),
           (-32768,-32768,32767,32767,0),(32767,32767,32767,32767,0),
           (0,0,0,480,1),(0,0,854,0,2),(-1,0,1,1,0),(-1,0,2,1,0),
           (854,0,1,1,0),(0,480,1,1,0),(1,1,32768,1,1),(1,1,1,65535,1),(0,0,1,1,256),
           (-32768,0,65535,1,1),(0,0,0,0,65535)]
    for _ in range(200):
        cases.append((rng.randrange(-1200,1000),rng.randrange(-600,600),rng.randrange(3500),rng.randrange(2500),rng.randrange(256)))
    for _ in range(60):
        cases.append((rng.randrange(-32768,32768),rng.randrange(-32768,32768),rng.randrange(65536),rng.randrange(65536),rng.randrange(65536)))
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);asm=d/'clip.asm'
        asm.write_text('@GFX_DONE\nD=A\n@13705\nM=D\n@GFX_NATIVE_CLIP\n0;JMP\n(GFX_DONE)\n@GFX_DONE\n0;JMP\n'+(ROOT/'Software/os/graphics_native_clip.asm').read_text())
        out=d/'clip.hack';subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(asm),'-o',str(out)],check=True)
        rom=[int(x,2) for x in out.read_text().splitlines()]
        (d/'clip.hex').write_text(''.join(f'{x:04x}\n' for x in rom))
        rows=[];max_steps=0
        for case in cases:
            inputs=tuple(x&65535 for x in case);expected=reference(case)
            cpu=BoundedHack();cpu.ram[BASE:BASE+15]=[*inputs,*([0xface]*10)]
            for i in range(18000):
                cpu.step(rom[cpu.pc])
                if cpu.pc==6:break
            else:raise AssertionError(('timeout',case,cpu.pc))
            assert tuple(cpu.ram[BASE+6:BASE+14])==expected,(case,expected,cpu.ram[BASE+6:BASE+14])
            assert tuple(cpu.ram[BASE:BASE+5])==inputs
            max_steps=max(max_steps,i+1);rows.append((*inputs,*expected))
        assert max_steps<=500, f'native clip helper exceeds 500 retired-instruction budget: {max_steps}'
        print(f'PASS {len(cases)} actual guest assembly clip/address reference cases, max {max_steps} retired instructions',flush=True)
        # RTL CPU uses the same ROM, but an independent RAM fixture.
        (d/'cases.hex').write_text(''.join(' '.join(f'{v:04x}' for v in row)+'\n' for row in rows))
        hw=ROOT/'Hardware';tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl';exe=d/'clip.vvp'
        subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_native_graphics_clip',
                        f'-Ptb_atlas_native_graphics_clip.ROM_WORDS={len(rom)}',f'-Ptb_atlas_native_graphics_clip.CASES={len(cases)}','-o',str(exe),str(hw/'hack_cpu.sv'),str(hw/'tb_atlas_native_graphics_clip.sv')],check=True)
        subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True)
if __name__=='__main__':main()
