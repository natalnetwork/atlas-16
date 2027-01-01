"""Protected-file operand capture: verify stale-read retirement is fail-closed."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MUTANTS={
 'allow-stale':('(!valid||captured!=raw_data)','(!valid)'),
 'raw-data-bypass':('active&&valid?captured:16\'d0','active&&valid?raw_data:16\'d0'),
 'rmw-enabled':('&&read_intent&&!write_intent','&&read_intent'),
 'ignore-reset-valid':('if(rst||!active)','if(!active&&!rst)'),
 'retain-after-retire':('else if(retire)begin valid<=0;captured<=0;end','else if(retire)begin valid<=1;captured<=captured;end'),
 'ignore-recapture':('else if(hold)begin valid<=1;captured<=raw_data;end','else if(hold)begin valid<=1;if(!valid)captured<=raw_data;end'),
}
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args();iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware';source=(hw/'atlas_file_mmio_read_stability.sv').read_text()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)
  for name,rtl in [('positive',source)]+[(n,source.replace(*v,1)) for n,v in MUTANTS.items()]:
   path=d/(name+'.sv');path.write_text(rtl);exe=d/(name+'.vvp');subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s','tb_atlas_file_mmio_read_stability','-o',str(exe),str(path),str(hw/'tb_atlas_file_mmio_read_stability.sv')],check=True,capture_output=True)
   r=subprocess.run([str(iv/'bin/vvp'),'-M',str(ivl),str(exe)],capture_output=True,text=True,timeout=10)
   if name=='positive':assert r.returncode==0 and 'PASS' in r.stdout;print(r.stdout.strip())
   else:assert r.returncode!=0 and 'FATAL' in r.stdout,(name,r.stdout,r.stderr);print('REJECT',name)
 print('PASS 6 read-stability mutants rejected')
if __name__=='__main__':main()
