"""Cohesive CPU-clock document witness sample crossing unrelated clocks.
RTL simulation only; actual board mapping, grant provider and timing open.
"""
import argparse,subprocess,tempfile,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
 iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware'
 mailbox=hw/'atlas_ne2000_cdc_mailbox.sv';src=hw/'atlas_native_doc_witness_cdc.sv';tb=hw/'tb_atlas_native_doc_witness_cdc.sv'
 def compile(source,exe,h=7,c=5):
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s',tb.stem,f'-P{tb.stem}.H_HALF={h}',f'-P{tb.stem}.C_HALF={c}','-o',str(exe),str(mailbox),str(source),str(tb)],check=True)
 def run(exe,*args,ok=True):
  r=subprocess.run([str(iv/'bin/vvp'),'-M',str(ivl),str(exe),*args],capture_output=True,text=True)
  if ok:assert r.returncode==0,(r.stdout,r.stderr)
  else:assert r.returncode!=0 and 'FAIL' in r.stdout,(r.stdout,r.stderr)
  return r.stdout
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);exe=d/'cdc'
  for h,c in [(7,5),(3,11),(13,2),(5,5),(2,19),(17,3)]:
   compile(src,exe,h,c);print(run(exe).strip())
  mutations=[
   ('hps-nonce','&&query_nonce>h_last_nonce',''),
   ('cpu-nonce','&&d_query[31:0]>c_last_nonce',''),
   ('cpu-witness-id','c_witness_request_id==c_request_id&&',''),
   ('capture-freeze','c_marker&&c_frozen&&c_exclusive','c_marker&&c_exclusive'),
   ('release-metadata','wire source_empty=c_snapshot_owner==0&&c_snapshot_mode==0&&c_snapshot_bank==0&&c_length==0;','wire source_empty=1;'),
   ('delivery-id','c_scope==3&&c_state==0&&!c_exclusive&&c_delivered_id==c_request_id','c_scope==3&&c_state==0&&!c_exclusive'),
   ('host-current','!h_poison&&h_current&&!c_poison_sync[1]','!h_poison&&!c_poison_sync[1]'),
   ('host-poison','if(!h_current)h_poison<=1;','if(!h_current)h_poison<=0;'),
   ('cpu-poison-sync','&&!c_poison_sync[1]',''),
   ('cpu-poison-latch','if(c_qactive&&!c_matches)c_poison<=1;','if(c_qactive&&!c_matches)c_poison<=0;'),
   ('stale-strobe','if(!h_req_valid)h_rearmed<=1;','h_rearmed<=1;'),
   ('torn-live-sample',"h_rsp_ok?h_reply[345:0]:'0","h_rsp_ok?current_sample:'0"),
   ('cpu-grant','c_context_nonzero=c_grant_live&&c_mailbox_armed','c_context_nonzero=c_mailbox_armed'),
  ]
  text=src.read_text()
  for name,old,new in mutations:
   assert text.count(old)==1,(name,text.count(old))
   m=d/(name+'.sv');m.write_text(text.replace(old,new));compile(m,exe)
   out=run(exe,ok=False);print('REJECTED',name,out.splitlines()[0])
  exe=d/'trace';trace_tb=hw/'tb_atlas_native_doc_wire_scope_trace.sv'
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-DNATIVE_DOC_WITNESS_CDC','-s',trace_tb.stem,'-o',str(exe),
                  str(mailbox),str(hw/'atlas_native_doc_wire_scope.sv'),str(src),str(trace_tb)],check=True)
  for case,roles,deliveries in [('normal',4,4),('echo-loss',0,0),('crc-reply',2,0),('semantic-reply',2,0),('release-reply',2,0)]:
   trace=d/(case+'.txt')
   subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_native_document_sender.py'),'--font',str(a.font.resolve()),'--iverilog-root',str(iv),'--case',case,'--retire-trace',str(trace)],check=True)
   print(run(exe,'+trace='+str(trace),'+roles='+str(roles),'+deliveries='+str(deliveries)).strip(),flush=True)
 print('PASS source-only coherent witness CDC suite, thirteen executable RTL mutants rejected')
if __name__=='__main__':main()
