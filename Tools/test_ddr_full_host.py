#!/usr/bin/env python3
"""Full lifecycle mock, real profile-mux RTL, and C↔actual top co-simulation."""
from pathlib import Path
import tempfile,subprocess
ROOT=Path(__file__).resolve().parents[1]
def main():
    hw=ROOT/'Hardware';tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl'
    with tempfile.TemporaryDirectory() as d:
        d=Path(d)
        for name in ('test_ddr_full_host','test_ddr_full_host_cosim'):
            subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror',str(ROOT/'Tools'/f'{name}.c'),str(ROOT/'Software/tools/atlas_ddr_full_host.c'),str(ROOT/'Software/tools/atlas_hps_loader.c'),'-o',str(d/name)],check=True)
        subprocess.run([str(d/'test_ddr_full_host')],check=True)
        p=d/'profile.vvp';subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_ddr_full_profile','-o',str(p),str(hw/'atlas_ddr_full_profile.sv'),str(hw/'tb_ddr_full_profile.sv')],check=True)
        subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(p)],check=True)
        exe=d/'rtl.vvp';sources=sorted(x for x in hw.glob('*.sv') if not x.name.startswith('tb_'))
        subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-DATLAS_BEHAVIORAL_XSD_PHY','-I',str(hw),'-s','tb_ddr_full_host_cosim','-o',str(exe),*map(str,sources),str(hw/'hps_extended/atlas_hps_avalon_agent.sv'),str(hw/'tb_ddr_full_host_cosim.sv')],check=True)
        rtl=subprocess.Popen([str(tool/'bin/vvp'),'-M',str(lib),str(exe)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
        host=subprocess.Popen([str(d/'test_ddr_full_host_cosim')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
        try:
            assert rtl.stdin and rtl.stdout and host.stdin and host.stdout
            for line in host.stdout:
                rtl.stdin.write(line);rtl.stdin.flush();reply=rtl.stdout.readline()
                while reply.startswith('WARNING: ') and 'timer.sv:65: value is unhandled for priority or unique case statement' in reply:
                    scope=rtl.stdout.readline()
                    if not scope.strip().startswith('Time:'):raise RuntimeError('unexpected warning details: '+repr(scope))
                    print(reply.strip(),scope.strip(),flush=True)
                    reply=rtl.stdout.readline()
                if not reply.startswith('R '):raise RuntimeError('RTL protocol failed: '+repr(reply))
                host.stdin.write(reply[2:]);host.stdin.flush()
            assert host.wait(timeout=10)==0;rtl.stdin.close();assert rtl.wait(timeout=10)==0
        finally:
            for proc in (rtl,host):
                if proc.poll() is None:proc.kill();proc.wait()
if __name__=='__main__':main()
