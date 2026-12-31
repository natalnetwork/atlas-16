"""Actual RTL guard directed checks and optional compiling mutations."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--source',type=Path,default=ROOT/'Hardware/atlas_native_doc_code_guard.sv');a=p.parse_args()
 iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl'
 with tempfile.TemporaryDirectory() as td:
  exe=Path(td)/'sim';subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s','tb_atlas_native_doc_code_guard','-o',str(exe),str(ROOT/'Hardware/tb_atlas_native_doc_code_guard.sv'),str(a.source)],check=True)
  subprocess.run([str(iv/'bin/vvp'),'-M',str(ivl),str(exe)],check=True)
if __name__=='__main__':main()
