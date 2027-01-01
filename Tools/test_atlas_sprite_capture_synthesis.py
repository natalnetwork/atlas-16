#!/usr/bin/env python3
"""Verify the explicit metadata capture boundary in generic Yosys IR."""
import json,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 with tempfile.TemporaryDirectory() as td:
  p=Path(td)/'net.json';src=ROOT/'Hardware/atlas_sprite_cache.sv'
  y=ROOT.parent/'toolchain/yosys/usr/bin/yosys'
  script=f'read_verilog -sv {src}; hierarchy -check -top atlas_sprite_cache -chparam WIDE_720 1; proc; opt; memory -nomap; opt; check -assert; scc -expect 0; write_json {p}'
  subprocess.run([str(y),'-Q','-T','-q','-p',script],check=True,capture_output=True)
  r=json.loads(p.read_text())['modules']['atlas_sprite_cache'];ports=r['ports'];sys=ports['sys_clk']['bits'][0];pix=ports['pixel_clk']['bits'][0]
  cells=r['cells'];nets=r['netnames'];total=0
  for field,width in (('frame',16),('present',16),('xs',160),('ys',144),('keys',128),('flags',64)):
   c=cells[field+'_q'];q=c['connections'];assert c['type']=='$mem_v2'
   capture={b for k in (0,1) for b in nets[f'captured_{field}[{k}]']['bits']}
   assert len(capture)==2*width and capture==set(q['RD_DATA']) and q['RD_CLK']==[pix,pix] and set(q['WR_CLK'])=={sys} and c['parameters']['RD_CLK_ENABLE']=='11'
   total+=len(capture)
  assert total==1056
  print('PASS 6 metadata banks / 1056 bits clocked at pixel boundary in generic Yosys netlist; zero combinational SCC; not vendor timing')
if __name__=='__main__':main()
