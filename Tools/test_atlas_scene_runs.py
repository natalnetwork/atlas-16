"""Static text-run scene compression must preserve raster and DMA effects."""
import argparse,hashlib
from pathlib import Path
from atlas_desktop_demo import scene,render,draw_asm
from atlas_graphics_font import import_font
from test_atlas_scene_streamline import execute
from test_atlas_graphics_execute import A,B,SPAN
from build_atlas_os_boot import first_pass,second_pass
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser();p.add_argument("--font",required=True,type=Path);a=p.parse_args()
    f=import_font(a.font,size=14);cmds=scene(f,escape=True);runs=scene(f,escape=True,text_runs=True)
    wrapper='@DONE\nD=A\n@14048\nM=D\n@GFX_DEMO_DRAW\n0;JMP\n(DONE)\n@DONE\n0;JMP\n'
    drivers='\n'.join((ROOT/"Software/os"/n).read_text() for n in ("graphics_native_glyph.asm","graphics_native_clip.asm","graphics_native_fill.asm"))
    def assemble(commands):
        lines=(wrapper+draw_asm(commands,table=True)+'\n'+drivers).splitlines()
        labs=first_pass(lines);sym=labs.copy();rom=[int(w,2) for w in second_pass(lines,sym)];assert sym==labs
        return rom,labs
    old,lo=assemble(cmds);new,ln=assemble(runs)
    assert len(new)<=len(old)-400,(len(old),len(new),"static text runs must save at least 400 words")
    pix=render(cmds);expected=[(pix[i]<<8)|pix[i+1] for i in range(0,len(pix),2)]
    x,t1=execute(old,lo);y,t2=execute(new,ln)
    assert x.ram[14050]==y.ram[14050]==0 and x.starts==y.starts and x.writes==y.writes
    assert [y.writes[A+i] for i in range(SPAN)]==expected
    snap=y.writes.copy();y.ram[4096:6144]=[0xdead]*2048
    y,t3=execute(new,ln,y,target=1)
    assert [y.writes[B+i] for i in range(SPAN)]==expected and all(y.writes[k]==v for k,v in snap.items())
    for i in (1,2,17,100):
        x,_=execute(old,lo,error=i);y,_=execute(new,ln,error=i)
        assert x.ram[14050]==y.ram[14050]==4 and x.starts==y.starts==i and x.writes==y.writes
    print(f"PASS static text runs {len(cmds)} old draws / {len(runs)} records, {len(old)} -> {len(new)} words, {len(old)-len(new)} saved, {SPAN} exact words A/B, 4 DMA faults, {t1}/{t2}/{t3} instructions, raster {hashlib.sha256(pix).hexdigest()}")
if __name__=="__main__":main()
