#!/usr/bin/env python3
"""Wire production C driver to real RTL protected adapters, controlled peer only."""
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
HW=ROOT/"Hardware"
TOOL=ROOT.parent/"toolchain/iverilog/usr"

def main():
    with tempfile.TemporaryDirectory(prefix="atlas-ne-host-cosim-") as d:
        work=Path(d)
        lib=TOOL/"lib/x86_64-linux-gnu/ivl"
        iverilog=[str(TOOL/"bin/iverilog"),"-B",str(lib)] if (TOOL/"bin/iverilog").exists() else [shutil.which("iverilog") or "iverilog"]
        vvp=[str(TOOL/"bin/vvp"),"-M",str(lib)] if (TOOL/"bin/vvp").exists() else [shutil.which("vvp") or "vvp"]
        host=work/"host"
        subprocess.run(["gcc","-std=c11","-O2","-Wall","-Wextra","-Werror","-I",str(ROOT/"Software/tools"),
                        str(ROOT/"Tools/test_atlas_ne2000_host_cosim.c"),
                        str(ROOT/"Software/tools/atlas_ne2000_host_driver.c"),"-o",str(host)],check=True)
        for mode in ("packet","admin"):
            image=work/"rtl.vvp"
            subprocess.run([*iverilog,"-g2005-sv","-s","tb_ne2000_host_driver_cosim","-o",str(image),
                            *(["-DADMIN_MODE"] if mode=="admin" else []),
                            *(str(HW/n) for n in ("atlas_ne2000_packet_mmio.sv","atlas_ne2000_admin_mmio.sv","atlas_ne2000_admin_owner.sv","tb_ne2000_host_driver_cosim.sv"))],check=True)
            rtl=subprocess.Popen([*vvp,str(image)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
            cpu=subprocess.Popen([str(host),mode],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
            try:
                assert cpu.stdout and cpu.stdin and rtl.stdout and rtl.stdin
                for line in cpu.stdout:
                    rtl.stdin.write(line);rtl.stdin.flush()
                    reply=rtl.stdout.readline()
                    if not reply.startswith("R "):raise RuntimeError("RTL protocol failed: "+repr(reply))
                    cpu.stdin.write(reply[2:]);cpu.stdin.flush()
                if cpu.wait(timeout=10)!=0:raise RuntimeError("C driver failed: "+mode)
                rtl.stdin.close()
                if rtl.wait(timeout=10)!=0:raise RuntimeError("RTL failed: "+mode)
            finally:
                for proc in (cpu,rtl):
                    if proc.poll() is None:proc.kill();proc.wait()
if __name__=="__main__":
    main()
