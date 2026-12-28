"""Actual Hack font loader and glyph adapter with independent mask/raster oracle."""
from pathlib import Path
import struct,argparse
from atlas_graphics_font import import_font
from atlas_atx3_gui_font import encode_font,decode_font,WORDS,BANKS
from test_atlas_graphics_execute import ExecutionModel,A,B,SPAN
from atlas_desktop_demo import GlyphDraw,render
from atlas_atx3_banked import ROOT,first_pass,second_pass

class FontCPU(ExecutionModel):
    def __init__(self):
        super().__init__();self.ram[20]=2;self.ram[3000]=0;self.ram[3001]=0
        self.fonts={b:[0xdead]*4096 for b in BANKS};self.initial=self.bank
        self.reads=0;self.font_writes=0;self.select_fail=None;self.corrupt_write=None
    def read(self,a):
        a&=32767
        if 28672<=a<=32767 and self.bank&0x3fff in BANKS:
            b=self.bank&0x3fff
            if self.ram[3000]==1 and b==BANKS[self.ram[3001]]:assert self.bank&0x4000
            assert a-28672<WORDS
            self.reads+=1;return self.fonts[b][a-28672]
        return super().read(a)
    def write(self,a,v):
        a&=32767;v&=65535
        if a==0x6430:
            if self.select_fail==v:self.select_fail=None;return
        if 28672<=a<=32767 and self.bank&0x3fff in BANKS:
            b=self.bank&0x3fff;assert not self.bank&0x4000
            assert self.ram[3000]!=1 or b!=BANKS[self.ram[3001]]
            off=a-28672;assert off<WORDS
            self.font_writes+=1;self.fonts[b][off]=v^(1 if off==self.corrupt_write else 0);return
        super().write(a,v)

def assembled():
    src=["(RETURN)","@RETURN","0;JMP"]+sum([(ROOT/"Software/os"/x).read_text().splitlines() for x in ("atx3_gui_font.asm","graphics_native_glyph.asm","graphics_native_clip.asm","graphics_native_fill.asm")],[])
    labels=first_pass(src);sym=labels.copy();rom=[int(w,2) for w in second_pass(src,sym)];assert sym==labels,(sym.keys()-labels.keys())
    return rom,labels

def run(cpu,rom,labels,entry,max_steps=1000000):
    cpu.pc=labels[entry]
    for i in range(max_steps):
        cpu.step(rom[cpu.pc])
        if cpu.pc==labels["RETURN"]:return i+1
    raise AssertionError((entry,cpu.pc))

def load(cpu,rom,labels,raw,want,*,marker=2,fs=12):
    active=cpu.ram[3001];ready=cpu.ram[3000];old_bank=cpu.bank;old=cpu.fonts[BANKS[active]][:]
    cpu.ram[20]=marker;cpu.ram[44]=fs;cpu.ram[131]=len(raw)
    cpu.ram[4096:6144]=struct.unpack("<2048H",raw[:4096].ljust(4096,b"\0"))
    before=cpu.ram[4096:6144];n=cpu.font_writes
    cpu.ram[3002]=labels["RETURN"];c=run(cpu,rom,labels,"ATX3_FONT_LOAD")
    assert cpu.ram[3003]==want,(cpu.ram[3003],want)
    assert cpu.ram[4096:6144]==before
    if want!=3:assert cpu.bank==old_bank
    if ready==1:assert cpu.fonts[BANKS[active]]==old
    if want==1:
        assert cpu.ram[3000]==1 and cpu.ram[3001]==(1-active if ready==1 else 0)
        assert cpu.fonts[BANKS[cpu.ram[3001]]][:WORDS]==list(struct.unpack(f"<{WORDS}H",raw))
        assert cpu.font_writes==n+WORDS
    else:assert cpu.ram[3000:3002]==[ready,active]
    return c

def draw(cpu,rom,labels,code,x,y,col,want=0):
    before=cpu.bank
    cpu.ram[3020]=labels["RETURN"];cpu.ram[3022:3026]=[code,x,y,col]
    c=run(cpu,rom,labels,"ATX3_FONT_GLYPH")
    assert cpu.ram[3021]==want,(code,cpu.ram[3021],want)
    assert cpu.bank==before
    return c

def main():
    a=argparse.ArgumentParser();a.add_argument("--font",required=True,type=Path);args=a.parse_args()
    pack=import_font(args.font,size=14,codepoints=range(32,127));raw=encode_font(pack);font=decode_font(raw)
    assert len(raw)==WORDS*2 and font==pack.glyphs
    rom,l=assembled();m=FontCPU();cycles=count=0
    cycles+=load(m,rom,l,raw,1);count+=1
    # Every malformed header, bounds, signed metrics, rows and padding.
    for off,value in [(0,0),(1,0),(2,2),(3,31),(4,94),(5,20),(6,0),(6,17),(7,0),(7,33),
                      (8,0),(8,17),(9,0),(9,17),(10,17),(10,65519),(11,17),(11,65519),(12,0),(12,33),
                      (13,65535),(14,1)]:
        bad=bytearray(raw);struct.pack_into("<H",bad,off*2,value)
        if bad==raw:continue
        try:decode_font(bytes(bad))
        except ValueError:pass
        else:raise AssertionError((off,value,"oracle should reject"))
        n=m.font_writes;cycles+=load(m,rom,l,bytes(bad),2);assert m.font_writes==n;count+=1
    for bad,marker,fs in ((raw[:-1],2,12),(raw+b"\0\0",2,12),(raw,1,12),(raw,2,4)):
        n=m.font_writes;cycles+=load(m,rom,l,bad,2,marker=marker,fs=fs);assert m.font_writes==n;count+=1
    m.corrupt_write=7;cycles+=load(m,rom,l,raw,2);count+=1;m.corrupt_write=None
    m.select_fail=BANKS[1-m.ram[3001]];cycles+=load(m,rom,l,raw,2);count+=1
    cycles+=load(m,rom,l,raw,1);count+=1
    # Actual native glyph driver on a blank independent raster. All 95 masks,
    # including blank space, negative bearings and clipped screen edges.
    m.ram[13721]=0;m.ram[13722]=2;m.ram[13747]=0;m.front=2
    m.writes={A+i:0 for i in range(SPAN)}
    cmds=[]
    for i,code in enumerate(range(32,127)):
        x=10+(i%15)*50;y=20+(i//15)*28;col=(i*17+1)&255
        cycles+=draw(m,rom,l,code,x,y,col)
        g=pack.glyphs[code];assert m.ram[3026]==g.advance
        cmds.append(GlyphDraw(x+g.left,y+g.top,g.width,g.height,col,g.rows));count+=1
    for code,x,y,col in ((65,0,0,240),(71,851,479,255),(106,0,100,34)):
        cycles+=draw(m,rom,l,code,x,y,col);g=pack.glyphs[code]
        cmds.append(GlyphDraw(x+g.left,y+g.top,g.width,g.height,col,g.rows));count+=1
    pixels=bytearray(854*480)
    for cmd in cmds:
        for dy,rowbits in enumerate(cmd.rows[:cmd.h]):
            for dx in range(cmd.w):
                if rowbits>>dx&1 and 0<=cmd.x+dx<854 and 0<=cmd.y+dy<480:
                    pixels[(cmd.y+dy)*854+cmd.x+dx]=cmd.color
    assert [m.writes[A+i] for i in range(SPAN)]==[(pixels[i]<<8)|pixels[i+1] for i in range(0,len(pixels),2)]
    old=m.writes.copy()
    for code in range(32,127):
        m.ram[3020]=l["RETURN"];m.ram[3022:3026]=[code,0,0,0]
        cycles+=run(m,rom,l,"ATX3_FONT_METRICS");g=pack.glyphs[code]
        assert m.ram[3021]==0 and m.ram[3026]==g.advance
        assert m.ram[14000:14004]==[g.left&65535,g.top&65535,g.width,g.height]
        assert m.ram[14032:14048]==list(g.rows)
        assert m.writes==old;count+=1
    for code,x,y,col in ((31,2,20,1),(127,2,20,1),(65,855,20,1),(65,1,497,1),(65,1,20,256)):
        cycles+=draw(m,rom,l,code,x,y,col,1);assert m.writes==old;count+=1
    m.ram[3000]=0;cycles+=draw(m,rom,l,65,2,20,1,1);count+=1
    print(f"PASS native proportional font {count} cases, 95 glyphs, {cycles} Hack instructions, {len(rom)} test ROM words, {m.font_writes} font writes")
if __name__=="__main__":main()
