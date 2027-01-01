#!/usr/bin/env python3
"""Pure native AFN1 glyph-row normalization for the narrow 14-pixel Writer cell."""
import argparse,random,subprocess,sys,tempfile
from pathlib import Path
from hack_ref import Hack
from test_atlas_protected_direct_launch import FONT,import_font
ROOT=Path(__file__).resolve().parents[1];BASE=12290;OUT=12299;END=12308

def signed(v):return v-65536 if v>=32768 else v

def reference(v):
 w,h,left,top,asc,line,dy,raw=v;left,top=signed(left),signed(top);gt=asc+top
 if not (1<=w<=14 and 1<=h<=16 and 0<=left and w+left<=14 and -16<=top<=16 and 1<=asc<=16 and 17<=line<=32 and 0<=gt and gt+h<=line and 0<=dy<line):return (1,0,0)
 j=dy-gt
 if not 0<=j<h:return (0,65535,0) if raw==0 else (1,0,0)
 if raw>>w:return (1,0,0)
 return (0,j,raw<<left)

def cases():
 f=import_font(FONT,size=14,codepoints=range(32,127));line=max(17,f.ascent+f.descent);out=[]
 for cp in range(32,127):
  g=f.glyphs[cp]
  for dy in range(line):
   j=dy-(f.ascent+g.top);raw=g.rows[j] if 0<=j<g.height else 0
   out.append((g.width,g.height,g.left&65535,g.top&65535,f.ascent,line,dy,raw))
 rng=random.Random(222)
 for _ in range(1500):
  w=rng.randrange(1,15);h=rng.randrange(1,17);left=rng.randrange(15-w);asc=rng.randrange(1,17);line=rng.randrange(17,33);gt=rng.randrange(line-h+1);top=gt-asc;dy=rng.randrange(line);j=dy-gt;raw=rng.randrange(1<<w) if 0<=j<h else 0
  out.append((w,h,left,top&65535,asc,line,dy,raw))
 for a in range(8):
  for v in (0,1,16,17,32,33,32767,32768,65535):
   m=[5,7,1,65532,12,17,10,0x1f];m[a]=v;out.append(tuple(m))
 out.extend(((14,16,0,0,1,17,16,16383),(14,16,0,0,1,17,0,0),(14,16,0,0,1,17,0,1),(14,16,0,0,1,17,16,16384),(13,1,1,0,1,17,1,8191),(14,1,1,0,1,17,1,0)))
 return out
class Bounded(Hack):
 def read(self,a):
  assert BASE<=a<=END,('read scope',a,self.pc);return super().read(a)
 def write(self,a,v):
  assert OUT<=a<=END,('write scope',a,self.pc);super().write(a,v)

def run(iv,mutations=False):
 raw=(ROOT/'Software/os/graphics_writer_glyph_row.asm').read_text();vectors=cases()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);asm=d/'glyph.asm';asm.write_text('@WR_GLYPH_ROW\n0;JMP\n(DONE)\n@DONE\n0;JMP\n'+raw);out=d/'glyph.hack';subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(asm),'-o',str(out)],check=True);rom=[int(x,2) for x in out.read_text().splitlines()];cpu=Bounded();rows=[];max_steps=good=bad=0
  for v in vectors:
   exp=reference(v);cpu.pc=0;cpu.a=0x5aa5;cpu.d=0xface;cpu.ram[BASE:END+1]=[2,*v,*([0xbeef]*(END-OUT+1))]
   for n in range(500):
    cpu.step(rom[cpu.pc])
    if cpu.pc==2:break
   else:raise AssertionError(('timeout',v))
   actual=tuple(cpu.ram[OUT:OUT+3]);assert actual==exp,(v,exp,actual);assert cpu.ram[BASE:OUT]==[2,*v] and all(x==0 for x in cpu.ram[OUT+3:END+1]);rows.append((*v,*exp));max_steps=max(max_steps,n+1);good+=exp[0]==0;bad+=exp[0]==1
  print('PASS native isolated glyph row normalization',len(rows),'cases',good,'valid',bad,'denied',len(rom)-4,'ROM words',max_steps,'max retired',flush=True)
  if mutations:
   variants=(
    ('accept cell overflow','@12293\nD=D+M\n@14\nD=D-A\n@WGR_RETURN\nD;JGT','@12293\nD=D+M\n@14\nD=D-A\n@WGR_RETURN\nD;JLT',(14,1,1,0,1,17,1,0)),
    ('accept raw width overflow','@12304\nD=D-M\n@WGR_RETURN\nD;JGE','@12304\nD=D-M\n@WGR_RETURN\nD;JGT',(14,16,0,0,1,17,16,16384)),
    ('accept absent nonzero row','(WGR_ABSENT)\n// No raw font row outside declared vertical span; canonical zero only.\n@12298\nD=M\n@WGR_RETURN\nD;JNE','(WGR_ABSENT)\n@12298\nD=0\n@WGR_RETURN\nD;JNE',(14,16,0,0,1,17,0,1)),
    ('ignore left shift','(WGR_LEFT_LOOP)\n@12306\nD=M\nM=D+M','(WGR_LEFT_LOOP)\n@12306\nD=M\nM=D',(13,1,1,0,1,17,1,8191)))
   for i,(name,old,new,v) in enumerate(variants):
    assert raw.count(old)==1
    ma=d/f'mutant{i}.asm';ma.write_text('@WR_GLYPH_ROW\n0;JMP\n(DONE)\n@DONE\n0;JMP\n'+raw.replace(old,new));mo=d/f'mutant{i}.hack'
    subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(ma),'-o',str(mo)],check=True,stdout=subprocess.DEVNULL)
    code=[int(x,2) for x in mo.read_text().splitlines()];cpu.pc=0;cpu.a=0x5aa5;cpu.d=0xface;cpu.ram[BASE:END+1]=[2,*v,*([0xbeef]*(END-OUT+1))]
    for _ in range(500):
     cpu.step(code[cpu.pc])
     if cpu.pc==2:break
    else:raise AssertionError(('mutant timeout',name))
    assert tuple(cpu.ram[OUT:OUT+3])!=reference(v),('mutation escaped',name);print('REJECTED',name,flush=True)
  (d/'glyph.hex').write_text(''.join(f'{v:04x}\n' for v in rom));(d/'cases.hex').write_text(''.join(' '.join(f'{v:04x}' for v in row)+'\n' for row in rows))
  hw=ROOT/'Hardware';lib=iv/'lib/x86_64-linux-gnu/ivl';exe=d/'sim';alias=d/'hack_cpu.sv';s=(hw/'hack_cpu.sv').read_text();old='hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),';assert s.count(old)==1;alias.write_text(s.replace(old,'wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),'))
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_writer_glyph_row',f'-Ptb_atlas_writer_glyph_row.ROM_WORDS={len(rom)}',f'-Ptb_atlas_writer_glyph_row.CASES={len(rows)}','-o',str(exe),str(alias),str(hw/'tb_atlas_writer_glyph_row.sv')],check=True)
  subprocess.run([str(iv/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=240)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');p.add_argument('--mutations',action='store_true');a=p.parse_args();run(a.iverilog_root.resolve(),a.mutations)
