#!/usr/bin/env python3
"""Read-only synthetic two-receipt comparison, no physical allocation."""
import argparse,subprocess,tempfile,sys
from hackasm import first_pass,second_pass
from hack_ref import Hack
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BASE,STATUS,OUT,END=12600,12610,12611,12749
class Fixture(Hack):
 def __init__(self,args,records,*,fault=0):
  super().__init__();self.bank=0x4567;self.ram[BASE:STATUS]=[2,*args];self.ram[STATUS:END+1]=[0xbeef]*(END-STATUS+1);self.ext=[0xface]*4096;self.reads=[];self.selects=[];self.fault=fault
  for i,r in enumerate(records):self.ext[8*i:8*i+8]=r[:8];self.ext[32+56*i:32+56*(i+1)]=r[8:]
 def read(self,a):
  a&=32767
  if a==0x6430:return self.bank
  if a in (0x6470,0x6474):return 0
  if 28672<=a<=32767:
   assert self.bank==0x40de and a-28672 in (*range(16),*range(32,144))
   self.reads.append(a-28672);return self.ext[a-28672]
  assert BASE<=a<=END,('read scope',a);return super().read(a)
 def write(self,a,v):
  a&=32767;v&=65535
  if a==0x6430:
   assert v in (0x40de,0x4567);self.selects.append(v)
   if (self.fault==1 and v==0x40de) or (self.fault==2 and v==0x4567):return
   self.bank=v;return
  assert STATUS<=a<=END,('write scope',a);super().write(a,v)
def make(front,gen=2,length=3):
 args=[8,8,1,(gen-1)&65535,(gen-1)>>16,gen&65535,gen>>16,front,1]
 records=[]
 for t in (0,1):
  g=gen if t==front else gen-1
  records.append([21079,t,8,8,1,g&65535,g>>16,length,*[65+j%26 for j in range(length)],*[0]*(56-length)])
 return args,records
def cases():
 for front in (0,1):
  for g in (2,65536,0xffffffff):
   for length in (0,1,55):
    args,records=make(front,g,length);yield args,records,0,0
 for target in (0,1):
  for field in range(8):
   args,records=make(1);records[target][field]^=1
   # Only lengths 2/3 are changed to invalid trailing text or padding.
   yield args,records,1,0
  for field in (8,10,11,63):
   args,records=make(1);records[target][field]=31 if field<11 else 65;yield args,records,1,0
 for field,value in ((0,0),(1,0),(2,0),(3,0),(5,0),(7,2),(8,0)):
  args,records=make(1);args[field]=value
  yield args,records,2,0
 for fault in (1,2):
  args,records=make(1);yield args,records,4,fault
def run(iv):
 p=ROOT/'Software/os/graphics_writer_receipt_pair_read.asm'
 if not p.exists(): raise AssertionError('missing native receipt pair reader')
 services=(ROOT/'Software/os/services.asm').read_text();timer=services[services.index('(TIMER_ISR)'):]
 src='@WR_PAIR_READ\n0;JMP\n(DONE)\n@DONE\n0;JMP\n'+p.read_text()+'\n'+timer
 labels=first_pass(src.splitlines());sym=labels.copy();rom=[int(w,2) for w in second_pass(src.splitlines(),sym)];assert sym==labels
 n=0;worst=0;rows=[]
 for args,records,status,fault in cases():
  f=Fixture(args,records,fault=fault);before=f.ext[:]
  for i in range(20000):
   f.step(rom[f.pc])
   if f.pc==2:break
  else:raise AssertionError(('timeout',f.pc))
  assert f.ram[STATUS]==status,(args,records[0][:8],records[1][:8],status,f.ram[STATUS],fault)
  assert f.ram[BASE:STATUS]==[2,*args] and f.ram[OUT:OUT+128]==(records[0]+records[1] if status==0 else [0]*128)
  assert not any(f.ram[OUT+128:END+1]) and f.ext==before
  if status==0:assert len(f.reads)==128 and f.selects==[0x40de,0x4567] and f.bank==0x4567
  if status==2:assert not f.reads and not f.selects
  if status==4:assert f.bank==(0x40de if fault==2 else 0x4567)
  n+=1;worst=max(worst,i+1)
  if fault==0:rows.append([*args,*records[0],*records[1],status,0])
 print('PASS native read-only pair exact headers/data/selector',n,'cases,',worst,'max retirees',len(rom)-6,'words')
 args,records=make(1);rows.append([*args,*records[0],*records[1],4,1])
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);(d/'irq_extract.hex').write_text(''.join(f'{v:04x}\n' for v in rom));(d/'pairs.hex').write_text(''.join(f'{v:04x}\n' for row in rows for v in row))
  hw=ROOT/'Hardware';lib=iv/'lib/x86_64-linux-gnu/ivl';exe=d/'sim';alias=d/'hack_cpu.sv';s=(hw/'hack_cpu.sv').read_text();old='hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),';assert s.count(old)==1;alias.write_text(s.replace(old,'wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),'))
  tb='tb_atlas_writer_receipt_pair_read'
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s',tb,f'-P{tb}.ROM_WORDS={len(rom)}',f'-P{tb}.TIMER_PC={labels["TIMER_ISR"]}',f'-P{tb}.CASES={len(rows)}','-o',str(exe),str(alias),*[str(hw/x) for x in ('atlas_cpu_bank.sv','atlas_bank_window.sv','atlas_irq_controller.sv',tb+'.sv')]],check=True)
  subprocess.run([str(iv/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=240)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');run(p.parse_args().iverilog_root.resolve())
