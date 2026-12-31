#!/usr/bin/env python3
"""Opt-in AFSM v4 with real independent authority and sticky monitor."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--supervisor',type=Path,default=ROOT/'Hardware/atlas_file_supervisor_mmio.sv');p.add_argument('--mutations',action='store_true');a=p.parse_args()
 iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware'
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)
  def run(src,name,good,kind=0,prearm=0):
   exe=d/(name+'.vvp');r=subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-DAFSM_CONTINUITY','-s','tb_atlas_document_supervisor_mmio','-Ptb_atlas_document_supervisor_mmio.LIFETIME=1','-Ptb_atlas_document_supervisor_mmio.CONTINUITY=1',f'-Ptb_atlas_document_supervisor_mmio.FAULT_KIND={kind}',f'-Ptb_atlas_document_supervisor_mmio.PREARM_LOSS={prearm}','-o',str(exe),str(hw/'tb_atlas_document_supervisor_mmio.sv'),str(hw/'atlas_file_board_authority.sv'),str(src),str(hw/'atlas_file_admin_window.sv'),str(hw/'atlas_fpga_continuity_guard.sv')],capture_output=True,text=True)
   if r.returncode:raise AssertionError(r.stderr)
   r=subprocess.run([str(iv/'bin/vvp'),'-M',str(ivl),str(exe)],capture_output=True,text=True,timeout=10)
   if good:assert r.returncode==0 and 'PASS' in r.stdout,(r.stdout,r.stderr);print(r.stdout.strip())
   else:assert r.returncode and 'FATAL' in r.stdout,(name,r.stdout,r.stderr);print('REJECT',name)
  run(a.supervisor,'baseline-cpu',True)
  run(a.supervisor,'baseline-host',True,kind=1)
  run(a.supervisor,'baseline-external',True,kind=2)
  run(a.supervisor,'baseline-prearm',True,prearm=1)
  for profile,lifetime,cont in [(1,0,1),(0,1,1),(1,1,2)]:
   exe=d/f'invalid-{profile}-{lifetime}-{cont}.vvp'
   subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s','tb_atlas_document_supervisor_mmio',
    f'-Ptb_atlas_document_supervisor_mmio.PROFILE={profile}',f'-Ptb_atlas_document_supervisor_mmio.LIFETIME={lifetime}',
    f'-Ptb_atlas_document_supervisor_mmio.CONTINUITY={cont}','-o',str(exe),str(hw/'tb_atlas_document_supervisor_mmio.sv'),
    str(hw/'atlas_file_board_authority.sv'),str(a.supervisor),str(hw/'atlas_file_admin_window.sv'),str(hw/'atlas_fpga_continuity_guard.sv')],check=True)
   r=subprocess.run([str(iv/'bin/vvp'),'-M',str(ivl),str(exe)],capture_output=True,text=True,timeout=10)
   assert r.returncode==0 and 'PASS invalid lifetime profile blocked 2 checks' in r.stdout,(r.stdout,r.stderr)
  print('PASS 3 invalid v4 profile combinations blocked (6 checks)')
  if a.mutations:
   data=a.supervisor.read_text()
   for name,before,after in [
    ('omit-raw-manager-gate','&&manager_request&&continuity_valid','&&manager_request'),
    ('unguarded-manager-admission','START_MANAGER:if(continuity_valid&&','START_MANAGER:if('),
    ('no-sticky-loader-gate','&&!closed&&!continuity_loss;','&&!closed;'),
    ('allow-stale-arm','&&!arm_write_previous',''),
    ('allow-partial-arm',"avs_byteenable==4'hf&&avs_writedata",'avs_writedata'),
    ('allow-bad-magic',"avs_writedata==32'h344d5241&&",''),
    ('omit-arm-cpu-fresh','&&adw_c_nonce_fresh_host&&document_reset_fresh','&&document_reset_fresh'),
    ('status-stalls-on-service-reset','?continuity_bus_reset:','?reset:'),
   ]:
    assert data.count(before)==1,(name,before,data.count(before));src=d/(name+'.sv');src.write_text(data.replace(before,after,1));run(src,name,False)
   print('PASS 8 executable AFSM continuity defects rejected')
if __name__=='__main__':main()
