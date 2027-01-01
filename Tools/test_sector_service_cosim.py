#!/usr/bin/env python3
"""Wire production C host service to actual clocked sector-MMIO RTL."""
from pathlib import Path
import argparse
import os
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
HW=ROOT/"Hardware"
TOOL=ROOT.parent/"toolchain/iverilog/usr"

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--avalon",action="store_true",help="exercise actual ordered Avalon agent too")
    parser.add_argument("--arm", action="store_true", help="execute Cortex-A9 userspace under QEMU")
    args=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="atlas-sector-cosim-") as d:
        work=Path(d)
        lib=TOOL/"lib/x86_64-linux-gnu/ivl"
        image=work/"rtl.vvp"; host=work/"host"
        subprocess.run([str(TOOL/"bin/iverilog"),"-B",str(lib),"-g2005-sv","-s","tb_sector_service_cosim",
                        "-o",str(image),*(["-DATLAS_TEST_AVALON_AGENT",str(HW/"hps_extended/atlas_hps_avalon_agent.sv")] if args.avalon else []),*(str(HW/n) for n in ("atlas_sector_transport.sv","atlas_sector_mmio.sv","tb_sector_service_cosim.sv"))],check=True)
        flags=["-std=c11","-O2","-Wall","-Wextra","-Werror"]
        src=[str(ROOT/p) for p in ("Tools/test_sector_service_cosim.c","Software/tools/atlas_sector_service.c","Software/tools/atlas_disk_image.c","Software/tools/atlas_boot_disk.c","Software/tools/atlas_boot_sector_guard.c")]
        env=dict(os.environ);prefix=[]
        if args.arm:
            arm=ROOT.parent/"toolchain/arm-cross/usr";env["LD_LIBRARY_PATH"]=str(arm/"lib/x86_64-linux-gnu")
            cc=[str(arm/"bin/arm-linux-gnueabihf-gcc-14"),"--sysroot="+str(arm.parent),"-mcpu=cortex-a9","-mfloat-abi=hard","-I"+str(arm/"include"),"-I"+str(arm/"include/arm-linux-gnueabihf")]
            link=["-L"+str(arm/"lib/arm-linux-gnueabihf"),"-Wl,-rpath-link,"+str(arm/"lib/arm-linux-gnueabihf")]
            prefix=[str(arm/"bin/qemu-arm"),"-cpu","cortex-a9","-L",str(arm/"arm-linux-gnueabihf"),"-E","LD_LIBRARY_PATH="+str(arm/"lib/arm-linux-gnueabihf")]
        else:cc=["gcc"];link=[]
        subprocess.run([*cc,*flags,*src,*link,"-lcrypto","-o",str(host)],check=True,env=env)
        rtl=subprocess.Popen([str(TOOL/"bin/vvp"),"-M",str(lib),str(image)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
        cpu=subprocess.Popen([*prefix,str(host),str(work),*(["avalon"] if args.avalon else [])],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1,env=env)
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
