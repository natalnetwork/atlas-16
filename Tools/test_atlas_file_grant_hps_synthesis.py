"""Generic LUT6 structural estimate; not Cyclone V fit/timing or CDC sign-off."""
import argparse,json,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--yosys',required=True,type=Path);p.add_argument('--abc',required=True,type=Path);p.add_argument('--report',type=Path);a=p.parse_args()
 y=a.yosys.resolve();abc=a.abc.resolve();results={}
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)
  for top,names in [('atlas_file_grant_echo',['atlas_file_grant_echo.sv']),('atlas_file_grant_hps',['atlas_file_grant_echo.sv','atlas_ne2000_cdc_mailbox.sv','atlas_file_grant_hps.sv'])]:
   files=' '.join(str(ROOT/'Hardware'/n) for n in names)
   dest=d/(top+'.json')
   cmd=f'read_verilog -sv {files}; hierarchy -check -top {top}; synth -flatten -top {top} -noabc; abc -exe {abc} -lut 6; opt_clean; scc; check; tee -o {dest} stat -json'
   r=subprocess.run([str(y),'-Q','-T','-p',cmd],capture_output=True,text=True);assert r.returncode==0,(top,r.stdout[-2000:],r.stderr)
   assert 'Found 0 SCCs.' in r.stdout and 'Found and reported 0 problems.' in r.stdout
   stat=json.loads(dest.read_text())['design']['num_cells_by_type']
   results[top]={'lut6':stat['$lut'],'ff':sum(v for k,v in stat.items() if 'DFF' in k),'scc':0}
  # The full actual top is checked structurally after process conversion,
  # without claiming board RAM/LUT implementation or absolute address.
  allnames=['atlas_file_authenticated_mmio.sv','atlas_file_hps_bulk_mmio.sv','atlas_file_hps_bulk_bridge.sv','atlas_file_bulk_mover.sv','atlas_file_guest_mmio.sv','atlas_file_transport.sv','atlas_ne2000_cdc_mailbox.sv','atlas_file_grant_echo.sv','atlas_file_grant_hps.sv']
  cmd='read_verilog -sv '+' '.join(str(ROOT/'Hardware'/n) for n in allnames)+'; hierarchy -check -top atlas_file_authenticated_mmio; proc; flatten; opt; scc; check'
  r=subprocess.run([str(y),'-Q','-T','-p',cmd],capture_output=True,text=True);assert r.returncode==0,(r.stdout[-3000:],r.stderr)
  assert 'Found 0 SCCs.' in r.stdout and 'Found and reported 0 problems.' in r.stdout
  results['atlas_file_authenticated_mmio']={'scc':0,'scope':'unmapped structural check'}
 print('PASS DOS2ab generic synthesis',results)
 if a.report:a.report.write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':main()
