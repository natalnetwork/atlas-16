#!/usr/bin/env python3
"""Structural RTL test: current word-address compare may not recompute from X."""
import argparse,json,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main(yosys):
 with tempfile.TemporaryDirectory() as td:
  out=Path(td)/'scan.json'
  rtl=ROOT/'Hardware/experimental/atlas_854_scanout.sv'
  subprocess.run([str(yosys),'-Q','-T','-p',f'read_verilog -sv {rtl}; hierarchy -check -top atlas_854_scanout; proc; opt; check -assert; write_json {out}'],check=True,stdout=subprocess.DEVNULL)
  m=json.loads(out.read_text())['modules']['atlas_854_scanout'];cells=m['cells']
  driver={}
  for c in cells.values():
   for p,d in c['port_directions'].items():
    if d=='output':
     for bit in c['connections'][p]:
      if isinstance(bit,int):driver[bit]=c
  seen=set();todo=list(m['ports']['word_addr']['bits'])
  stops=0
  while todo:
   b=todo.pop()
   if b in seen or not isinstance(b,int):continue
   seen.add(b);c=driver.get(b)
   if not c:continue
   if 'dff' in c['type'].lower():
    stops+=1;continue
   for p,d in c['port_directions'].items():
    if d=='input':todo.extend(c['connections'][p])
  x=set(m['ports']['source_x']['bits'])
  assert not (seen & x), 'current word_addr still has combinational path from source_x'
  assert stops>0,'word_addr does not depend on any captured state'
  print('PASS no combinational source_x -> current word_addr; sequential boundary retained')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--yosys',type=Path,required=True);a=p.parse_args();main(a.yosys.resolve())
