#!/usr/bin/env python3
"""Actual three-clock NIC, production C portable host driver, simulated peer."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile
from test_ne2000_mmio_frontend import FILES,HW,TOP
ROOT=HW.parent
TOOL=ROOT.parent/"toolchain/iverilog/usr"

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--stress",action="store_true");ap.add_argument("--tagged",action="store_true");ap.add_argument("--lease-provider",action="store_true");ap.add_argument("--managed",action="store_true");args=ap.parse_args()
    if args.managed and not args.tagged:ap.error("--managed requires --tagged")
    if args.lease_provider and (not args.tagged or args.stress):ap.error("--lease-provider requires --tagged without --stress")
    with tempfile.TemporaryDirectory(prefix="atlas-ne-full-cosim-") as d:
        work=Path(d)
        lib=TOOL/"lib/x86_64-linux-gnu/ivl"
        cc=[str(TOOL/"bin/iverilog"),"-B",str(lib)] if (TOOL/"bin/iverilog").exists() else [shutil.which("iverilog") or "iverilog"]
        vm=[str(TOOL/"bin/vvp"),"-M",str(lib)] if (TOOL/"bin/vvp").exists() else [shutil.which("vvp") or "vvp"]
        host=work/"host";image=work/"rtl.vvp";tb="tb_ne2000_host_full_cosim"
        subprocess.run(["gcc","-std=c11","-O2","-Wall","-Wextra","-Werror",*(["-DATLAS_TAGGED_INGRESS"] if args.tagged else []),*(["-DATLAS_MANAGED_INGRESS"] if args.managed else []),"-I",str(ROOT/"Software/tools"),
                        str(ROOT/"Tools/test_atlas_ne2000_host_full_cosim.c"),
                        str(ROOT/"Software/tools/atlas_ne2000_host_driver.c"),str(ROOT/"Software/tools/atlas_ne2000_packet_runner.c"),str(ROOT/"Software/tools/atlas_ne2000_lane_service.c"),str(ROOT/"Software/tools/atlas_ne2000_frame_service.c"),str(ROOT/"Software/tools/atlas_ne2000_offline_loop.c"),str(ROOT/"Software/tools/atlas_ne2000_bus_guard.c"),"-o",str(host)],check=True)
        subprocess.run([*cc,"-g2012",*(["-DATLAS_TAGGED_INGRESS"] if args.tagged else []),*(["-DATLAS_MANAGED_INGRESS"] if args.managed else []),"-s",tb,"-o",str(image),
                        *(str(HW/(n+".sv")) for n in (TOP,*FILES,*(("atlas_ne2000_tagged_mmio_frontend","atlas_ne2000_packet_ingress_gate") if args.tagged else ()),*(("atlas_ne2000_managed_mmio_frontend","atlas_ne2000_service_authority") if args.managed else ()),tb))],check=True)
        rtl=subprocess.Popen([*vm,str(image),*(["+stress"] if args.stress else [])],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
        cpu=subprocess.Popen([str(host),*(["--stress"] if args.stress else ["--lease-provider"] if args.lease_provider else [])],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
        try:
            assert cpu.stdout and cpu.stdin and rtl.stdout and rtl.stdin
            for line in cpu.stdout:
                rtl.stdin.write(line);rtl.stdin.flush()
                reply=rtl.stdout.readline()
                if not reply.startswith("R "):raise RuntimeError("RTL protocol failed: "+repr(reply))
                cpu.stdin.write(reply[2:]);cpu.stdin.flush()
            if cpu.wait(timeout=10)!=0:raise RuntimeError("C driver failed")
            rtl.stdin.close()
            if rtl.wait(timeout=10)!=0:raise RuntimeError("RTL failed")
        finally:
            for proc in (cpu,rtl):
                if proc.poll() is None:proc.kill();proc.wait()
if __name__=="__main__":
    main()
