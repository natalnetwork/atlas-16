#!/usr/bin/env python3
"""Host diagnostic control tests, then C/actual Avalon/DDR RTL co-simulation."""
from pathlib import Path
import subprocess,tempfile
ROOT=Path(__file__).resolve().parents[1]

def main():
    hw=ROOT/'Hardware';tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl';api=ROOT/'Software/tools/atlas_ddr_diag_host.c'
    with tempfile.TemporaryDirectory() as d:
        d=Path(d)
        for name in ('test_ddr_diag_host','test_ddr_diag_probe','test_ddr_diag_host_cosim'):
            subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror',str(ROOT/'Tools'/f'{name}.c'),str(api),'-o',str(d/name)],check=True)
        subprocess.run([str(d/'test_ddr_diag_host')],check=True)
        subprocess.run([str(d/'test_ddr_diag_probe')],check=True)
        exe=d/'rtl.vvp';names=['atlas_hps_ddr_backend.sv','atlas_hps_ddr_guard.sv','atlas_ddr_host_control.sv','atlas_ddr_client_bridge.sv','atlas_hps_ddr_diag_core.sv','atlas_xsd_full_memtest.sv','atlas_video_clock.sv','atlas_diag_snapshot.sv','atlas_xsd_memtest_screen.sv','video_selftest/atlas_diag_hdmi_init.sv','hps_extended/atlas_hps_avalon_agent.sv','tb_ddr_diag_host_cosim.sv']
        subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_ddr_diag_host_cosim','-o',str(exe),*(str(hw/n) for n in names)],check=True)
        rtl=subprocess.Popen([str(tool/'bin/vvp'),'-M',str(lib),str(exe)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
        host=subprocess.Popen([str(d/'test_ddr_diag_host_cosim')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
        try:
            assert rtl.stdin and rtl.stdout and host.stdin and host.stdout
            for line in host.stdout:
                rtl.stdin.write(line);rtl.stdin.flush();reply=rtl.stdout.readline()
                if not reply.startswith('R '):raise RuntimeError('RTL protocol failed: '+repr(reply))
                host.stdin.write(reply[2:]);host.stdin.flush()
            assert host.wait(timeout=10)==0;rtl.stdin.close();assert rtl.wait(timeout=10)==0
        finally:
            for proc in (rtl,host):
                if proc.poll() is None:proc.kill();proc.wait()
if __name__=='__main__':main()
