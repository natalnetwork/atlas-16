"""Small independent compiling mutations for the prototype selected interface."""
import argparse,subprocess,tempfile
from pathlib import Path
from test_atlas_reflected_file_crc import vectors,D
def run(iv):
 iv=Path(iv).resolve();lib=iv/'lib/x86_64-linux-gnu/ivl';src=(D/'atlas_reflected_file_crc.sv').read_text()
 changes=[
  ('reflected polynomial',"32'hedb88320","32'hedb88321",'CRC low'),
  ('final complement','rdata=~crc[15:0]','rdata=crc[15:0]','CRC low'),
  ('request bounded length',"9'd280:9'd60","9'd279:9'd60",'exact done'),
  ('IRQ qualification','&&!irq_context&&select','&&select','IRQ no capability'),
  ('retirement gate','&&retire&&write_intent','&&write_intent','idle'),
  ('stale owner scrub','if(rst||!trusted_live||abort)','if(rst||abort)','idle'),
  ('read-only result guard','if(done)rdata=~crc[15:0]','if(active)rdata=~crc[15:0]','no partial result'),
 ]
 with tempfile.TemporaryDirectory() as td:
  t=Path(td);vectors(t/'vec')
  for name,old,new,why in changes:
   assert src.count(old)==1,(name,src.count(old));m=t/'mut.sv';m.write_text(src.replace(old,new));exe=t/'mut'
   subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_reflected_file_crc','-o',str(exe),str(m),str(D/'tb_reflected_file_crc.sv')],check=True)
   r=subprocess.run([str(iv/'bin/vvp'),'-M',str(lib),str(exe),f'+vectors={t/"vec"}'],capture_output=True,text=True)
   assert r.returncode!=0 and (why in r.stdout+r.stderr or (name=='request bounded length' and 'bounded accepted count' in r.stdout)),(name,r.returncode,r.stdout)
   print('PASS rejected compiling mutant',name)
 print('PASS',len(changes),'compiling mutations')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True);a=p.parse_args();run(a.iverilog_root)
