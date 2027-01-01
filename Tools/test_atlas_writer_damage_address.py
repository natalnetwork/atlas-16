#!/usr/bin/env python3
"""Isolated native 854x480 RGB332 dirty-row address; no surface ownership."""
import argparse,random,subprocess,sys,tempfile
from pathlib import Path
from hack_ref import Hack
ROOT=Path(__file__).resolve().parents[1]
BASE,OUT,END=12310,12314,12325

def ref(v):
 x,y,n=v
 if not (0<=x<854 and 0<=y<480 and 1<=n<=3 and x+14*n<=854):return (1,0,0,0,0,0,0)
 a=y*427+x//2
 return (0,a&65535,a>>16,a//4096,a%4096,x%2,7*n+x%2)

def vectors():
 out=[]
 for y in range(480):
  for x,n in ((0,1),(1,3),(812,3),(839,1),(840,1),(841,1)):
   out.append((x,y,n))
 for x in range(855):
  for y in (0,153,154,307,308,460,479):
   out.append((x,y,1+x%3))
 rng=random.Random(222)
 for _ in range(1000):out.append((rng.randrange(854),rng.randrange(480),rng.randrange(1,4)))
 for f in range(3):
  for k in (0,1,3,4,479,480,853,854,32767,32768,65535):
   v=[1,1,1];v[f]=k;out.append(tuple(v))
 return out

class Bounded(Hack):
 def read(self,a):
  assert BASE<=a<=END,('read scope',a,self.pc);return super().read(a)
 def write(self,a,v):
  assert OUT<=a<=END,('write scope',a,self.pc);super().write(a,v)

def assemble(d,raw,name='addr'):
 a=d/(name+'.asm');a.write_text('@WR_DAMAGE_ADDRESS\n0;JMP\n(DONE)\n@DONE\n0;JMP\n'+raw);o=d/(name+'.hack')
 subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(a),'-o',str(o)],check=True);return [int(x,2) for x in o.read_text().splitlines()]

def execute(cpu,rom,v):
 cpu.pc=0;cpu.a=0x5aa5;cpu.d=0xface;cpu.ram[BASE:END+1]=[2,*v,*([0xbeef]*(END-OUT+1))]
 for n in range(1000):
  cpu.step(rom[cpu.pc])
  if cpu.pc==2:break
 else:raise AssertionError(('timeout',v))
 assert cpu.ram[BASE:OUT]==[2,*v] and all(x==0 for x in cpu.ram[OUT+7:END+1]);return tuple(cpu.ram[OUT:OUT+7]),n+1

def run(iv,mutations):
 raw=(ROOT/'Software/os/graphics_writer_damage_address.asm').read_text();cases=vectors()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);rom=assemble(d,raw);cpu=Bounded();rows=[];good=bad=mx=0
  for v in cases:
   exp=ref(v);got,n=execute(cpu,rom,v);assert got==exp,(v,exp,got)
   rows.append((*v,*exp));mx=max(mx,n);good+=exp[0]==0;bad+=exp[0]==1
  print('PASS native isolated dirty-row address',len(rows),'cases',good,'valid',bad,'denied',len(rom)-4,'ROM words',mx,'max retired',flush=True)
  if mutations:
   variants=(('wrong stride','@427\nD=A\n@12324','@426\nD=A\n@12324',(0,1,1)),
             ('ignore horizontal extent','@854\nD=D-A\n@WDA_RETURN\nD;JGT','@854\nD=D-A\n@WDA_RETURN\nD;JLT',(841,0,1)),
             ('drop bank carry','@12323\nM=M+1','@12323\nM=M',(0,10,1)),
             ('wrong parity','@1\nD=D&A\n@12319','@1\nD=0\n@12319',(1,0,1)))
   for i,(name,old,new,v) in enumerate(variants):
    assert raw.count(old)==1,(name,raw.count(old));m=assemble(d,raw.replace(old,new),f'mutant{i}');got,_=execute(cpu,m,v);assert got!=ref(v),('mutation escaped',name);print('REJECTED',name,flush=True)
  (d/'addr.hex').write_text(''.join(f'{v:04x}\n' for v in rom));(d/'cases.hex').write_text(''.join(' '.join(f'{v:04x}' for v in row)+'\n' for row in rows))
  hw=ROOT/'Hardware';lib=iv/'lib/x86_64-linux-gnu/ivl';exe=d/'sim';alias=d/'hack_cpu.sv';s=(hw/'hack_cpu.sv').read_text();old='hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),';assert s.count(old)==1;alias.write_text(s.replace(old,'wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),'))
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_writer_damage_address',f'-Ptb_atlas_writer_damage_address.ROM_WORDS={len(rom)}',f'-Ptb_atlas_writer_damage_address.CASES={len(rows)}','-o',str(exe),str(alias),str(hw/'tb_atlas_writer_damage_address.sv')],check=True)
  subprocess.run([str(iv/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=240)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');p.add_argument('--mutations',action='store_true');a=p.parse_args();run(a.iverilog_root.resolve(),a.mutations)
