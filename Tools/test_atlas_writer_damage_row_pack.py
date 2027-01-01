#!/usr/bin/env python3
"""Native single-ROM address+mask+packed row composition. Pure RAM test."""
import argparse,json,random,subprocess,sys,tempfile
from pathlib import Path
from hack_ref import Hack
from test_atlas_writer_damage_address import ref as addr_ref
from test_atlas_writer_damage_row import reference as row_ref,actual_plan_vectors
from atlas_writer_damage_packet import encode_ops
ROOT=Path(__file__).resolve().parents[1]
BASE,END=12200,12410
def expected(v):
 x,y,n,*cells=v
 a=addr_ref((x,y,n))
 if a[0]:return (1,0,*([0]*66))
 row=row_ref((n,a[5],*cells))
 if row[0]:return (1,0,*([0]*66))
 assert row[1]==a[6]
 first=a[1]+65536*a[2]
 ops=[(first+i,row[2+i*2],row[3+i*2]) for i in range(row[1]) if row[2+i*2]]
 return (0,len(ops),*encode_ops(ops)[:66])

def vectors():
 v=[]
 for rows,ops in actual_plan_vectors():
  for fields,base in rows:
   n,par,*cells=fields;v.append((2*(base%427)+par,base//427,n,*cells))
 rng=random.Random(222)
 for n in (1,2,3):
  for y in (0,153,154,307,308,460,479):
   for parity in (0,1):
    for x in (parity,854-14*n-parity):
     cells=[]
     for j in range(n):
      for s in range(2):
       c=rng.randrange(2);cells.extend((0 if c else rng.randrange(16384),c))
     v.append((x,y,n,*cells,*([0]*(12-len(cells)))))
 for _ in range(90):
  n=rng.randrange(1,4);x=rng.randrange(855-14*n);y=rng.randrange(480);cells=[]
  for j in range(n):
   for s in range(2):
    c=rng.randrange(2);cells.extend((0 if c else rng.randrange(16384),c))
  v.append((x,y,n,*cells,*([0]*(12-len(cells)))))
 # Error after both successful and unsuccessful calls, stale packet padding.
 v.extend(((841,0,1,*([0]*12)),(0,480,3,*([0]*12)),(0,0,0,*([0]*12)),(0,0,1,1,1,*([0]*10)),(0,0,1,0,0,16384,0,*([0]*8)),(0,0,1,0,0,0,0,1,*([0]*7)),(65535,0,1,*([0]*12)),(0,0,1,*([0]*12))))
 v.append((408,153,1,0,0,16383,0,*([0]*8))) # 65535 -> 65536
 return v

class Bounded(Hack):
 def read(self,a):
  assert BASE<=a<=END,('read scope',a,self.pc);return super().read(a)
 def write(self,a,v):
  assert 12200<=a<=12202 or 12215<=a<=12280 or a==12310 or 12314<=a<=12325 or 12331<=a<=12410,('write scope',a,self.pc);super().write(a,v)

def run(iv,mutations=False):
 source='\n'.join((ROOT/'Software/os'/name).read_text() for name in ('graphics_writer_damage_row_pack.asm','graphics_writer_damage_address.asm','graphics_writer_damage_row.asm'))
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);a=d/'pack.asm';a.write_text('@WR_DAMAGE_ROW_PACK\n0;JMP\n(DONE)\n@DONE\n0;JMP\n'+source);o=d/'pack.hack';subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(a),'-o',str(o)],check=True);rom=[int(x,2) for x in o.read_text().splitlines()];cpu=Bounded();rows=[];retired=[];good=bad=mx=0
  for v in vectors():
   exp=expected(v);cpu.pc=0;cpu.a=0x5aa5;cpu.d=0xface;cpu.ram[BASE:END+1]=[0xbeef]*(END-BASE+1);cpu.ram[12330]=2;cpu.ram[12311:12314]=v[:3];cpu.ram[12203:12215]=v[3:]
   for n in range(12000):
    cpu.step(rom[cpu.pc])
    if cpu.pc==2:break
   else:raise AssertionError(('timeout',v,cpu.pc))
   got=tuple(cpu.ram[12331:12399]);assert got==exp,(v,exp,got)
   assert cpu.ram[12330]==2 and cpu.ram[12311:12314]==list(v[:3]) and cpu.ram[12203:12215]==list(v[3:]) and all(x==0 for x in cpu.ram[12399:END+1])
   rows.append((*v,*exp));retired.append(n+1);mx=max(mx,n+1);good+=exp[0]==0;bad+=exp[0]==1
  print('PASS genuine native single-ROM row packet composition',len(rows),'cases',good,'valid',bad,'denied',len(rom)-4,'combined ROM words',mx,'max retired',flush=True)
  # First 102 cases are actual seven plan events, aggregate native packet
  # outputs rather than merely comparing synthetic row results.
  native_count=sum(row[16] for row in rows[:102]);assert native_count==593
  print('PASS 593 actual native packed records across seven reference events',flush=True)
  totals=[];cursor=0
  for event,(event_rows,ops) in enumerate(actual_plan_vectors(),3):
   length=len(event_rows);part=rows[cursor:cursor+length];decoded=[]
   for row in part:
    for j in range(row[16]):
     low,flags,value=row[17+j*3:20+j*3];decoded.append((low+65536*(flags&3),{1:255,2:65280,3:65535}[flags>>2],value))
   assert tuple(decoded)==ops
   totals.append(dict(event=event,rows=length,packets=len(decoded),retirements=sum(retired[cursor:cursor+length])));cursor+=length
  assert cursor==102
  print('PACK_LEDGER',json.dumps(totals,separators=(',',':')),flush=True)
  spec=ROOT/'Spec/atlas_writer_damage_row_pack_v1.json'
  assert totals==json.loads(spec.read_text()),'packed row ledger drift'
  if mutations:
   changed=(408,153,1,0,0,16383,0,*([0]*8))
   blank=(0,0,1,*([0]*12))
   low=(1,0,1,0,0,1,0,*([0]*8))
   variants=(('bad mask code','(WPA_MASK_LOW)\n@4\nD=A','(WPA_MASK_LOW)\n@8\nD=A',low),
             ('drop packed high carry','@12403\nM=M+1','@12403\nM=M',changed),
             ('emit untouched word','(WPA_EMPTY)\n@12405\nD=M','(WPA_EMPTY)\n@WPA_MASK_LOW\n0;JMP\n@12405\nD=M',blank),
             ('do not clear packet padding','(WPA_CLEAR_NEXT)\n@12399\nA=M\nM=0','(WPA_CLEAR_NEXT)\n@12399\nA=M\nM=M',blank))
   for i,(name,old,new,v) in enumerate(variants):
    assert source.count(old)==1,(name,source.count(old));a=d/f'mutant{i}.asm';a.write_text('@WR_DAMAGE_ROW_PACK\n0;JMP\n(DONE)\n@DONE\n0;JMP\n'+source.replace(old,new));o=d/f'mutant{i}.hack'
    subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(a),'-o',str(o)],check=True,stdout=subprocess.DEVNULL);m=[int(x,2) for x in o.read_text().splitlines()]
    cpu.pc=0;cpu.a=0x5aa5;cpu.d=0xface;cpu.ram[BASE:END+1]=[0xbeef]*(END-BASE+1);cpu.ram[12330]=2;cpu.ram[12311:12314]=v[:3];cpu.ram[12203:12215]=v[3:]
    for _ in range(12000):
     cpu.step(m[cpu.pc])
     if cpu.pc==2:break
    else:raise AssertionError(('mutant timeout',name))
    assert tuple(cpu.ram[12331:12399])!=expected(v),('mutation escaped',name);print('REJECTED',name,flush=True)
   # Inject a noncanonical mask only after a real earlier packet was
   # generated. The wrapper must clear the full output, not merely fail.
   old='@12404\nD=M\n@WPA_EMPTY\nD;JEQ'
   new='@12332\nD=M\n@1\nD=D-A\n@WPA_FAULT_DONE\nD;JNE\n@12404\nM=1\n(WPA_FAULT_DONE)\n'+old
   assert source.count(old)==1
   a=d/'latefault.asm';a.write_text('@WR_DAMAGE_ROW_PACK\n0;JMP\n(DONE)\n@DONE\n0;JMP\n'+source.replace(old,new));o=d/'latefault.hack'
   subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(a),'-o',str(o)],check=True,stdout=subprocess.DEVNULL);m=[int(x,2) for x in o.read_text().splitlines()]
   v=changed;cpu.pc=0;cpu.a=0x5aa5;cpu.d=0xface;cpu.ram[BASE:END+1]=[0xbeef]*(END-BASE+1);cpu.ram[12330]=2;cpu.ram[12311:12314]=v[:3];cpu.ram[12203:12215]=v[3:]
   saw_packet=False
   for _ in range(12000):
    cpu.step(m[cpu.pc]);saw_packet|=cpu.ram[12332]==1
    if cpu.pc==2:break
   else:raise AssertionError('late fault timeout')
   assert saw_packet and tuple(cpu.ram[12331:12399])==(1,0,*([0]*66))
   assert all(x==0 for x in cpu.ram[12399:END+1]);print('PASS late internal mask fault clears prior packet and all padding',flush=True)
  (d/'pack.hex').write_text(''.join(f'{v:04x}\n' for v in rom));(d/'cases.hex').write_text(''.join(' '.join(f'{v:04x}' for v in row)+'\n' for row in rows))
  hw=ROOT/'Hardware';lib=iv/'lib/x86_64-linux-gnu/ivl';exe=d/'sim';alias=d/'hack_cpu.sv';s=(hw/'hack_cpu.sv').read_text();old='hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),';assert s.count(old)==1;alias.write_text(s.replace(old,'wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),'))
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_writer_damage_row_pack',f'-Ptb_atlas_writer_damage_row_pack.ROM_WORDS={len(rom)}',f'-Ptb_atlas_writer_damage_row_pack.CASES={len(rows)}','-o',str(exe),str(alias),str(hw/'tb_atlas_writer_damage_row_pack.sv')],check=True)
  subprocess.run([str(iv/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=240)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');p.add_argument('--mutations',action='store_true');a=p.parse_args();run(a.iverilog_root.resolve(),a.mutations)
