"""Actual assembled streamlined scene vs legacy compact & independent pixels."""
from pathlib import Path
import argparse,hashlib
from atlas_desktop_demo import scene,render,draw_asm,Rect,GlyphDraw,W,H
from atlas_graphics_font import import_font
from test_atlas_graphics_execute import ExecutionModel,A,B,SPAN
from build_atlas_os_boot import first_pass,second_pass
ROOT=Path(__file__).resolve().parents[1]
def assemble(commands,streamline):
    wrapper='@DONE\nD=A\n@14048\nM=D\n@GFX_DEMO_DRAW\n0;JMP\n(DONE)\n@DONE\n0;JMP\n'
    s=wrapper+draw_asm(commands,compact=True,streamline=streamline)+'\n'+'\n'.join((ROOT/'Software/os'/n).read_text() for n in ('graphics_native_glyph.asm','graphics_native_clip.asm','graphics_native_fill.asm'))
    lines=s.splitlines();labels=first_pass(lines);symbols=labels.copy();rom=[int(v,2) for v in second_pass(lines,symbols)]
    assert symbols==labels
    return rom,labels
def execute(rom,labels,m=None,target=0,error=0):
    m=m or ExecutionModel(error_at=error)
    m.pc=0;m.error_at=error;m.ram[13721]=target;m.ram[13722]=2 if target==0 else 0;m.front=2 if target==0 else 0;m.ram[13747]=0
    # Deliberately poison potential cached inputs before every new entry.
    m.ram[13700:13705]=[65535]*5;m.ram[14000:14005]=[0xdead]*5;m.ram[14032:14048]=[0xdead]*16
    m.ram[14093]=0xdead
    for steps in range(5_000_000):
        m.step(rom[m.pc])
        if m.pc==labels["DONE"]:break
    else:raise AssertionError(("scene timeout",m.pc))
    assert m.ram[13744]==0 and m.events==0 and m.bank==0x400b
    return m,steps+1
def check(font):
    commands=scene(import_font(font,size=14),escape=True)
    old,lo=assemble(commands,False);new,ln=assemble(commands,True)
    assert len(new)<len(old)-2000,(len(old),len(new))
    pixels=render(commands);expected=[(pixels[i]<<8)|pixels[i+1] for i in range(0,len(pixels),2)]
    a,s1=execute(old,lo);b,s2=execute(new,ln)
    assert a.ram[14050]==b.ram[14050]==0 and a.writes==b.writes
    assert [b.writes[A+i] for i in range(SPAN)]==expected
    snapshot=b.writes.copy();b,s3=execute(new,ln,b,target=1)
    assert [b.writes[B+i] for i in range(SPAN)]==expected and all(b.writes[k]==v for k,v in snapshot.items())
    # Failed first/second/later DMA, no publication and exact writes.
    for at in (1,2,17):
        a,_=execute(old,lo,error=at);b,_=execute(new,ln,error=at)
        assert a.ram[14050]==b.ram[14050]==4 and a.starts==b.starts==at and a.writes==b.writes
    print(f"PASS {Path(font).name}: {len(commands)} draws, {len(old)} -> {len(new)} words, {len(old)-len(new)} saved; A/B exact {SPAN} words each, 3 error paths, {s1}/{s2}/{s3} instructions, raster SHA256 {hashlib.sha256(pixels).hexdigest()}")
def synthetic():
    r=(0b1001,0b1111,0b1001)+(0,)*13
    q=(0b01,)+(0,)*15
    cmds=[Rect(0,0,W,H,7),Rect(0,0,10,5,7),Rect(0,0,10,5,7),
          GlyphDraw(-1,5,4,3,1,r),GlyphDraw(4,5,4,3,1,r),
          Rect(1,2,3,4,255),GlyphDraw(7,5,4,3,1,r),
          GlyphDraw(7,8,2,1,0,q),GlyphDraw(850,479,4,3,255,r),
          Rect(850,478,8,4,1),Rect(0,0,0,1,0),GlyphDraw(-100,0,2,1,1,q)]
    old,lo=assemble(cmds,False);new,ln=assemble(cmds,True)
    a,_=execute(old,lo);b,_=execute(new,ln)
    assert a.ram[14050]==b.ram[14050]==0 and a.writes==b.writes and a.starts==b.starts
    total=a.starts
    for i in range(1,total+1):
        a,_=execute(old,lo,error=i);b,_=execute(new,ln,error=i)
        assert a.ram[14050]==b.ram[14050]==4 and a.writes==b.writes and a.starts==b.starts==i
    print(f"PASS synthetic repeated geometry/masks, clipped and empty draws; {total} injected DMA failure positions equivalent")
def main():
    p=argparse.ArgumentParser();p.add_argument("--font",required=True,type=Path);p.add_argument("--skip-synthetic",action="store_true");a=p.parse_args()
    check(a.font)
    if not a.skip_synthetic:synthetic()
if __name__=="__main__":main()
