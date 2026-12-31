"""Document AFSM v2 + actual independent board guard, source-only."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--authority',type=Path,default=ROOT/'Hardware/atlas_file_board_authority.sv');p.add_argument('--supervisor',type=Path,default=ROOT/'Hardware/atlas_file_supervisor_mmio.sv');a=p.parse_args()
 iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware'
 with tempfile.TemporaryDirectory() as td:
  exe=Path(td)/'sim';subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s','tb_atlas_document_supervisor_mmio','-o',str(exe),str(hw/'tb_atlas_document_supervisor_mmio.sv'),str(a.authority),str(a.supervisor),str(hw/'atlas_file_admin_window.sv')],check=True)
  subprocess.run([str(iv/'bin/vvp'),'-M',str(ivl),str(exe)],check=True)
if __name__=='__main__':main()
