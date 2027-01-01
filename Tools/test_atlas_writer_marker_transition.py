#!/usr/bin/env python3
"""Actual native 16-word marker transitions against independent pure model."""
import argparse,random,subprocess,sys,tempfile
from pathlib import Path
from hack_ref import Hack
from atlas_writer_marker_state import Marker,begin,MAX
from atlas_writer_marker_native import source,transition_source
ROOT=Path(__file__).resolve().parents[1]
def fixture(m,op,owner=8,epoch=9,font=0,front=0,target=0,generation=0,trust=1,drain=1,verify=1,uncertain=0,font_exact=1):
 return (tuple([0]*16 if m is None else m.pack() if isinstance(m,Marker) else m), (op,owner,epoch&65535,epoch>>16,font,front,target,generation&65535,generation>>16,trust,drain,verify,uncertain,font_exact))
def expected(old,inp):
 op,owner,elo,ehi,font,front,target,glo,ghi,trust,drain,verify,uncertain,font_exact=inp;epoch=elo+(ehi<<16);g=glo+(ghi<<16)
 if trust!=1:return (1,*([0]*16))
 if op==5:return (0,*([0]*16))
 if op==0:m=begin(owner,epoch,font,front,trusted=True)
 else:
  try:m=Marker.parse(old)
  except ValueError:m=None
  if m is not None:
   if op==1:m=m.prepare(owner,epoch,font,front,target,trusted=True,drained=(drain==1))
   elif op==2:m=m.commit(owner,epoch,font,target,g,front,trusted=True,verified=(verify==1),drained=(drain==1))
   elif op==3:m=m.abort(trusted=True,uncertain=(uncertain!=0))
   elif op==4:m=m if m.pair(owner,epoch,font,front,trusted=True,drained=(drain==1),font_exact=(font_exact==1)) is not None else None
   elif op==6:m=m.drop(owner,epoch,font,front,trusted=True,drained=(drain==1))
   elif op==7:m=m.rebind(owner,epoch,font,front,trusted=True,drained=(drain==1))
   else:m=None
 return (0,*m.pack()) if m is not None else (1,*([0]*16))
def vectors():
 v=[];rng=random.Random(222);x=begin(8,9,0,2,trusted=True)
 v.append(fixture(None,0,front=2))
 for i in range(150):
  target=0 if x.front==2 else 1-x.front
  v.append(fixture(x,1,front=x.front,target=target))
  p=x.prepare(8,9,0,x.front,target,trusted=True,drained=True)
  v.append(fixture(p,2,front=target,target=target,generation=p.generation))
  v.append(fixture(p,2,front=target,target=target,generation=p.generation,verify=0))
  v.append(fixture(p,2,front=target,target=target,generation=p.generation+1))
  v.append(fixture(p,3));v.append(fixture(p,6,front=target));v.append(fixture(p,6,front=2));v.append(fixture(p,7,font=1,front=target));v.append(fixture(p,7,font=2,front=target))
  if i%5==0:x=p.abort(trusted=True,uncertain=False)
  else:x=p.commit(8,9,0,target,p.generation,target,trusted=True,verified=True,drained=True)
  v.append(fixture(x,4,front=x.front))
  old,inp=fixture(x,rng.randrange(6),front=x.front,target=target,generation=x.generation)
  w=list(old);w[rng.randrange(16)]^=1<<rng.randrange(16);v.append((tuple(w),inp))
 for g in (0x7fff,0x8000,0xffff,0x10000,0x7fffffff,0x80000000,MAX):
  x=Marker(8,9,0,g,(g-1,g),1)
  v.extend((fixture(x,1,front=1,target=0),fixture(x,4,front=1)))
  if g!=MAX:
   p=x.prepare(8,9,0,1,0,trusted=True,drained=True);v.append(fixture(p,2,front=0,target=0,generation=p.generation))
 x=Marker(8,9,0,2,(1,2),1)
 for op in range(9):
  for i in range(14):
   old,inp=fixture(x,op,front=1,target=0,generation=3);q=list(inp);q[i]=65535;v.append((old,tuple(q)))
 return v
class CPU(Hack):
 def read(self,a):
  assert 12500<=a<=12560,('read scope',a,self.pc);return super().read(a)
 def write(self,a,v):
  assert a in (12500,12517) or 12535<=a<=12560,('write scope',a,self.pc);super().write(a,v)
def run(iv,mutations=False):
 vectors_=vectors()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);a=d/'transition.asm';a.write_text('@WR_MARKER_TRANSITION\n0;JMP\n(DONE)\n@DONE\n0;JMP\n'+transition_source()+source());o=d/'transition.hack';subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(a),'-o',str(o)],check=True);rom=[int(x,2) for x in o.read_text().splitlines()];cpu=CPU();rows=[];mx=good=bad=0
  for old,inp in vectors_:
   want=expected(old,inp);cpu.pc=0;cpu.a=0x5aa5;cpu.d=0xface;cpu.ram[12500:12561]=[0xbeef]*61;cpu.ram[12501:12517]=old;cpu.ram[12520]=2;cpu.ram[12521:12535]=inp
   for n in range(1500):
    cpu.step(rom[cpu.pc])
    if cpu.pc==2:break
   else:raise AssertionError(('timeout',old,inp))
   got=tuple(cpu.ram[12535:12552]);assert got==want,(old,inp,want,got)
   assert cpu.ram[12501:12517]==list(old) and cpu.ram[12520:12535]==[2,*inp] and cpu.ram[12500]==cpu.ram[12517]==0 and not any(cpu.ram[12552:12561])
   rows.append((*old,*inp,*want));mx=max(mx,n+1);good+=want[0]==0;bad+=want[0]!=0
  print('PASS native marker transitions',len(rows),'cases',good,'valid',bad,'denied',len(rom)-4,'combined ROM words',mx,'max retired',flush=True)
  if mutations:
   old=Marker(8,9,0,2,(1,2),1);p=old.prepare(8,9,0,1,0,trusted=True,drained=True)
   variants=(('wrap generation','@12506\nD=M+1\n@WMT_DENY\nD;JEQ','@12506\nD=M+1\n@WMT_DENY\nD;JNE',fixture(Marker(8,9,0,MAX,(MAX-1,MAX),1),1,front=1,target=0)),
             ('clear wrong target validity','@12543\nM=0\n@12544\nM=0\n@12507\nD=M\n@2\nD=D&A','@12543\nM=0\n@12544\nM=0\n@12507\nD=M\n@1\nD=D&A',fixture(old,1,front=1,target=0)),
             ('accept unverified commit','@12532\nD=M\n@1\nD=D-A\n@WMT_DENY\nD;JNE','@12532\nD=M\n@1\nD=0\n@WMT_DENY\nD;JNE',fixture(p,2,front=0,target=0,generation=p.generation,verify=0)),
             ('drop leaves stale validity','@12547\nM=D\n@12542\nM=0\n@12543','@12547\nM=D\n@12542\nM=M\n@12543',fixture(old,6,front=0)),
             ('accept nonadjacent pair','@12555\nD=M\n@12510\nD=D-M\n@WMT_DENY\nD;JNE','@12555\nD=M\n@12510\nD=0\n@WMT_DENY\nD;JNE',fixture(Marker(8,9,0,4,(1,4),1),4,front=1)))
   raw=transition_source()+source()
   for i,(name,old,new,(v,inp)) in enumerate(variants):
    assert raw.count(old)==1,(name,raw.count(old));a=d/f'mutant{i}.asm';a.write_text('@WR_MARKER_TRANSITION\n0;JMP\n(DONE)\n@DONE\n0;JMP\n'+raw.replace(old,new));o=d/f'mutant{i}.hack'
    subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(a),'-o',str(o)],check=True,stdout=subprocess.DEVNULL);m=[int(x,2) for x in o.read_text().splitlines()]
    cpu.pc=0;cpu.a=0x5aa5;cpu.d=0xface;cpu.ram[12500:12561]=[0xbeef]*61;cpu.ram[12501:12517]=v;cpu.ram[12520]=2;cpu.ram[12521:12535]=inp
    for _ in range(1500):
     cpu.step(m[cpu.pc])
     if cpu.pc==2:break
    else:raise AssertionError(('mutant timeout',name))
    assert tuple(cpu.ram[12535:12552])!=expected(v,inp),('mutation escaped',name);print('REJECTED',name,flush=True)
  (d/'transition.hex').write_text(''.join(f'{v:04x}\n' for v in rom));(d/'cases.hex').write_text(''.join(' '.join(f'{v:04x}' for v in row)+'\n' for row in rows))
  hw=ROOT/'Hardware';lib=iv/'lib/x86_64-linux-gnu/ivl';exe=d/'sim';alias=d/'hack_cpu.sv';s=(hw/'hack_cpu.sv').read_text();old='hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),';assert s.count(old)==1;alias.write_text(s.replace(old,'wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),'))
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_writer_marker_transition',f'-Ptb_atlas_writer_marker_transition.ROM_WORDS={len(rom)}',f'-Ptb_atlas_writer_marker_transition.CASES={len(rows)}','-o',str(exe),str(alias),str(hw/'tb_atlas_writer_marker_transition.sv')],check=True)
  subprocess.run([str(iv/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=240)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');p.add_argument('--mutations',action='store_true');a=p.parse_args();run(a.iverilog_root.resolve(),a.mutations)
