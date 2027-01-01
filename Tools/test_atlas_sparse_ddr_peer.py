#!/usr/bin/env python3
"""Simulation-only synthetic DDR peer, positive readback and aperture-fault case."""
import argparse,hashlib,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--reference',type=Path);a=p.parse_args()
 iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware'
 with tempfile.TemporaryDirectory() as td:
  exe=Path(td)/'sim'
  subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s','tb_ddr_peer_sparse_model_test','-o',str(exe),str(hw/'tb_ddr_peer_sparse_model.sv'),str(hw/'tb_ddr_peer_sparse_model_test.sv')],check=True)
  cmd=[str(iv/'bin/vvp'),'-M',str(ivl),str(exe)]
  subprocess.run(cmd,check=True,timeout=10)
  bad=subprocess.run(cmd+['+bad'],capture_output=True,text=True,timeout=10)
  assert bad.returncode and 'synthetic DDR protocol/aperture violation 0800000' in bad.stdout,bad.stdout+bad.stderr
  print('PASS out-of-aperture write rejected')
  if a.reference:
   raw=a.reference.read_bytes()
   assert hashlib.sha256(raw).hexdigest()=='158627f895675d5d91a030d70b892c9b111925f84466d9ba50a806c03fe30276','wrong reference model'
   anchor=b'module atlas_test_ddr_peer(';assert raw.count(anchor)==1
   ref=Path(td)/'reference.sv';ref.write_bytes(raw.replace(anchor,b'module atlas_test_ddr_peer_reference(',1))
   diff=Path(td)/'diff'
   subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s','tb_ddr_peer_sparse_differential','-o',str(diff),str(hw/'tb_ddr_peer_sparse_model.sv'),str(ref),str(hw/'tb_ddr_peer_sparse_differential.sv')],check=True)
   subprocess.run([str(iv/'bin/vvp'),'-M',str(ivl),str(diff)],check=True,timeout=60)
if __name__=='__main__':main()
