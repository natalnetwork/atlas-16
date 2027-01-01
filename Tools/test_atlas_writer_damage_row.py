#!/usr/bin/env python3
"""Pure native row-mask planner of one to three 14-pixel cells; no external write."""
import argparse,hashlib,json,random,subprocess,sys,tempfile
from pathlib import Path
from hack_ref import Hack
from atlas_writer_append_damage import Receipt,plan
from test_atlas_protected_direct_launch import FONT,writer_image,import_font,encode_font
from atlas_app import AppMachine,GUI
ROOT=Path(__file__).resolve().parents[1];BASE=12200;OUT=12215;END=12280

def reference(v):
 count,parity,*cells=v
 if not 1<=count<=3 or parity not in (0,1):return (1,0,*([0]*44))
 old=[None]*parity;new=[None]*parity
 for i in range(3):
  om,oc,nm,nc=cells[i*4:i*4+4]
  if i>=count:
   if any((om,oc,nm,nc)):return (1,0,*([0]*44))
   continue
  if not (0<=om<16384 and 0<=nm<16384 and oc in (0,1) and nc in (0,1)) or (oc and om) or (nc and nm):return (1,0,*([0]*44))
  def color(mask,caret,j):return 0x16 if caret and j<2 else 0 if (mask>>j)&1 else 255
  old.extend(color(om,oc,j) for j in range(14));new.extend(color(nm,nc,j) for j in range(14))
 if len(old)&1:old.append(None);new.append(None)
 words=[]
 for i in range(0,len(old),2):
  m=x=0
  for j,shift in ((0,8),(1,0)):
   if old[i+j]!=new[i+j]:m|=255<<shift;x|=new[i+j]<<shift
  words.extend((m,x))
 return (0,len(words)//2,*words,*([0]*(44-len(words))))

def vectors():
 rng=random.Random(222);out=[]
 for count in (1,2,3):
  for parity in (0,1):
   for om,oc,nm,nc in ((0,0,0,1),(0,1,1,0),(0,1,0,0),(0x3fff,0,0,0),(0,0,0x3fff,0),(0x2aaa,0,0x1555,0),(16383,0,16383,0)):
    out.append((count,parity,*([om,oc,nm,nc]*count),*([0]*(12-count*4))))
   for _ in range(100):
    fields=[]
    for _ in range(count):
     for _ in range(2):
      c=rng.randrange(2);fields.extend((0 if c else rng.randrange(16384),c))
    out.append((count,parity,*fields,*([0]*(12-len(fields)))))
 for i in range(14):
  for v in (65535,16384,3):
   row=[1,1,0,1,3,0]+[0]*8;row[i]=v
   if reference(row)[0]:out.append(tuple(row))
 for i in (0,2,3,4,5):
  row=[1,1,0,1,3,0]+[0]*8;row[i]=0x8000;out.append(tuple(row))
 return out

class Bounded(Hack):
 def read(self,a):
  assert BASE<=a<=END,('out-of-scratch read',self.pc,a);return super().read(a)
 def write(self,a,v):
  assert OUT<=a<=END,('out-of-scratch write',self.pc,a);super().write(a,v)

def actual_plan_vectors(normalize=None,address=None):
 f=import_font(FONT,size=14,codepoints=range(32,127));digest=hashlib.sha256(encode_font(f)).hexdigest();app=AppMachine(writer_image(),GUI,editor_services=True,editor_open=True)
 def rec(t,g):return Receipt(t,g,7,3,digest,app.frame)
 back=rec(0,1);app.key(65);front=rec(1,2);events=[];total=0
 for n,k in enumerate((84,76,65,83,8,8,8),3):
  app.key(k);current=rec(back.target,n);ops=plan(back,front,current,f,drained=True,owner=3,epoch=7,front_generation=front.generation,back_generation=back.generation);assert ops is not None
  old,new=back.frame.view.text,current.frame.view.text;rows=[]
  if old!=new:
   start=min(len(old),len(new));end=max(len(old),len(new))+1;x,y,_,_=current.frame.viewport;line=max(17,f.ascent+f.descent);px=x+4+start*14
   def mask(text,col,dy):
    if col>=len(text):return (0,int(col==len(text)))
    g=f.glyphs[ord(text[col])];r=dy-(f.ascent+g.top)
    raw=g.rows[r] if 0<=r<g.height else 0
    if normalize is not None:return (normalize((g.width,g.height,g.left&65535,g.top&65535,f.ascent,line,dy,raw)),0)
    return (raw<<g.left,0)
   for dy in range(line):
    fields=[]
    for col in range(start,end):fields.extend((*mask(old,col,dy),*mask(new,col,dy)))
    v=(end-start,px&1,*fields,*([0]*(12-len(fields))));base=(y+4+dy)*427+px//2
    if address is not None:
     native_base,parity,count=address((px,y+4+dy,end-start));assert (native_base,parity,count)==(base,px&1,7*(end-start)+(px&1));base=native_base
    rows.append((v,base))
  events.append((rows,ops));total+=len(ops);back,front=front,current
 assert total==593
 return events

def run(iv,mutations=False):
 raw=(ROOT/'Software/os/graphics_writer_damage_row.asm').read_text();rows=[];cases=vectors()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);asm=d/'row.asm';asm.write_text('@WR_DAMAGE_ROW\n0;JMP\n(DONE)\n@DONE\n0;JMP\n'+raw);out=d/'row.hack';subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(asm),'-o',str(out)],check=True);rom=[int(x,2) for x in out.read_text().splitlines()];cpu=Bounded();max_steps=0;good=bad=0;ledger=[]
  # Feed native glyph-row results, not a host-normalized mask, into the
  # actual reference-plan rows. Both helpers also have independent RTL tests.
  import test_atlas_writer_glyph_row as glyph
  ga=d/'glyph.asm';ga.write_text('@WR_GLYPH_ROW\n0;JMP\n(DONE)\n@DONE\n0;JMP\n'+(ROOT/'Software/os/graphics_writer_glyph_row.asm').read_text());go=d/'glyph.hack'
  subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(ga),'-o',str(go)],check=True);grom=[int(x,2) for x in go.read_text().splitlines()];gcpu=glyph.Bounded();glyph_calls=glyph_retired=0
  def normalize(v):
   nonlocal glyph_calls,glyph_retired
   gcpu.pc=0;gcpu.a=0x5aa5;gcpu.d=0xface;gcpu.ram[glyph.BASE:glyph.END+1]=[2,*v,*([0xbeef]*(glyph.END-glyph.OUT+1))]
   for k in range(500):
    gcpu.step(grom[gcpu.pc])
    if gcpu.pc==2:break
   else:raise AssertionError(('glyph timeout',v))
   result=tuple(gcpu.ram[glyph.OUT:glyph.OUT+3]);assert result==glyph.reference(v) and result[0]==0
   assert gcpu.ram[glyph.BASE:glyph.OUT]==[2,*v] and all(x==0 for x in gcpu.ram[glyph.OUT+3:glyph.END+1])
   glyph_calls+=1;glyph_retired+=k+1;return result[2]
  import test_atlas_writer_damage_address as addr
  arom=addr.assemble(d,(ROOT/'Software/os/graphics_writer_damage_address.asm').read_text());acpu=addr.Bounded();address_calls=address_retired=0
  def address(v):
   nonlocal address_calls,address_retired
   got,n=addr.execute(acpu,arom,v);assert got==addr.ref(v) and got[0]==0
   address_calls+=1;address_retired+=n;return (got[1]+65536*got[2],got[5],got[6])
  events=actual_plan_vectors(normalize,address);assert events==actual_plan_vectors()
  print('PASS native geometry-to-row handoff',address_calls,'address calls',address_retired,'retirements; exact seven event rows',flush=True)
  print('PASS native glyph-to-row handoff',glyph_calls,'glyph calls',glyph_retired,'retirements; exact seven event rows',flush=True)
  def one(v):
   nonlocal max_steps,good,bad
   exp=reference(v);cpu.pc=0;cpu.a=0x5aa5;cpu.d=0xface;cpu.ram[BASE:END+1]=[2,*v,*([0xbeef]*(END-OUT+1))]
   for n in range(12000):
    cpu.step(rom[cpu.pc])
    if cpu.pc==2:break
   else:raise AssertionError(('timeout',v,cpu.pc))
   actual=tuple(cpu.ram[OUT:OUT+46]);assert actual==exp,(v,exp,actual);assert cpu.ram[BASE:OUT]==[2,*v] and all(x==0 for x in cpu.ram[OUT+46:END+1]);rows.append((*v,*exp));max_steps=max(max_steps,n+1);good+=exp[0]==0;bad+=exp[0]==1;return actual,n+1
  for v in cases:one(v)
  for event,(reference_rows,ops) in enumerate(events,3):
   got=[];retired=0
   for v,base in reference_rows:
    actual,n=one(v);retired+=n;assert actual[0]==0;got.extend((base+i,actual[2+2*i],actual[3+2*i]) for i in range(actual[1]) if actual[2+2*i])
   assert tuple(got)==ops,(event,len(got),len(ops));ledger.append(dict(event=event,rows=len(reference_rows),operations=len(ops),row_retirements=retired))
  assert ledger==json.loads((ROOT/'Spec/atlas_writer_damage_row_v1.json').read_text()),'row planner ledger drift'
  print('PASS native isolated row mask planner',len(rows),'cases',good,'valid',bad,'denied',len(rom)-4,'ROM words',max_steps,'max retired; 593 exact plan operations',flush=True);print(ledger,flush=True)
  if mutations:
   variants=(('ignore old caret blue','@2\nD=A\n@12270\nM=D','@2\nD=0\n@12270\nM=D',(1,1,0,1,0,0,*([0]*8))),
             ('wrong high white byte','(WDR_HIGH_WHITE)\n@255\nD=A\nD=!D','(WDR_HIGH_WHITE)\n@255\nD=A\nD=D',(1,0,1,0,0,0,*([0]*8))),
             ('accept inactive garbage','@12267\nD=D|M\n@WDR_RETURN\nD;JNE','@12267\nD=0\n@WDR_RETURN\nD;JNE',(1,0,0,0,1,0,1,0,0,0,*([0]*4))),
             ('overlap pair pointer','@12272\nM=M+1\nM=M+1','@12272\nM=M+1\nM=M',(2,1,0,0,16383,0,16383,0,0,0,*([0]*4))))
   for i,(name,old,new,v) in enumerate(variants):
    assert raw.count(old)==1;ma=d/f'mutant{i}.asm';ma.write_text('@WR_DAMAGE_ROW\n0;JMP\n(DONE)\n@DONE\n0;JMP\n'+raw.replace(old,new));mo=d/f'mutant{i}.hack'
    subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(ma),'-o',str(mo)],check=True,stdout=subprocess.DEVNULL)
    code=[int(x,2) for x in mo.read_text().splitlines()];cpu.pc=0;cpu.a=0x5aa5;cpu.d=0xface;cpu.ram[BASE:END+1]=[2,*v,*([0xbeef]*(END-OUT+1))]
    for _ in range(12000):
     cpu.step(code[cpu.pc])
     if cpu.pc==2:break
    else:raise AssertionError(('mutant timeout',name))
    assert tuple(cpu.ram[OUT:OUT+46])!=reference(v),('mutation escaped',name);print('REJECTED',name,flush=True)

  (d/'row.hex').write_text(''.join(f'{v:04x}\n' for v in rom));(d/'cases.hex').write_text(''.join(' '.join(f'{v:04x}' for v in row)+'\n' for row in rows))
  hw=ROOT/'Hardware';lib=iv/'lib/x86_64-linux-gnu/ivl';exe=d/'sim';alias=d/'hack_cpu.sv';s=(hw/'hack_cpu.sv').read_text();old='hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),';assert s.count(old)==1;alias.write_text(s.replace(old,'wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),'))
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_writer_damage_row',f'-Ptb_atlas_writer_damage_row.ROM_WORDS={len(rom)}',f'-Ptb_atlas_writer_damage_row.CASES={len(rows)}','-o',str(exe),str(alias),str(hw/'tb_atlas_writer_damage_row.sv')],check=True)
  subprocess.run([str(iv/'bin/vvp'),'-M',str(lib),str(exe)],cwd=d,check=True,timeout=240)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');p.add_argument('--mutations',action='store_true');a=p.parse_args();run(a.iverilog_root.resolve(),a.mutations)
