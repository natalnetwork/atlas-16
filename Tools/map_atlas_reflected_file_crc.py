"""Reproducible generic gate/LUT6 area proxy. Not Cyclone-V fit."""
import argparse,collections,json,subprocess,tempfile
from pathlib import Path
D=Path(__file__).resolve().parents[1]/"Hardware/experimental"
def lut_depth(module):
 # Longest mapped combinational LUT chain between flop/input endpoints.
 # This is topology only, not a Cyclone V route or timing estimate.
 drivers={}
 for c in module['cells'].values():
  if c['type']=='$lut':
   for y in c['connections']['Y']:drivers[y]=c['connections']['A']
 memo={};active=set()
 def visit(bit):
  if bit not in drivers:return 0
  if bit in memo:return memo[bit]
  if bit in active:raise ValueError('LUT combinational cycle')
  active.add(bit);v=1+max((visit(x) for x in drivers[bit]),default=0);active.remove(bit);memo[bit]=v;return v
 return max((visit(x) for x in drivers),default=0)
def run(yosys,abc):
 result={}
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for mode in (0,1):
   result[str(mode)]={}
   for stage,extra in (('generic',''),('lut6',f'abc -exe {abc} -lut 6; opt_clean;')):
    f=t/'out.json';script=f'read_verilog -sv {D/"atlas_reflected_file_crc.sv"}; chparam -set PARALLEL {mode} atlas_reflected_file_crc; synth -noabc -top atlas_reflected_file_crc; {extra} check -assert; scc -expect 0; stat; write_json {f}'
    subprocess.run([yosys,'-Q','-p',script],check=True,capture_output=True,text=True)
    m=json.loads(f.read_text())['modules']['atlas_reflected_file_crc'];c=collections.Counter(x['type'] for x in m['cells'].values())
    result[str(mode)][stage]={'cells':sum(c.values()),'flipflops':sum(v for k,v in c.items() if 'DFF' in k),'lut6_proxy':c['$lut'],'max_lut_chain':lut_depth(m),'cell_types':dict(c),'no_scc':True,'physical':False}
 return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--yosys',required=True);p.add_argument('--abc',required=True);p.add_argument('--report',type=Path);a=p.parse_args()
 r=run(str(Path(a.yosys).resolve()),str(Path(a.abc).resolve()));print(json.dumps(r,indent=2))
 if a.report:a.report.write_text(json.dumps(r,indent=2)+'\n')
