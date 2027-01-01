#!/usr/bin/env python3
"""Read-only native narrow Writer view extraction, actual delayed bank RTL."""
import argparse,random,subprocess,sys,tempfile
from pathlib import Path
from hack_ref import Hack
from atlas_writer_frame_capture import source,frame_words
ROOT=Path(__file__).resolve().parents[1]
BASE,OUT,END=12412,12416,12495
REGS=(20,155,2785,2805,2806,3610,3611,9905,14109,13722,13746,13744,13747,24709,0x6470,0x620a,0x6007,0x6474,0x6471,0x647a)
def valid(slot,n):
 r=random.Random(slot*100+n);text=''.join(chr(r.randrange(32,127)) for _ in range(n));front=1-slot;owner=8
 return dict(frame=frame_words(text)[:400],inputs=[slot,owner,front],context=[2,13,1,2,slot,owner,owner,2,2,front,0,0,0,0x8004,0,0,0,0,4,2],initial=0x4567,fault=0,expected=0,text=[ord(c) for c in text])
def cases():
 out=[valid(s,n) for s in (0,1) for n in range(56)]
 # Every static active metadata word and each static payload byte mutated.
 for i in [*range(76),*range(260,299),*range(302,339)]:
  q=valid(1,3);q['frame'][i]^=1;q['expected']=1;out.append(q)
 for i,v in ((67,56),(67,65535),(299,31),(300,127),(301,10),(65,0),(1,0),(74,0)):
  q=valid(1,3);q['frame'][i]=v;q['expected']=1;out.append(q)
 for i,v in enumerate((2,0,2)):
  q=valid(1,3);q['inputs'][i]=v;q['expected']=2;out.append(q)
 for i,value in enumerate((1,14,0,1,0,0,7,1,1,1,1,1,1,0x8000,2,1,1)):
  q=valid(1,3);q['context'][i]=value;q['expected']=3 if i>=15 else 2;out.append(q)
 for slot in (0,1):
  q=valid(slot,55);q['context'][14]=1;out.append(q)
 for i,v in ((17,1),(18,3),(19,3)):
  q=valid(1,3);q['context'][14]=1;q['context'][i]=v;q['expected']=2;out.append(q)
 q=valid(1,1);q['frame']=frame_words('A'*56)[:400];q['expected']=1;out.append(q)
 q=valid(1,1);q['initial']=0x8000;q['expected']=2;out.append(q)
 for fault in (1,2):
  q=valid(1,55);q['fault']=fault;q['expected']=4;out.append(q)
 return out
class Fixture(Hack):
 def __init__(self,q):
  super().__init__();self.q=q;self.bank=q['initial'];self.selects=[];self.reads=[];self.ram[BASE]=2;self.ram[BASE+1:OUT]=q['inputs'];self.ram[OUT:END+1]=[0xbeef]*(END-OUT+1);self.regs=dict(zip(REGS,q['context']))
 def read(self,a):
  if a==0x6430:return self.bank
  if a in self.regs:return self.regs[a]
  if 28672<=a<=32767:
   assert self.bank==0x40d2+self.q['inputs'][0] and a-28672<400,('frame read scope',a,self.bank,self.pc)
   self.reads.append(a-28672);return self.q['frame'][a-28672]
  assert BASE<=a<=END,('read scope',a,self.pc);return super().read(a)
 def write(self,a,v):
  if a==0x6430:
   self.selects.append(v);assert v in (0x40d2+self.q['inputs'][0],self.q['initial'])
   if self.q['fault']==1 and v!=self.q['initial'] or self.q['fault']==2 and v==self.q['initial']:return
   self.bank=v;return
  assert OUT<=a<=END,('unexpected write',a,self.pc);super().write(a,v)
def run(iv,mutations=False):
 vectors=cases();rows=[]
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);a=d/'extract.asm';a.write_text('@WR_FRAME_EXTRACT\n0;JMP\n(DONE)\n(TIMER_ISR)\n@DONE\n0;JMP\n'+source());o=d/'extract.hack';subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(a),'-o',str(o)],check=True);rom=[int(x,2) for x in o.read_text().splitlines()];mx=good=bad=0
  for q in vectors:
   cpu=Fixture(q)
   for n in range(10000):
    cpu.step(rom[cpu.pc])
    if cpu.pc==2:break
   else:raise AssertionError(('timeout',q))
   status=q['expected'];text=q['text'] if not status else []
   e=[status,len(text),*text,*([0]*(56-len(text)))]
   got=cpu.ram[OUT:OUT+58];assert got==e,(q['inputs'],q['context'],q['fault'],status,got[:8],e[:8],cpu.selects)
   assert cpu.ram[BASE:OUT]==[2,*q['inputs']] and not any(cpu.ram[OUT+58:END+1])
   if q['fault']!=2:assert cpu.bank==q['initial']
   if status in (2,3):assert not cpu.selects and not cpu.reads
   if q['fault']==1:assert len(cpu.selects)==2 and not cpu.reads
   if not status:assert len(cpu.selects)==2 and len(cpu.reads)==153+len(text)
   if q['fault']==0 and q['initial']<32768:rows.append((*q['frame'],*q['inputs'],*q['context'],q['initial'],len(cpu.reads),len(cpu.selects),0,*e))
   mx=max(mx,n+1);good+=status==0;bad+=status!=0
  print('PASS native isolated frame extractor',len(vectors),'cases',good,'valid',bad,'denied',len(rom)-4,'ROM words',mx,'max retired',flush=True)
  if mutations:
   a=valid(1,3);a['frame'][65]=0;a['expected']=1
   b=valid(1,1);b['frame']=frame_words('A'*56)[:400];b['expected']=1
   c=valid(1,3);c['frame'][260]=64;c['expected']=1
   f=valid(1,3);f['fault']=2;f['expected']=4
   variants=(('ignore caret mismatch','@28737\nD=D-M\n@WFR_RESTORE\nD;JNE','@28737\nD=0\n@WFR_RESTORE\nD;JNE',a),
             ('accept extra character','@55\nD=D-A\n@WFR_RESTORE\nD;JGT','@56\nD=D-A\n@WFR_RESTORE\nD;JGT',b),
             ('accept changed static title','@28932\nD=M\n@65\nD=D-A','@28932\nD=M\n@64\nD=D-A',c),
             ('ignore selector restore failure','@12474\nD=D-M\n@WFR_RESTORE_BAD\nD;JNE','@12474\nD=0\n@WFR_RESTORE_BAD\nD;JNE',f))
   raw=source()
   for i,(name,old,new,q) in enumerate(variants):
    assert raw.count(old)==1,(name,raw.count(old));a=d/f'mutant{i}.asm';a.write_text('@WR_FRAME_EXTRACT\n0;JMP\n(DONE)\n(TIMER_ISR)\n@DONE\n0;JMP\n'+raw.replace(old,new));o=d/f'mutant{i}.hack'
    subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(a),'-o',str(o)],check=True,stdout=subprocess.DEVNULL);m=[int(x,2) for x in o.read_text().splitlines()];cpu=Fixture(q)
    for _ in range(10000):
     cpu.step(m[cpu.pc])
     if cpu.pc==2:break
    else:raise AssertionError(('mutant timeout',name))
    assert cpu.ram[OUT]!=q['expected'] or any(cpu.ram[OUT+1:OUT+58]),('mutation escaped',name)
    print('REJECTED',name,flush=True)
  # Actual response faults are injected in RTL only, not fictional
  # functional returns: one first read and one after a prior text word.
  q=valid(1,55)
  for fault,reads in ((1,1),(2,155)):
   rows.append((*q['frame'],*q['inputs'],*q['context'],q['initial'],reads,1,fault,*([0]*58)))
  (d/'extract.hex').write_text(''.join(f'{v:04x}\n' for v in rom));(d/'cases.hex').write_text(''.join(' '.join(f'{v:04x}' for v in row)+'\n' for row in rows))
  print('RTL_CASES',len(rows),'fields',len(rows[0]),flush=True)
  hw=ROOT/'Hardware';lib=iv/'lib/x86_64-linux-gnu/ivl';exe=d/'sim';alias=d/'hack_cpu.sv';s=(hw/'hack_cpu.sv').read_text();old='hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),';assert s.count(old)==1;alias.write_text(s.replace(old,'wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),'))
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_writer_frame_capture',f'-Ptb_atlas_writer_frame_capture.ROM_WORDS={len(rom)}',f'-Ptb_atlas_writer_frame_capture.CASES={len(rows)}','-o',str(exe),str(alias),str(hw/'atlas_cpu_bank.sv'),str(hw/'atlas_bank_window.sv'),str(hw/'tb_atlas_writer_frame_capture.sv')],check=True)
  subprocess.run([str(iv/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=240)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');p.add_argument('--mutations',action='store_true');a=p.parse_args();run(a.iverilog_root.resolve(),a.mutations)
