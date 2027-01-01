#!/usr/bin/env python3
"""Pure native packed-operation decoder: independent Python and actual Hack RTL fixtures."""
import argparse,random,subprocess,sys,tempfile
from pathlib import Path
from hack_ref import Hack
from atlas_writer_dirty import NWORDS
ROOT=Path(__file__).resolve().parents[1];BASE=12020
MASKS={1:255,2:65280,3:65535}

def reference(v):
 low,flags,value,pvalid,plow,phi=v;hi=flags&3;addr=(hi<<16)|low;mask=MASKS.get(flags>>2)
 if mask is None or addr>=NWORDS or value&~mask:return (1,0,0,0,0,0,0)
 if pvalid==0:
  if plow or phi:return (1,0,0,0,0,0,0)
 elif pvalid==1:
  previous=(phi<<16)|plow
  if phi>3 or previous>=NWORDS or previous>=addr:return (1,0,0,0,0,0,0)
 else:return (1,0,0,0,0,0,0)
 return (0,addr//4096,addr%4096,mask,value,low,hi)

def cases():
 rng=random.Random(222);out=[]
 def valid(a,m,p=None,val=0):
  return (a&65535,((a>>16)&3)|(m<<2),val&MASKS[m],int(p is not None),0 if p is None else p&65535,0 if p is None else p>>16)
 # Test every 4096-word boundary and final partial bank, high-bit and
 # unsigned ordering boundaries, and all byte-mask variants.
 addresses=set([0,1,32767,32768,32769,65534,65535,65536,65537,131071,131072,196607,196608,NWORDS-1])
 for b in range(51):addresses.update(a for a in (b*4096-1,b*4096,b*4096+1) if 0<=a<NWORDS)
 for a in sorted(addresses):
  for m in MASKS:
   out.append(valid(a,m,val=0xffff));out.append(valid(a,m,a-1 if a else None,0xa55a));out.append(valid(a,m,a,0xdead))
   if a+1<NWORDS:out.append(valid(a,m,a+1))
 for flags in (*range(32),32767,32768,65535):out.append((0,flags,0,0,0,0))
 for a in (NWORDS,NWORDS+1,0x3ffff):out.append((a&65535,(a>>16)|4,0,0,0,0))
 for v in ((0,4,256,0,0,0),(0,8,1,0,0,0),(1,4,1,0,1,0),(1,4,1,0,0,1),(1,4,1,2,0,0),(1,4,1,65535,0,0),(0,4,1,1,65535,65535),(0,4,1,1,8352,3)):
  out.append(v)
 for _ in range(3000):
  a=rng.randrange(NWORDS);m=rng.choice(tuple(MASKS));p=rng.randrange(a) if a and rng.randrange(2) else None
  out.append(valid(a,m,p,rng.randrange(65536)))
 for _ in range(3000):out.append(tuple(rng.randrange(65536) for _ in range(6)))
 return out

class Bounded(Hack):
 def read(self,a):
  assert BASE<=a<=BASE+16,('out-of-scratch read',self.pc,a);return super().read(a)
 def write(self,a,v):
  assert BASE+7<=a<=BASE+16,('out-of-scratch write',self.pc,a);super().write(a,v)

def run(iv,exhaustive=False,mutations=False):
 source=ROOT/'Software/os/graphics_dirty_packet_decode.asm';vectors=cases()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);asm=d/'decode.asm';asm.write_text('@WD_PACKET_DECODE\n0;JMP\n(WD_DONE)\n@WD_DONE\n0;JMP\n'+source.read_text());out=d/'decode.hack'
  subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(asm),'-o',str(out)],check=True)
  rom=[int(x,2) for x in out.read_text().splitlines()];cpu=Bounded();rows=[];max_steps=0;good=bad=0;steps_by_status={0:0,1:0}
  for v in vectors:
   exp=reference(v);cpu.pc=0;cpu.a=0xa55a;cpu.d=0xface;cpu.ram[BASE:BASE+17]=[2,*v,*([0xface]*10)]
   for n in range(400):
    cpu.step(rom[cpu.pc])
    if cpu.pc==2:break
   else:raise AssertionError(('timeout',v,cpu.pc))
   assert tuple(cpu.ram[BASE+7:BASE+14])==exp,(v,exp,cpu.ram[BASE+7:BASE+14]);assert cpu.ram[BASE:BASE+7]==[2,*v] and cpu.ram[BASE+14:BASE+17]==[0]*3
   max_steps=max(max_steps,n+1);steps_by_status[exp[0]]=max(steps_by_status[exp[0]],n+1);good+=exp[0]==0;bad+=exp[0]==1;rows.append((*v,*exp))
  assert good>3000 and bad>3000
  if exhaustive:
   # Every address, across the complete 204,960-word logical surface;
   # all 65,536 flags for a canonical zero address/value. These extra
   # cases execute actual assembled guest code but not the full RTL loop.
   def extra(v):
    exp=reference(v);cpu.pc=0;cpu.a=0xa55a;cpu.d=0xface;cpu.ram[BASE:BASE+17]=[2,*v,*([0xface]*10)]
    for i in range(400):
     cpu.step(rom[cpu.pc])
     if cpu.pc==2:break
    else:raise AssertionError(('exhaustive timeout',v))
    assert tuple(cpu.ram[BASE+7:BASE+14])==exp and cpu.ram[BASE:BASE+7]==[2,*v] and cpu.ram[BASE+14:BASE+17]==[0]*3
    return i+1
   worst=0
   for a in range(NWORDS):
    p=max(0,a-1);maskcode=a%3+1;v=(a&65535,(a>>16)|(maskcode<<2),0xace0&MASKS[maskcode],int(a>0),p&65535 if a else 0,p>>16 if a else 0);worst=max(worst,extra(v))
   for flags in range(65536):worst=max(worst,extra((0,flags,0,0,0,0)))
   print(f'PASS every {NWORDS} legal address and all 65536 flag words in native functional decoder, max {worst} retired',flush=True)
  if mutations:
   original=source.read_text();variants=(
    ('off-by-one upper address','@8352\nD=D-A\n@WDP_RETURN\nD;JGE','@8352\nD=D-A\n@WDP_RETURN\nD;JGT',1,(8352,7,0,0,0,0)),
    ('allow duplicate address','@12025\nD=D-M\n@WDP_RETURN\nD;JLE','@12025\nD=D-M\n@WDP_RETURN\nD;JLT',1,(1,4,0,1,1,0)),
    ('ignore value mask','@12023\nD=D-M\n@WDP_RETURN\nD;JNE','@12023\nD=0\n@WDP_RETURN\nD;JNE',1,(0,4,256,0,0,0)),
    ('ignore reserved flag bits','@15\nD=D-A\n@WDP_RETURN\nD;JGT','@15\nD=D-A\n@WDP_RETURN\nD;JLT',1,(0,20,0,0,0,0)))
   for i,(name,old,new,count,v) in enumerate(variants):
    assert original.count(old)>=count;ma=d/f'mutant{i}.asm';ma.write_text('@WD_PACKET_DECODE\n0;JMP\n(WD_DONE)\n@WD_DONE\n0;JMP\n'+original.replace(old,new,count));mo=d/f'mutant{i}.hack'
    subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(ma),'-o',str(mo)],check=True,stdout=subprocess.DEVNULL)
    code=[int(x,2) for x in mo.read_text().splitlines()];cpu.pc=0;cpu.a=0xa55a;cpu.d=0xface;cpu.ram[BASE:BASE+17]=[2,*v,*([0xface]*10)]
    for n in range(400):
     cpu.step(code[cpu.pc])
     if cpu.pc==2:break
    else:raise AssertionError(('mutant timeout',name))
    assert tuple(cpu.ram[BASE+7:BASE+14])!=reference(v),('mutation escaped',name,v);print('REJECTED',name,flush=True)
  print(f'PASS {len(vectors)} actual native Hack decoder cases, {good} accepted/{bad} denied, {len(rom)-4} helper ROM words, max {max_steps} retired; status budget {steps_by_status}',flush=True)
  (d/'decode.hex').write_text(''.join(f'{v:04x}\n' for v in rom));(d/'cases.hex').write_text(''.join(' '.join(f'{a:04x}' for a in v)+'\n' for v in rows))
  hw=ROOT/'Hardware';lib=iv/'lib/x86_64-linux-gnu/ivl';exe=d/'sim';alias=d/'hack_cpu.sv';s=(hw/'hack_cpu.sv').read_text();old='hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),';assert s.count(old)==1;alias.write_text(s.replace(old,'wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),'))
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_writer_damage_decode',f'-Ptb_atlas_writer_damage_decode.ROM_WORDS={len(rom)}',f'-Ptb_atlas_writer_damage_decode.CASES={len(vectors)}','-o',str(exe),str(alias),str(hw/'tb_atlas_writer_damage_decode.sv')],check=True)
  subprocess.run([str(iv/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=240)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');p.add_argument('--exhaustive',action='store_true');p.add_argument('--mutations',action='store_true');a=p.parse_args();run(a.iverilog_root.resolve(),a.exhaustive,a.mutations)
