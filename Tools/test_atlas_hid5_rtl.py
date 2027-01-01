#!/usr/bin/env python3
"""Actual AFSM5 supervisor and standalone typed HID; no physical access."""
import argparse, subprocess, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
 iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware'
 with tempfile.TemporaryDirectory() as td:
  def run(top,files,params=(),defines=()):
   exe=Path(td)/'sim'
   subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s',top,*defines,*[f'-P{top}.{param}' for param in params],'-o',str(exe),*[str(hw/f) for f in files]],check=True)
   r=subprocess.run([str(iv/'bin/vvp'),'-M',str(ivl),str(exe)],capture_output=True,text=True,timeout=10)
   assert r.returncode==0 and 'PASS' in r.stdout,(r.stdout,r.stderr)
   print(r.stdout.strip())
  run('tb_atlas_hid_gate',['atlas_hid_gate.sv','tb_atlas_hid_gate.sv'])
  run('tb_atlas_hid_mmio',['atlas_hid_gate.sv','atlas_hid_mmio.sv','tb_atlas_hid_mmio.sv'])
  top='tb_atlas_document_supervisor_mmio'
  files=[top+'.sv','atlas_file_board_authority.sv','atlas_file_supervisor_mmio.sv','atlas_file_admin_window.sv','atlas_fpga_continuity_guard.sv','atlas_hid_gate.sv','atlas_hid_mmio.sv']
  for hid,bad in ((0,0),(1,0),(1,1)):
   run(top,files,('LIFETIME=1','CONTINUITY=1',f'HID={hid}',f'HID_BAD={bad}'),('-DAFSM_CONTINUITY',))
if __name__=='__main__':main()
