#!/usr/bin/env python3
"""Generic flattened comparison: opt-in tagged gate must not alter NIC SRAM shape.

This is not Cyclone V synthesis, TimeQuest, CDC STA or physical fit.
"""
import argparse,json,subprocess,tempfile
from pathlib import Path
from test_ne2000_mmio_frontend import FILES,HW,TOP
TAG='atlas_ne2000_tagged_mmio_frontend';GATE='atlas_ne2000_packet_ingress_gate'

def shape(yosys,top,files,work):
 out=work/(top+'.json')
 cmd='read_verilog -sv '+' '.join(str(HW/(f+'.sv')) for f in files)
 cmd+=f'; hierarchy -check -top {top}; flatten; proc; opt; memory -nomap; opt; check -assert; scc -expect 0; write_json {out}'
 subprocess.run([yosys,'-Q','-T','-q','-p',cmd],check=True,timeout=120)
 cells=json.loads(out.read_text())['modules'][top]['cells']
 assert not any('latch' in c['type'].lower() for c in cells.values())
 mem=[];regs=0
 for c in cells.values():
  if c['type']=='$mem_v2':
   p=c['parameters'];mem.append((int(p['SIZE'],2),int(p['WIDTH'],2),int(p['RD_PORTS'],2),int(p['WR_PORTS'],2)))
  if 'dff' in c['type'].lower():regs+=len(c['connections']['Q'])
 return sorted(mem),regs,len(cells)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--yosys',required=True);a=p.parse_args()
 with tempfile.TemporaryDirectory(prefix='atlas-ne-tagshape-') as tmp:
  w=Path(tmp);base=shape(a.yosys,TOP,(TOP,*FILES),w);tag=shape(a.yosys,TAG,(TAG,GATE,TOP,*FILES),w);gate=shape(a.yosys,GATE,(GATE,),w)
  assert base[0]==tag[0],(base,tag)
  assert sorted((size,width) for size,width,*_ in tag[0] if size>=1514)==[(1514,8),(1514,8),(8192,8),(8192,8)],tag
  assert not gate[0],gate
  print('baseline memory/registers/cells:',base)
  print('tagged memory/registers/cells:',tag)
  print('standalone gate memory/registers/cells:',gate)
  print('PASS generic flattened tagged NIC: identical four SRAMs; no latches, logic loops or undriven nets')
if __name__=='__main__':main()
