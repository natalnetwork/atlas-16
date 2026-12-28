#!/usr/bin/env python3
"""Assemble real text terminal fixture, independently verify every CPU-published cell."""
from pathlib import Path
import argparse,subprocess,sys,shutil,hashlib
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];EXP=ROOT/'Hardware/experimental'

class TerminalModel:
 def __init__(self):self.init()
 def init(self):self.cells=[0x1e20]*3604;self.x=self.y=0
 def newline(self):
  self.x=0;self.y+=1
  if self.y==34:self.cells=self.cells[106:]+[0x1e20]*106;self.y=33
 def put(self,c):
  if c==10:self.newline();return
  if c==13:self.x=0;return
  if c==8:
   if self.x:self.x-=1;self.cells[self.y*106+self.x]=0x1e20
   return
  if not (32<=c<127 or 160<=c<=255):c=63
  self.cells[self.y*106+self.x]=0x1e00|c;self.x+=1
  if self.x==106:self.newline()

class Fixture:
 def __init__(self):self.model=TerminalModel();self.code=[];self.calls=0
 def call(self,name):
  mark=f'RETURN_{self.calls}';self.calls+=1
  self.code.extend([f'@{mark}','D=A','@13610','M=D',f'@{name}','0;JMP',f'({mark})'])
 def put(self,c):
  self.model.put(c);self.code.extend([f'@{c}','D=A','@13608','M=D']);self.call('TEXT854_PUTC')
 def text(self,s):
  for c in s.encode('latin-1'):self.put(c)
 def repeat(self,c,n):
  for _ in range(n):self.model.put(c)
  mark=f'LOOP_{self.calls}';self.code.extend([f'@{n}','D=A','@13615','M=D',f'({mark})',f'@{c}','D=A','@13608','M=D']);self.call('TEXT854_PUTC')
  self.code.extend(['@13615','MD=M-1',f'@{mark}','D;JGT'])
 def init(self):self.model.init();self.call('TEXT854_INIT')
 def build(self):
  self.init();self.repeat(ord('X'),106);self.text('AB\bC\rZ\nÄÖÜ äöü ß ç ñ á\n');self.put(127)
  self.repeat(10,32);self.text('BOTTOM\nSCROLL');a=self.model.cells[:]
  self.call('TEXT854_FLUSH');self.call('TEXT854_FLUSH');self.code.extend(['@13609','D=M','@13616','M=D'])
  self.code.extend(['(WAIT)','@24705','D=M','@1','D=D&A','@WAIT','D;JEQ'])
  self.init();self.text('ATLAS16 | NATIVE HACK+ TEXT CONSOLE | 106 x 34\n');self.repeat(ord('-'),106)
  self.put(10);self.text('Native Assembly writes a text shadow, publishes a complete frame.\n\n')
  self.text('ATLAS> HELP\n');self.text('HELLO FROM THE TEXT PLANE\n');self.text('ÄÖÜ äöü ß   Português: ç ã á ê ú\n\n')
  self.text('Cursor test: AB\bC\n');self.text('Width test:');self.repeat(ord('.'),95)
  self.text('This line wrapped from column 106.\n');self.text('ATLAS> ');b=self.model.cells[:]
  self.call('TEXT854_FLUSH');self.code.extend(['@13609','D=M','@13617','M=D','@12345','D=A','@13618','M=D','(STOP)','@STOP','0;JMP'])
  self.code.append((ROOT/'Software/os/text854.asm').read_text());return '\n'.join(self.code)+'\n',a,b

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('outdir',type=Path);args=p.parse_args();d=args.outdir.resolve();d.mkdir(parents=True,exist_ok=False)
 source,a,b=Fixture().build();(d/'native-text.asm').write_text(source)
 subprocess.run([sys.executable,str(ROOT/'Software/tools/hackasm.py'),str(d/'native-text.asm'),'-o',str(d/'native-text.hack')],check=True)
 words=[int(s,2) for s in (d/'native-text.hack').read_text().splitlines()];assert len(words)<32768
 (d/'native-text.hex').write_text(''.join(f'{v:04x}\n' for v in words+[0]*(32768-len(words))))
 for name,cells in [('expected-a.hex',a),('expected-b.hex',b)]: (d/name).write_text(''.join(f'{v:04x}\n' for v in cells))
 shutil.copyfile(EXP/'atlas_text8x14.hex',d/'atlas_text8x14.hex')
 tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl'
 cc=[str(tool/'bin/iverilog'),'-B',str(lib)] if tool.exists() else ['iverilog'];vm=[str(tool/'bin/vvp'),'-M',str(lib)] if tool.exists() else ['vvp']
 subprocess.run([*cc,'-g2012','-s','tb_atlas_854_text_cpu','-o',str(d/'native.vvp'),str(ROOT/'Hardware/hack_cpu.sv'),str(EXP/'atlas_854_scanout.sv'),str(EXP/'atlas_854_text_mode.sv'),str(EXP/'atlas_854_text_mmio.sv'),str(EXP/'tb_atlas_854_text_cpu.sv')],check=True,cwd=d)
 subprocess.run([*vm,str(d/'native.vvp')],check=True,cwd=d)
 im=Image.open(d/'native-frame.ppm');assert im.size==(1280,720);im.load();im.save(d/'Atlas16-Native-Textmode-RTL.png');print('PASS native text captured',hashlib.sha256((d/'Atlas16-Native-Textmode-RTL.png').read_bytes()).hexdigest())
if __name__=='__main__':main()
