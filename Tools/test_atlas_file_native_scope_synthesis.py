"""Pinned native-scope generic LUT6 structure, no board timing/fit claim."""
import argparse,json,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--profile',required=True,type=Path);p.add_argument('--yosys',required=True,type=Path);p.add_argument('--abc',required=True,type=Path);p.add_argument('--report',type=Path);a=p.parse_args()
 profile=json.loads(a.profile.read_text());assert profile['rom_sha']=='9358da7750bd1376cf5016082bf653abffc7d5bed446d0d47359ae7c1d512a2b'
 import hashlib
 src=ROOT/'Hardware/atlas_file_native_scope.sv';assert hashlib.sha256(src.read_bytes()).hexdigest()==profile['rtl_sha']
 params=' '.join(f'-set {k} {v["pc"]}' for k,v in profile['profile'].items())
 with tempfile.TemporaryDirectory() as td:
  out=Path(td)/'stat.json'
  cmd=f'read_verilog -sv {src}; chparam {params} atlas_file_native_scope; hierarchy -check -top atlas_file_native_scope; synth -flatten -top atlas_file_native_scope -noabc; abc -exe {a.abc.resolve()} -lut 6; opt_clean; scc; check; tee -o {out} stat -json'
  r=subprocess.run([str(a.yosys.resolve()),'-Q','-T','-p',cmd],capture_output=True,text=True);assert r.returncode==0,(r.stdout[-3000:],r.stderr)
  assert 'Found 0 SCCs.' in r.stdout and 'Found and reported 0 problems.' in r.stdout
  stat=json.loads(out.read_text())['design']['num_cells_by_type']
  report={'rom_sha':profile['rom_sha'],'rtl_sha':profile['rtl_sha'],'lut6':stat['$lut'],'ff':sum(v for k,v in stat.items() if 'DFF' in k),'scc':0,'scope':'generic structure only; not Cyclone V fit or timing'}
  print('PASS DOS2ad generic synthesis',report)
  if a.report:a.report.write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
