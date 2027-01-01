#!/usr/bin/env python3
"""Isolated native Writer capture-store proof; proposed bank222 is not allocated."""
import argparse,json,random,subprocess,sys,tempfile
from pathlib import Path
from hack_ref import Hack
ROOT=Path(__file__).resolve().parents[1];BASE=12040;RET=12104;OUT=12112;CAND=222;WP=0x4000;MAGIC=0x5257
# Current pinned local/MMIO context: IRQ_CTRL = 0x6470.
REGS=(13722,13746,13747,13744,3610,9905,14109,2785,2805,24709,0x6470,0x620a,0x6007)

def valid_case(target,length,seed=1):
 rng=random.Random(seed);owner=8;epoch=(0x1234,0x54);gen=(seed&65535 or 1,seed>>16)
 text=[rng.randrange(32,127) for _ in range(length)]+[0]*(56-length)
 record=[MAGIC,target,owner,*epoch,*gen,length,*text]
 witness=[target,owner,*epoch,*gen,1]
 context=[target,0,0,0,owner,2,2,1,2,0x8004,0,0,0]
 return dict(record=record,witness=witness,context=context,initial=0x4567,fault=0,expected=0)

def cases():
 out=[valid_case(t,n,1+t*10+n) for t in (0,1) for n in (0,1,27,55)]
 rng=random.Random(222)
 for i in range(32):out.append(valid_case(rng.randrange(2),rng.randrange(56),i+65536))
 def alter(key,index,value,status):
  q=valid_case(1,3,7);q[key][index]=value;q['expected']=status;out.append(q)
 for i,v in ((0,0),(1,0),(2,0),(3,65535),(4,65535),(5,0),(6,3),(7,56),(7,65535),(8,31),(9,127),(11,32),(63,1)):
  alter('record',i,v,1)
 for i,v in ((0,2),(1,0),(2,0),(3,0),(4,0),(5,1)):
  alter('witness',i,v,1)
 alter('witness',6,0,2)
 for i,v in ((0,0),(1,1),(2,1),(3,1),(4,0),(5,1),(6,1),(7,0),(8,1),(9,0),(9,4),(9,0x8000),(9,65535),(10,1)):
  alter('context',i,v,2)
 alter('context',11,1,3);alter('context',12,1,3)
 for initial in (CAND,WP|CAND,0x8000):
  q=valid_case(0,0);q['initial']=initial;q['expected']=2;out.append(q)
 for field in (3,5):
  q=valid_case(0,0);q['record'][field:field+2]=[0,0];q['witness'][field-1:field+1]=[0,0];q['expected']=1;out.append(q)
 for fault in (1,2,3):
  q=valid_case(1,3);q['fault']=fault;q['expected']=4;out.append(q)
 return out

class Fixture(Hack):
 def __init__(self,q):
  super().__init__();self.q=q;self.bank=q['initial'];self.selects=[];self.writes=[];self.reads=[];self.ext=[0xface]*4096
  self.ram[BASE:BASE+64]=q['record'];self.ram[RET]=2;self.ram[RET+1:OUT]=q['witness'];self.ram[OUT:OUT+14]=[0xbeef]*14;self.regs=dict(zip(REGS,q['context']));self.target=q['record'][1];self.allowed=set(range(8*self.target,8*self.target+8))|set(range(32+56*self.target,32+56*self.target+56))
 def read(self,a):
  if a==0x6430:return self.bank
  if a in self.regs:return self.regs[a]
  if 28672<=a<=32767:
   assert self.bank==(WP|CAND) and a-28672 in self.allowed,('external read scope',self.bank,a,self.pc)
   self.reads.append(a-28672);return self.ext[a-28672]^(1 if self.q['fault']==1 and len(self.reads)==1 else 0)
  assert BASE<=a<=OUT+13,('local read scope',a,self.pc);return super().read(a)
 def write(self,a,v):
  if a==0x6430:
   self.selects.append(v);assert v in (CAND,WP|CAND,self.q['initial']),('selector scope',v)
   if self.q['fault']==2 and v==CAND:return
   if self.q['fault']==3 and v==self.q['initial']:return
   self.bank=v;return
  if 28672<=a<=32767:
   assert self.bank==CAND and a-28672 in self.allowed,('external write scope',self.bank,a,self.pc)
   self.ext[a-28672]=v;self.writes.append((a-28672,v));return
  assert OUT<=a<=OUT+13,('local write scope',a,self.pc);super().write(a,v)

def run(iv,mutations=False):
 source=ROOT/'Software/os/graphics_writer_receipt_store.asm';raw=source.read_text();vectors=cases()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);asm=d/'capture.asm';asm.write_text('@WR_CAPTURE_STORE\n0;JMP\n(DONE)\n@DONE\n0;JMP\n'+raw);out=d/'capture.hack'
  subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(asm),'-o',str(out)],check=True);rom=[int(x,2) for x in out.read_text().splitlines()];rows=[];max_steps=0;good=0
  for q in vectors:
   m=Fixture(q)
   for n in range(10000):
    m.step(rom[m.pc])
    if m.pc==2:break
   else:raise AssertionError(('timeout',q,m.pc))
   status=m.ram[OUT];assert status==q['expected'],(status,q,m.pc)
   assert m.ram[BASE:BASE+64]==q['record'] and m.ram[RET:OUT]==[2,*q['witness']] and m.ram[OUT+1:OUT+14]==[0]*13
   target=q['record'][1];pairs=list(zip(list(range(8*target,8*target+8))+list(range(32+56*target,32+56*target+56)),q['record']))
   if status==0 or q['fault'] in (1,3):assert m.writes==pairs
   else:assert not m.writes
   if status==0 or q['fault']==3:assert m.reads==[a for a,_ in pairs]
   elif q['fault']==1:assert m.reads==[pairs[0][0]]
   else:assert not m.reads
   if status in (1,2,3):assert not m.selects
   elif q['fault']==2:assert m.selects==[CAND,q['initial']]
   else:assert m.selects==[CAND,WP|CAND,q['initial']]
   assert m.bank==(WP|CAND if q['fault']==3 else q['initial']);good+=status==0;max_steps=max(max_steps,n+1)
   # Ordinary valid/invalid and injected data readback corruption can all
   # be reproduced faithfully on actual bank RTL. Failed selector stub
   # faults remain independent functional tests, not actual RTL failures.
   if q['fault'] not in (2,3) and q['initial']!=0x8000:rows.append([*q['record'],*q['witness'],*q['context'],q['initial'],q['fault'],status,len(m.writes),len(m.reads),len(m.selects)])
  print('PASS native isolated capture store',len(vectors),'cases',good,'successes',len(rom)-4,'ROM words',max_steps,'max retired; no actual allocation',flush=True)
  if mutations:
   variants=(('ignore nonzero padding','(WRC_PAD)\n@12114\nA=M\nD=M\n@WRC_RETURN\nD;JNE','(WRC_PAD)\n@12114\nA=M\nD=0\n@WRC_RETURN\nD;JNE',lambda q:q['record'][63]!=0 and q['expected']==1),
             ('ignore record owner mismatch','@12042\nD=D-M\n@WRC_RETURN\nD;JNE','@12042\nD=0\n@WRC_RETURN\nD;JNE',lambda q:q['record'][2]==0 and q['expected']==1),
             ('ignore readback mismatch','(WRC_READ_META)\n@12114\nA=M\nD=M\n@12115\nA=M\nD=D-M\n@WRC_RESTORE\nD;JNE','(WRC_READ_META)\n@12114\nA=M\nD=M\n@12115\nA=M\nD=D-M\n@WRC_RESTORE\nD;JLT',lambda q:q['fault']==1),
             ('ignore selector restore mismatch','@12117\nD=D-M\n@WRC_RETURN\nD;JEQ','@12117\nD=D-M\n@WRC_RETURN\n0;JMP',lambda q:q['fault']==3))
   for i,(name,old,new,choose) in enumerate(variants):
    assert raw.count(old)==1;ma=d/f'mutant{i}.asm';ma.write_text('@WR_CAPTURE_STORE\n0;JMP\n(DONE)\n@DONE\n0;JMP\n'+raw.replace(old,new));mo=d/f'mutant{i}.hack'
    subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(ma),'-o',str(mo)],check=True,stdout=subprocess.DEVNULL)
    code=[int(x,2) for x in mo.read_text().splitlines()];q=next(q for q in vectors if choose(q));m=Fixture(q)
    for _ in range(10000):
     m.step(code[m.pc])
     if m.pc==2:break
    else:raise AssertionError(('mutant timeout',name))
    assert m.ram[OUT]!=q['expected'],('mutation escaped',name,q);print('REJECTED',name,flush=True)
  # Actual RTL-only bus response errors after an accepted write or read.
  # CPU must fail-stop, no successful publication or guessed restore.
  for fault,writes,reads,selectors in ((4,1,0,1),(5,64,1,2)):
   q=valid_case(1,3);rows.append([*q['record'],*q['witness'],*q['context'],q['initial'],fault,4,writes,reads,selectors])
  (d/'capture.hex').write_text(''.join(f'{v:04x}\n' for v in rom));(d/'cases.hex').write_text(''.join(' '.join(f'{v:04x}' for v in row)+'\n' for row in rows))
  # RTL is added separately with the same independent vectors.
  hw=ROOT/'Hardware';lib=iv/'lib/x86_64-linux-gnu/ivl';exe=d/'sim';alias=d/'hack_cpu.sv';s=(hw/'hack_cpu.sv').read_text();old='hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),';assert s.count(old)==1;alias.write_text(s.replace(old,'wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),'))
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_writer_receipt_store',f'-Ptb_atlas_writer_receipt_store.ROM_WORDS={len(rom)}',f'-Ptb_atlas_writer_receipt_store.CASES={len(rows)}','-o',str(exe),str(alias),str(hw/'atlas_cpu_bank.sv'),str(hw/'atlas_bank_window.sv'),str(hw/'tb_atlas_writer_receipt_store.sv')],check=True)
  subprocess.run([str(iv/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=240)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');p.add_argument('--mutations',action='store_true');a=p.parse_args();run(a.iverilog_root.resolve(),a.mutations)
