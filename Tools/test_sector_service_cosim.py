#!/usr/bin/env python3
"""Wire production C host service to actual clocked sector-MMIO RTL."""
from pathlib import Path
import argparse
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
HW=ROOT/"Hardware"
TOOL=ROOT.parent/"toolchain/iverilog/usr"

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--avalon",action="store_true",help="exercise actual ordered Avalon agent too")
    args=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="atlas-sector-cosim-") as d:
        work=Path(d)
        lib=TOOL/"lib/x86_64-linux-gnu/ivl"
        image=work/"rtl.vvp"; host=work/"host"
        subprocess.run([str(TOOL/"bin/iverilog"),"-B",str(lib),"-g2005-sv","-s","tb_sector_service_cosim",
                        "-o",str(image),*(["-DATLAS_TEST_AVALON_AGENT",str(HW/"hps_extended/atlas_hps_avalon_agent.sv")] if args.avalon else []),*(str(HW/n) for n in ("atlas_sector_transport.sv","atlas_sector_mmio.sv","tb_sector_service_cosim.sv"))],check=True)
        subprocess.run(["gcc","-std=c11","-O2","-Wall","-Wextra","-Werror",
                        str(ROOT/"Tools/test_sector_service_cosim.c"),str(ROOT/"Software/tools/atlas_sector_service.c"),
                        str(ROOT/"Software/tools/atlas_disk_image.c"),"-o",str(host)],check=True)
        rtl=subprocess.Popen([str(TOOL/"bin/vvp"),"-M",str(lib),str(image)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
        cpu=subprocess.Popen([str(host),str(work),*(["avalon"] if args.avalon else [])],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
        try:
            assert cpu.stdout and cpu.stdin and rtl.stdout and rtl.stdin
            for line in cpu.stdout:
                rtl.stdin.write(line);rtl.stdin.flush()
                reply=rtl.stdout.readline()
                if not reply.startswith("R "):raise RuntimeError("RTL protocol failed: "+repr(reply))
                cpu.stdin.write(reply[2:]);cpu.stdin.flush()
            assert cpu.wait(timeout=10)==0
            rtl.stdin.close()
            assert rtl.wait(timeout=10)==0
        finally:
            for proc in (cpu,rtl):
                if proc.poll() is None:proc.kill();proc.wait()
if __name__=="__main__":
    main()
