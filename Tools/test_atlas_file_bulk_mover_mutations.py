"""Reject compiling autonomous mover regressions against actual transport."""
import argparse,subprocess,tempfile,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);args=p.parse_args()
src=(ROOT/'Hardware/atlas_file_bulk_mover.sv').read_text()
iv=args.iverilog_root.resolve();lib=iv/'lib/x86_64-linux-gnu/ivl'
mutants={
 'packed-byte-order':('{host_rdata,low_word}','{low_word,host_rdata}'),
 'early-complete':('count==281?CAPTURED','count==279?CAPTURED'),
 'wrong-start-id':('start_id==req_id&&req_valid','req_valid'),
 'wrong-memory-index':('response_read_index==response_index&&!sent[0]','!sent[0]'),
 'early-response-publish':('sent==61?PUBLISH','sent==59?PUBLISH')
}
with tempfile.TemporaryDirectory() as td:
 for name,(a,b) in mutants.items():
  assert src.count(a)==1,(name,src.count(a))
  p=Path(td)/'m.sv';p.write_text(src.replace(a,b,1));exe=Path(td)/'sim'
  c=subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_file_bulk_mover','-o',str(exe),str(ROOT/'Hardware/atlas_file_transport.sv'),str(p),str(ROOT/'Hardware/tb_file_bulk_mover.sv')],capture_output=True,text=True,timeout=10)
  assert c.returncode==0,(name,c.stderr)
  r=subprocess.run([str(iv/'bin/vvp'),'-M',str(lib),str(exe)],capture_output=True,text=True,timeout=10)
  assert r.returncode!=0 and 'FATAL' in r.stdout,(name,r.stdout,r.stderr)
  print('REJECT',name)
print('PASS',len(mutants),'compiling regressions rejected')
