"""Real Icarus RTL test; configuration lifetime standalone, no board access."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HW=ROOT/'Hardware'
SRC=HW/'atlas_fpga_continuity_guard.sv'
TB=HW/'tb_atlas_fpga_continuity_guard.sv'
def run(source,exe,iv):
    lib=iv/'lib/x86_64-linux-gnu/ivl'
    subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_fpga_continuity_guard',
                    '-o',str(exe),str(TB),str(source)],check=True)
    return subprocess.run([str(iv/'bin/vvp'),'-M',str(lib),str(exe)],capture_output=True,text=True,timeout=20)
def main():
    q=argparse.ArgumentParser();q.add_argument('--iverilog-root',required=True,type=Path);q.add_argument('--mutations',action='store_true');a=q.parse_args()
    iv=a.iverilog_root.resolve()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);r=run(SRC,d/'clean',iv);assert r.returncode==0,r.stdout+r.stderr;print(r.stdout.strip(),flush=True)
        if not a.mutations:return
        src=SRC.read_text()
        cases=[
            ('only-post-arm','wire loss_async=release_seen&&raw_invalid;','wire loss_async=armed&&raw_invalid;'),
            ('miss-host-reset','wire loss_async=release_seen&&raw_invalid;','wire loss_async=release_seen&&(cpu_reset_async||external_loss_async);'),
            ('miss-cpu-reset','wire loss_async=release_seen&&raw_invalid;','wire loss_async=release_seen&&(host_reset_async||external_loss_async);'),
            ('miss-external-loss','wire loss_async=release_seen&&raw_invalid;','wire loss_async=release_seen&&(host_reset_async||cpu_reset_async);'),
            ('clock-only-loss','always_ff @(posedge clock or posedge loss_async)','always_ff @(posedge clock)'),
            ('clear-loss-after-release','else sticky_loss<=sticky_loss||(release_seen&&(host_reset_pipe[1]||cpu_reset_pipe[1]||external_loss_pipe[1]));','else sticky_loss<=0;'),
            ('missing-joint-assertion','host_reset_pipe[1]&&cpu_reset_pipe[1]&&host_reset_async&&cpu_reset_async','1\'b1'),
            ('lost-raw-inhibit','assign valid=armed&&release_seen&&!sticky_loss&&!raw_invalid;','assign valid=armed&&release_seen&&!sticky_loss;'),
            ('pretend-cpu-reset','host_seen_raw=0;cpu_seen_raw=0;','host_seen_raw=0;cpu_seen_raw=1;'),
            ('rearm-after-fault','assign valid=armed&&release_seen&&!sticky_loss&&!raw_invalid;','assign valid=armed&&release_seen&&!raw_invalid;'),
        ]
        for name,old,new in cases:
            assert src.count(old)==1,(name,src.count(old))
            f=d/(name+'.sv');f.write_text(src.replace(old,new,1));r=run(f,d/name,iv)
            assert r.returncode!=0 and 'FAIL' in r.stdout,(name,r.returncode,r.stdout,r.stderr)
            print('REJECT',name,flush=True)
        print('PASS',len(cases),'compiled FPGA continuity guard mutants rejected')
if __name__=='__main__':main()
