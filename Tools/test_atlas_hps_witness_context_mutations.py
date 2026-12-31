"""Compiling RTL mutations of coherent acknowledged HPS association."""
import argparse,os,subprocess,sys,tempfile
from pathlib import Path
from test_atlas_file_grant_hps import run as grant_run
ROOT=Path(__file__).resolve().parents[1]
bulk=ROOT/'Hardware/atlas_file_hps_bulk_bridge.sv'
grant=ROOT/'Hardware/atlas_file_grant_hps.sv'
mutations={
 'staged-instead-of-actual-boot':[('witness_boot<=witness_sample?h_reply[223:160]','witness_boot<=witness_sample?stage_boot')],
 'old-context-after-new-stage':[('((avs_address>=8&&avs_address<=16)||avs_address==18||data_address)','(avs_address==16||avs_address==18||data_address)')],
 'expose-before-snapshot-ack':[('wire witness_sample=WITNESS_SNAP&&ack_ok&&stage_action==SNAP&&','wire witness_sample=WITNESS_SNAP&&ack_ok&&(stage_action==SNAP||stage_action==CLAIM)&&'),('wire witness_idle_sample=h_phase==H_IDLE&&h_reply[31:0]==32\'h00000008;','wire witness_idle_sample=(h_phase==H_IDLE&&h_reply[31:0]==32\'h00000008)||(h_phase==H_CAP_WAIT&&capture_result);')],
 'default-context-leak':[('wire witness_sample=WITNESS_SNAP&&ack_ok','wire witness_sample=ack_ok'),('assign host_witness_live=WITNESS_SNAP&&h_up','assign host_witness_live=h_up'),('else if(!WITNESS_SNAP||!h_up','else if(!h_up')],
}
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  for name,edits in mutations.items():
   t=bulk.read_text()
   for old,new in edits:assert t.count(old)==1,(name,t.count(old));t=t.replace(old,new,1)
   dst=Path(td)/(name+'.sv');dst.write_text(t)
   r=subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_hps_witness_context.py'),'--iverilog-root',str(a.iverilog_root.resolve())],env=dict(os.environ,ATLAS_BULK_SOURCE=str(dst)),text=True,capture_output=True,timeout=60)
   assert r.returncode and 'AssertionError' in r.stderr and 'CalledProcessError' not in r.stderr,(name,r.stdout[-700:],r.stderr[-1800:])
   print('PASS compiling context mutant rejected',name,flush=True)
  t=grant.read_text();old='!abort_now&&!pending&&!outstanding&&h_drained;';assert t.count(old)==1
  dst=Path(td)/'grant-before-ack.sv';dst.write_text(t.replace(old,'!abort_now;',1))
  r=grant_run(a.iverilog_root.resolve(),dst,(3,5));assert r.returncode and 'FATAL:' in r.stdout,(r.stdout,r.stderr)
  print('PASS compiling grant-before-ACK mutant rejected')
if __name__=='__main__':main()
