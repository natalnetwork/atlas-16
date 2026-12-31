"""Standalone HDL behavior and compiling mutation controls for wait gate."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MUTANTS={
 'irq-wake':('&&waiting_state&&!irq_valid','&&waiting_state'),
 'watchdog-wake':('&&!wake_seen&&!watchdog_wake','&&!wake_seen'),
 'wake-latch':('&&!wake_seen&&!watchdog_wake','&&!watchdog_wake'),
 'scope':('enabled&&scope&&at_pending','enabled&&at_pending'),
 'owner-live':('&&!irq_context&&live&&timer_ok','&&!irq_context&&timer_ok'),
 'timer-ok':('&&live&&timer_ok&&waiting_state','&&live&&waiting_state'),
 'reply-ready':("state==3'd4)","state==3'd4||state==3'd5)"),
 'irq-context':('at_pending&&!irq_context&&live','at_pending&&live'),
 'enable':('enabled&&scope&&at_pending','scope&&at_pending')
}
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
 iv=a.iverilog_root.resolve();lib=iv/'lib/x86_64-linux-gnu/ivl'
 source=(ROOT/'Hardware/atlas_file_wait_gate.sv').read_text()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);f=d/'gate.sv';exe=d/'rtl'
  def run(text):
   f.write_text(text)
   subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_file_wait_gate','-o',str(exe),str(ROOT/'Hardware/tb_atlas_file_wait_gate.sv'),str(f)],check=True)
   return subprocess.run([str(iv/'bin/vvp'),'-M',str(lib),str(exe)],capture_output=True,text=True,timeout=10)
  r=run(source);assert r.returncode==0 and 'PASS wait gate 38 checks' in r.stdout,r
  print(r.stdout.splitlines()[0])
  for name,(old,new) in MUTANTS.items():
   assert source.count(old)==1,(name,source.count(old))
   r=run(source.replace(old,new,1));assert r.returncode!=0 and 'FATAL:' in r.stdout and 'PASS' not in r.stdout,(name,r)
   print('REJECT',name,r.stdout.splitlines()[0])
if __name__=='__main__':main()
