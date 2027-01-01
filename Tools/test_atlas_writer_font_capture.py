#!/usr/bin/env python3
"""Synthetic exact native font snapshot capture; no candidate bank allocation."""
import argparse,struct,subprocess,sys,tempfile
from pathlib import Path
from hack_ref import Hack
from atlas_atx3_gui_font import encode_font,WORDS
from atlas_graphics_font import import_font
from test_atlas_protected_direct_launch import FONT
ROOT=Path(__file__).resolve().parents[1];RET=12140;OUT=12144;END=12192;CAND=222;WP=0x4000;START=200
REGS=(3000,3001,3034,3035,3610,9905,14109,2785,2805,24709,0x6470,0x620a,0x6007,13747,13744,13746)

def valid_case(words,slot=0):
 return dict(source=list(words),snapshot=list(words),compare=False,args=[slot,8,1],context=[1,slot,words[6],words[7],8,2,2,1,2,0x8004,0,0,0,0,0,0],initial=0x4567,fault=0,expected=0)
def cases(words):
 out=[valid_case(words,0),valid_case(words,1)]
 for index,value in ((0,0),(1,1),(4,7),(5,0),(6,1),(7,0),(8,1),(9,4),(10,1),(13,1),(14,1),(15,1),(11,1),(12,1)):
  q=valid_case(words,0);q['context'][index]=value;q['expected']=3 if index in (11,12) else 2;out.append(q)
 for i in (2,3):
  q=valid_case(words,0);q['context'][i]=0;q['expected']=1;out.append(q)
 for i,v in ((0,2),(1,0),(2,0)):
  q=valid_case(words,0);q['args'][i]=v;q['expected']=2;out.append(q)
 for i in range(8):
  q=valid_case(words,0);q['source'][i]^=1;q['expected']=1;out.append(q)
 for fault in (1,2,3,6):
  q=valid_case(words,1);q['fault']=fault;q['expected']=4;out.append(q)
 q=valid_case(words,0);q['initial']=WP|CAND;q['expected']=2;out.append(q)
 for slot in (0,1):
  q=valid_case(words,slot);q['compare']=True;out.append(q)
 q=valid_case(words,0);q['compare']=True;q['snapshot'][1000]^=1;q['expected']=4;out.append(q)
 q=valid_case(words,1);q['compare']=True;q['source'][1000]^=1;q['expected']=4;out.append(q)
 q=valid_case(words,1);q['compare']=True;q['fault']=1;q['expected']=4;out.append(q)
 return out

class Fixture(Hack):
 def __init__(self,q):
  super().__init__();self.q=q;self.bank=q['initial'];self.selects=[];self.writes=[];self.source_reads=[];self.target_reads=[];self.ext=[0xface]*4096;self.source=q['source'][:];self.changed=False
  if q['compare']:self.ext[START:START+WORDS]=q['snapshot']
  self.ram[RET-1]=int(q['compare']);self.ram[RET]=6;self.ram[RET+1:OUT]=q['args'];self.ram[OUT:END+1]=[0xbeef]*(END-OUT+1);self.regs=dict(zip(REGS,q['context']));self.slot=q['args'][0]
 def read(self,a):
  if a==0x6430:return self.bank
  if a in self.regs:return self.regs[a]
  if 28672<=a<=32767:
   i=a-28672
   if self.bank==WP|(213+self.slot):
    assert 0<=i<WORDS
    if self.q['fault']==2 and len(self.writes)==WORDS and len(self.target_reads)>=WORDS and not self.changed:self.source[1000]^=1;self.changed=True
    self.source_reads.append(i);return self.source[i]
   assert self.bank==(WP|CAND) and START<=i<START+WORDS,('read scope',self.bank,a,self.pc)
   self.target_reads.append(i);return self.ext[i]^(1 if self.q['fault']==1 and len(self.target_reads)==1 else 0)
  assert RET-1<=a<=END,('read scope',a,self.pc);return super().read(a)
 def write(self,a,v):
  if a==0x6430:
   self.selects.append(v);assert v in (CAND,WP|CAND,WP|(213+self.slot),self.q['initial']),('selector scope',v)
   if self.q['fault']==3 and v==CAND:return
   if self.q['fault']==6 and v==self.q['initial']:return
   self.bank=v;return
  if 28672<=a<=32767:
   i=a-28672;assert self.bank==CAND and START<=i<START+WORDS,('write scope',self.bank,a,self.pc)
   self.ext[i]=v;self.writes.append((i,v));return
  assert OUT<=a<=END,('write scope',a,self.pc);super().write(a,v)

def run(iv,mutations=False):
 raw=(ROOT/'Software/os/graphics_writer_font_capture.asm').read_text();f=import_font(FONT,size=14,codepoints=range(32,127));words=struct.unpack(f'<{WORDS}H',encode_font(f));vectors=cases(words)
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);asm=d/'capture.asm';asm.write_text('@12139\nD=M\n@WR_FONT_COMPARE\nD;JNE\n@WR_FONT_CAPTURE\n0;JMP\n(DONE)\n@DONE\n0;JMP\n'+raw);out=d/'capture.hack'
  subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(asm),'-o',str(out)],check=True);rom=[int(x,2) for x in out.read_text().splitlines()];rows=[];max_steps=0;good=0
  for q in vectors:
   m=Fixture(q)
   for n in range(500000):
    m.step(rom[m.pc])
    if m.pc==6:break
   else:raise AssertionError(('timeout',q['fault'],m.pc))
   status=m.ram[OUT];assert status==q['expected'],(status,q['expected'],q['context'],q['fault'])
   assert m.ram[RET-1:OUT]==[int(q['compare']),6,*q['args']] and all(x==0 for x in m.ram[OUT+1:END+1]) and m.bank==(WP|CAND if q['fault']==6 else q['initial'])
   if q['compare']:
    assert not m.writes and m.ext[START:START+WORDS]==q['snapshot']
    if status==0:assert m.source_reads==[*range(8),*range(WORDS)] and m.target_reads==list(range(START,START+WORDS)) and len(m.selects)==128
    else:assert status==4 and 0<len(m.target_reads)<WORDS
   elif status==0:
    assert m.source_reads==[*range(8),*range(WORDS),*range(WORDS)] and m.target_reads==list(range(START,START+WORDS))*2
    assert m.writes==list(zip(range(START,START+WORDS),words)) and m.ext[START:START+WORDS]==list(words) and len(m.selects)==317
   elif status in (2,3):assert not m.selects and not m.writes and not m.source_reads and not m.target_reads
   elif status==1:assert not m.writes and not m.target_reads and m.selects==[WP|(213+m.slot),q['initial']]
   elif q['fault']==1:assert len(m.writes)==32 and len(m.target_reads)==1
   elif q['fault']==2:assert m.changed and len(m.writes)==WORDS and 2*WORDS>len(m.target_reads)>WORDS and m.ext[START:START+WORDS]==list(words)
   elif q['fault']==3:assert not m.writes and not m.target_reads
   elif q['fault']==6:assert len(m.writes)==WORDS and len(m.target_reads)==2*WORDS
   assert all(x==0xface for x in m.ext[:START]+m.ext[START+WORDS:]);good+=status==0;max_steps=max(max_steps,n+1)
   if q['fault'] not in (3,6):rows.append([*q['source'],*q['args'],*q['context'],q['initial'],q['fault'],status,len(m.source_reads),len(m.writes),len(m.target_reads),len(m.selects),int(q['compare']),*q['snapshot']])
   if status==0:print('COMPARE font slot' if q['compare'] else 'CAPTURE font slot',m.slot,'actual retired',n+1,'selector writes',len(m.selects),flush=True)
  print('PASS native isolated font snapshot',len(vectors),'cases',good,'successes',len(rom)-8,'ROM words',max_steps,'max retired; no actual allocation',flush=True)
  if mutations:
   variants=(('ignore header magic','@17985\nD=D-A\n@WFC_HEADER_BAD\nD;JNE','@17985\nD=0\n@WFC_HEADER_BAD\nD;JNE',lambda q:q['source'][0]!=words[0]),
             ('ignore target mismatch','@12152\nA=M\nD=D-M\n@WFC_RESTORE\nD;JNE','@12152\nA=M\nD=0\n@WFC_RESTORE\nD;JNE',lambda q:q['fault']==1),
             ('skip complete verification pass','@12147\nD=M\n@WFC_COMPARED\nD;JNE','@12147\nD=M\n@WFC_COMPARED\n0;JMP',lambda q:q['fault']==2),
             ('omit selector restore check','@12145\nD=D-M\n@WFC_CLEAR\nD;JEQ','@12145\nD=D-M\n@WFC_CLEAR\n0;JMP',lambda q:q['fault']==6))
   for i,(name,old,new,choose) in enumerate(variants):
    assert raw.count(old)==1;ma=d/f'mutant{i}.asm';ma.write_text('@12139\nD=M\n@WR_FONT_COMPARE\nD;JNE\n@WR_FONT_CAPTURE\n0;JMP\n(DONE)\n@DONE\n0;JMP\n'+raw.replace(old,new));mo=d/f'mutant{i}.hack'
    subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(ma),'-o',str(mo)],check=True,stdout=subprocess.DEVNULL)
    code=[int(x,2) for x in mo.read_text().splitlines()];q=next(q for q in vectors if choose(q));m=Fixture(q)
    for _ in range(500000):
     m.step(code[m.pc])
     if m.pc==6:break
    else:raise AssertionError(('mutant timeout',name))
    assert m.ram[OUT]!=q['expected'],('mutation escaped',name,q['fault']);print('REJECTED',name,flush=True)
  for fault,sr,wr,rd,sel in ((4,1,0,0,1),(5,40,1,0,3)):
   q=valid_case(words,0);rows.append([*q['source'],*q['args'],*q['context'],q['initial'],fault,4,sr,wr,rd,sel,0,*q['snapshot']])
  (d/'capture.hex').write_text(''.join(f'{v:04x}\n' for v in rom));(d/'cases.hex').write_text(''.join(' '.join(f'{v:04x}' for v in row)+'\n' for row in rows))
  hw=ROOT/'Hardware';lib=iv/'lib/x86_64-linux-gnu/ivl';exe=d/'sim';alias=d/'hack_cpu.sv';s=(hw/'hack_cpu.sv').read_text();old='hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),';assert s.count(old)==1;alias.write_text(s.replace(old,'wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),'))
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_writer_font_capture',f'-Ptb_atlas_writer_font_capture.ROM_WORDS={len(rom)}',f'-Ptb_atlas_writer_font_capture.CASES={len(rows)}','-o',str(exe),str(alias),str(hw/'atlas_cpu_bank.sv'),str(hw/'atlas_bank_window.sv'),str(hw/'tb_atlas_writer_font_capture.sv')],check=True)
  subprocess.run([str(iv/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=240)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');p.add_argument('--mutations',action='store_true');a=p.parse_args();run(a.iverilog_root.resolve(),a.mutations)
