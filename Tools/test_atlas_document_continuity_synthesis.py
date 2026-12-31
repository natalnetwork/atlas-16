#!/usr/bin/env python3
"""Generic AFSM v1–4 structural synthesis, not FPGA resource/timing proof."""
import argparse,collections,json,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
 p=argparse.ArgumentParser();p.add_argument('--yosys',default='yosys');p.add_argument('--legacy',type=Path,help='optional previous unmodified AFSM source for cell histogram comparison');a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);result={}
  def synth(source,profile,lifetime,continuity=None):
   dest=d/'netlist.json';guard=ROOT/'Hardware/atlas_fpga_continuity_guard.sv'
   params=f'-chparam DOCUMENT_PROFILE {profile} -chparam DOCUMENT_LIFETIME {lifetime}'
   if continuity is not None:params+=f' -chparam DOCUMENT_CONTINUITY {continuity}'
   script=f'read_verilog -sv {guard} {source}; hierarchy -top atlas_file_supervisor_mmio {params}; proc; flatten; opt; check -assert; scc -expect 0; stat; write_json {dest}'
   r=subprocess.run([a.yosys,'-Q','-T','-p',script],capture_output=True,text=True);assert r.returncode==0,r.stderr+r.stdout[-3000:]
   return json.loads(dest.read_text())['modules']['atlas_file_supervisor_mmio']
  for v,(profile,lifetime,continuity) in enumerate(((0,0,0),(1,0,0),(1,1,0),(1,1,1)),1):
   m=synth(ROOT/'Hardware/atlas_file_supervisor_mmio.sv',profile,lifetime,continuity)
   histogram=collections.Counter(c['type'] for c in m['cells'].values())
   assert not any('latch' in typ.lower() for typ in histogram)
   async_regs=[c for c in m['cells'].values() if c['type'] in ('$adff','$adffe')]
   assert len(async_regs)==(3 if v==4 else 0)
   if v==4:
    for name,raw in [('host_seen_raw','continuity_host_reset'),('cpu_seen_raw','continuity_cpu_reset'),('sticky_loss','config_lifetime.guard.loss_async')]:
     n=m['netnames']['config_lifetime.guard.'+name];assert n['attributes'].get('init')=='0'
     drivers=[c for c in async_regs if c['connections'].get('Q')==n['bits']];assert len(drivers)==1
     c=drivers[0];assert int(c['parameters']['ARST_VALUE'],2)==1 and int(c['parameters']['ARST_POLARITY'],2)==1
     assert c['connections']['ARST']==m['netnames'][raw]['bits']
   compared=False
   if a.legacy and v!=4:
    previous=synth(a.legacy.resolve(),profile,lifetime);prior=collections.Counter(c['type'] for c in previous['cells'].values())
    assert prior==histogram,(v,prior,histogram);compared=True
   result[str(v)]={'generic_cells':sum(histogram.values()),'async_preset_registers':len(async_regs),'legacy_cell_histogram_equal':compared,'comb_scc':0,'physical_fit':False}
  print(json.dumps(result,indent=2))
if __name__=='__main__':main()
