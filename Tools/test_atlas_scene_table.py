"""Static ROM-owned scene table compared to streamlined scene on Hack CPU."""
import argparse,hashlib
from pathlib import Path
from atlas_desktop_demo import scene,render,draw_asm
from atlas_graphics_font import import_font
from test_atlas_scene_streamline import assemble,execute
from test_atlas_graphics_execute import A,B,SPAN
from build_atlas_os_boot import first_pass,second_pass
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser();p.add_argument("--font",required=True,type=Path);p.add_argument("--legacy-red",action="store_true");a=p.parse_args()
    cmds=scene(import_font(a.font,size=14),escape=True);old,lo=assemble(cmds,True)
    wrapper='@DONE\nD=A\n@14048\nM=D\n@GFX_DEMO_DRAW\n0;JMP\n(DONE)\n@DONE\n0;JMP\n'
    s=wrapper+(draw_asm(cmds,streamline=True) if a.legacy_red else draw_asm(cmds,table=True))+'\n'+'\n'.join((ROOT/"Software/os"/n).read_text() for n in ("graphics_native_glyph.asm","graphics_native_clip.asm","graphics_native_fill.asm"))
    labels=first_pass(s.splitlines());sym=labels.copy();new=[int(w,2) for w in second_pass(s.splitlines(),sym)];assert sym==labels
    assert len(new)<len(old)-900,(len(old),len(new),"scene table must reduce resident ROM")
    if not a.legacy_red:
        # New initialization must avoid one store instruction pair per zero.
        assert "(GFX_TABLE_CLEAR)" in s and "(GFX_TABLE_CLEAR_DONE)" in s
        if a.font.name=="FreeSans.ttf":assert len(new)<=4692,(len(new),"scene table bulk clear must save at least 450 reference words")
    x,t1=execute(old,lo);y,t2=execute(new,labels);pix=render(cmds);expected=[(pix[i]<<8)|pix[i+1] for i in range(0,len(pix),2)]
    assert y.ram[14050]==0 and x.writes==y.writes and [y.writes[A+i] for i in range(SPAN)]==expected
    # Rebuild from poisoned table on second entry, preserve original front.
    snap=y.writes.copy();y.ram[4096:6144]=[0xdead]*2048
    y,t3=execute(new,labels,y,target=1)
    assert [y.writes[B+i] for i in range(SPAN)]==expected and all(y.writes[k]==v for k,v in snap.items())
    for i in (1,2,17):
        x,_=execute(old,lo,error=i);y,_=execute(new,labels,error=i)
        assert x.ram[14050]==y.ram[14050]==4 and x.starts==y.starts==i and x.writes==y.writes
    print(f"PASS ROM-owned table scene {len(cmds)} draws; {len(old)} -> {len(new)} words, saved {len(old)-len(new)}, {SPAN} exact words A/B, 3 error paths, {t1}/{t2}/{t3} instructions, raster {hashlib.sha256(pix).hexdigest()}")
if __name__=="__main__":main()
