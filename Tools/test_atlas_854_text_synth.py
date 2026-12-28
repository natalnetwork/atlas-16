#!/usr/bin/env python3
"""Generic synthesis shape only; not a Cyclone V fit/timing claim."""
from pathlib import Path
import subprocess,tempfile,json,argparse
ROOT=Path(__file__).resolve().parents[1];EXP=ROOT/'Hardware/experimental'
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--yosys',type=Path,default=ROOT.parent/'toolchain/yosys/root/usr/bin/yosys');a=p.parse_args()
with tempfile.TemporaryDirectory() as td:
 out=Path(td)/'text.json'
 subprocess.run([str(a.yosys.resolve()),'-Q','-T','-p',f'read_verilog -sv atlas_854_scanout.sv atlas_854_text_mode.sv; hierarchy -check -top atlas_854_text_mode; flatten; proc; opt; memory -nomap; opt; check -assert; scc -expect 0; select -assert-none t:$mul t:$div t:$mod t:$dlatch; write_json {out}'],cwd=EXP,check=True)
 cells=json.loads(out.read_text())['modules']['atlas_854_text_mode']['cells']
 def shape(n,expected):
  c=cells[n];assert c['type']=='$mem_v2';p=c['parameters'];assert [int(p[k],2) for k in ('WIDTH','SIZE','RD_PORTS','WR_PORTS','RD_CLK_ENABLE','WR_CLK_ENABLE')]==expected,(n,p)
 for n in ('text0','text1'):
  shape(n,[16,3604,1,1,1,1]);c=cells[n];assert c['connections']['RD_CLK']!=c['connections']['WR_CLK']
 shape('font_rom',[8,4096,1,0,1,0])
 print(f'PASS generic text RTL shape: {len(cells)} cells, two 3604x16 dual-clock RAMs, synchronous 4096x8 font ROM, no div/mul/mod/latch/SCC')
