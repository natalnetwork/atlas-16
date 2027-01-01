#!/usr/bin/env python3
"""Actual pure native validation of 16-word marker, no allocation."""
import argparse,random,subprocess,sys,tempfile
from pathlib import Path
from hack_ref import Hack
from atlas_writer_marker_state import Marker,begin,MAX
from atlas_writer_marker_native import source
ROOT=Path(__file__).resolve().parents[1]
def expected(v):
 try:return int(Marker.parse(v) is None)
 except ValueError:return 1
def vectors():
 r=random.Random(222);x=begin(8,0x1234,0,2,trusted=True);out=[(0,)*16,x.pack()]
 for i in range(250):
  target=0 if x.front==2 else 1-x.front
  p=x.prepare(x.owner,x.epoch,x.font,x.front,target,trusted=True,drained=True);out.append(p.pack())
  if i%5==0:x=p.abort(trusted=True,uncertain=False)
  else:x=p.commit(p.owner,p.epoch,p.font,target,p.generation,target,trusted=True,verified=True,drained=True)
  out.append(x.pack())
  for j in (r.randrange(16),r.randrange(16)):
   w=list(x.pack());w[j]^=1<<r.randrange(16);out.append(tuple(w))
 # Deliberately cover unsigned and carry boundaries of the two generations.
 for g in (0x7fff,0x8000,0xffff,0x10000,0x7fff0000,0x80000000,MAX):
  good=Marker(65535,MAX,1,g,(g-1,g),1,None);out.append(good.pack())
  for j in (4,5,6,7,8,9,10,11,12,13,14,15):
   w=list(good.pack());w[j]^=0x8000;out.append(tuple(w))
 for i in range(300):out.append(tuple(r.randrange(65536) for _ in range(16)))
 return out
class CPU(Hack):
 def read(self,a):
  assert 12500<=a<=12517,('read scope',a,self.pc);return super().read(a)
 def write(self,a,v):
  assert a==12517,('write scope',a,self.pc);super().write(a,v)
def run(iv,mutations=False):
 vectors_=vectors()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);a=d/'marker.asm';a.write_text('@WR_MARKER_VALIDATE\n0;JMP\n(DONE)\n@DONE\n0;JMP\n'+source());o=d/'marker.hack';subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(a),'-o',str(o)],check=True);rom=[int(x,2) for x in o.read_text().splitlines()];cpu=CPU();rows=[];mx=good=bad=0
  for v in vectors_:
   want=expected(v);cpu.pc=0;cpu.a=0x5aa5;cpu.d=0xface;cpu.ram[12500:12518]=[2,*v,0xbeef]
   for n in range(500):
    cpu.step(rom[cpu.pc])
    if cpu.pc==2:break
   else:raise AssertionError(('timeout',v))
   assert cpu.ram[12517]==want,(v,want,cpu.ram[12517]);assert cpu.ram[12500:12517]==[2,*v]
   rows.append((*v,want));mx=max(mx,n+1);good+=want==0;bad+=want!=0
  print('PASS native marker validation',len(rows),'cases',good,'valid',bad,'denied',len(rom)-4,'ROM words',mx,'max retired',flush=True)
  if mutations:
   marker=Marker(8,9,0,2,(1,2),1,None);bad_front=list(marker.pack());bad_front[11]=2
   pending=marker.prepare(8,9,0,1,0,trusted=True,drained=True);bad_pending=list(pending.pack());bad_pending[13]^=1
   bad_mask=list(marker.pack());bad_mask[6]=2
   huge=list(Marker(8,9,0,0x7fff0000,(1,0x7fff0000),1,None).pack());huge[8]=0x8000
   variants=(('front without proven image','@12507\nD=M\n@WMV_FAIL\nD;JNE\n(WMV_PENDING)','@12507\nD=0\n@WMV_FAIL\nD;JNE\n(WMV_PENDING)',bad_front),
             ('ignore pending generation','@12514\nD=M\n@12505\nD=D-M\n@WMV_FAIL\nD;JNE','@12514\nD=M\n@12505\nD=0\n@WMV_FAIL\nD;JNE',bad_pending),
             ('ignore absent slot data','(WMV_SLOT_0_EMPTY)\n@12508\nD=M\n@12509\nD=D|M\n@WMV_FAIL\nD;JNE','(WMV_SLOT_0_EMPTY)\n@12508\nD=0\n@12509\nD=0\n@WMV_FAIL\nD;JNE',bad_mask),
             ('ignore unsigned high greater','(WMV_SLOT_0_HI_NEG)\n@12506\nD=M\n@WMV_FAIL\nD;JGE','(WMV_SLOT_0_HI_NEG)\n@12506\nD=M\n@WMV_SLOT_0_OK\nD;JGE',huge))
   raw=source()
   for i,(name,old,new,v) in enumerate(variants):
    assert raw.count(old)==1 and expected(v)==1,(name,raw.count(old),expected(v))
    a=d/f'mutant{i}.asm';a.write_text('@WR_MARKER_VALIDATE\n0;JMP\n(DONE)\n@DONE\n0;JMP\n'+raw.replace(old,new));o=d/f'mutant{i}.hack'
    subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(a),'-o',str(o)],check=True,stdout=subprocess.DEVNULL);m=[int(x,2) for x in o.read_text().splitlines()]
    cpu.pc=0;cpu.a=0x5aa5;cpu.d=0xface;cpu.ram[12500:12518]=[2,*v,0xbeef]
    for _ in range(500):
     cpu.step(m[cpu.pc])
     if cpu.pc==2:break
    else:raise AssertionError(('mutant timeout',name))
    assert cpu.ram[12517]!=1,('mutation escaped oracle',name);print('REJECTED',name,flush=True)
  (d/'marker.hex').write_text(''.join(f'{v:04x}\n' for v in rom));(d/'cases.hex').write_text(''.join(' '.join(f'{v:04x}' for v in row)+'\n' for row in rows))
  hw=ROOT/'Hardware';lib=iv/'lib/x86_64-linux-gnu/ivl';exe=d/'sim';alias=d/'hack_cpu.sv';s=(hw/'hack_cpu.sv').read_text();old='hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),';assert s.count(old)==1;alias.write_text(s.replace(old,'wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),'))
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_writer_marker_validate',f'-Ptb_atlas_writer_marker_validate.ROM_WORDS={len(rom)}',f'-Ptb_atlas_writer_marker_validate.CASES={len(rows)}','-o',str(exe),str(alias),str(hw/'tb_atlas_writer_marker_validate.sv')],check=True)
  subprocess.run([str(iv/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=240)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');p.add_argument('--mutations',action='store_true');a=p.parse_args();run(a.iverilog_root.resolve(),a.mutations)
