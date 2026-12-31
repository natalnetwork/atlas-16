"""Exact DOS2bg ROM retirements + real RTL mailbox state -> scope RTL.
No hardware pins, complete CPU RTL, asynchronous host witness or board claim.
"""
import argparse,subprocess,tempfile,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
 iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware'
 src=hw/'atlas_native_doc_wire_scope.sv';direct=hw/'tb_atlas_native_doc_wire_scope.sv';trace_tb=hw/'tb_atlas_native_doc_wire_scope_trace.sv'
 def compile(source,tb,exe):
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s',tb.stem,'-o',str(exe),str(source),str(tb)],check=True)
 def run(exe,*args,ok=True):
  r=subprocess.run([str(iv/'bin/vvp'),'-M',str(ivl),str(exe),*args],capture_output=True,text=True)
  if ok:assert r.returncode==0,(r.stdout,r.stderr)
  else:assert r.returncode!=0 and 'FAIL' in r.stdout,(r.stdout,r.stderr)
  return r.stdout
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);exe=d/'direct';compile(src,direct,exe);print(run(exe).strip())
  mutations=[
   ('identity-pc','page6&&cpu_pc==IDENTITY_STORE&&','page6&&'),
   ('accepted-submit','if(mailbox_submit_accepted&&retired_write','if(retired_write'),
   ('scrub-count','scrub_started&&zero_count==512&&read_count==512&&zero_metadata','scrub_started&&zero_metadata'),
   ('accepted-release-ack','if(mailbox_ack_accepted&&retired_write&&cpu_addr==26304&&cpu_wdata==3&&\n       service_active&&release_scope','if(retired_write&&cpu_addr==26304&&cpu_wdata==3&&\n       service_active&&release_scope'),
   ('early-delivery','wire delivered=ack_identity&&delivery&&!lease;','wire delivered=ack_identity;'),
   ('grant-loss','owner_live&&grant_active&&','owner_live&&'),
   ('source-write','if(marker_q==1||scrub_ok)bad<=1;','if(scrub_ok)bad<=1;'),
   ('irq-mmio','wire authorized=live&&!irq_context;','wire authorized=live;'),
   ('pending-id','pending_id==mailbox_request_id&&pending_id!=0','pending_id!=0'),
   ('bank-alias','wire retired_write=cpu_retire&&cpu_mem_write&&!bank_owned;','wire retired_write=cpu_retire&&cpu_mem_write;'),
  ]
  text=src.read_text()
  for name,old,new in mutations:
   assert text.count(old)==1,(name,text.count(old))
   m=d/(name+'.sv');m.write_text(text.replace(old,new));compile(m,direct,exe)
   out=run(exe,ok=False);print('REJECTED',name,out.splitlines()[0])
  exe=d/'trace';compile(src,trace_tb,exe)
  for case,roles,deliveries in [('normal',4,4),('echo-loss',0,0),('crc-reply',2,0),('semantic-reply',2,0),('release-reply',2,0)]:
   t=d/(case+'.txt')
   subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_native_document_sender.py'),'--font',str(a.font.resolve()),'--iverilog-root',str(iv),'--case',case,'--retire-trace',str(t)],check=True)
   print(run(exe,'+trace='+str(t),'+roles='+str(roles),'+deliveries='+str(deliveries)).strip(),flush=True)
 print('PASS exact source-only scope suite, ten executable RTL mutations rejected')
if __name__=='__main__':main()
