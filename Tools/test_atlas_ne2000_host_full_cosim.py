#!/usr/bin/env python3
"""Actual three-clock NIC, production C portable host driver, simulated peer."""
import argparse,os
from pathlib import Path
import shutil
import subprocess
import tempfile
from ne2000_host_test_target import add_target_options,target_flags,test_command
from test_ne2000_mmio_frontend import FILES,HW,TOP
ROOT=HW.parent
TOOL=ROOT.parent/"toolchain/iverilog/usr"

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--stress",action="store_true");ap.add_argument("--tagged",action="store_true");ap.add_argument("--lease-provider",action="store_true");ap.add_argument("--managed",action="store_true");ap.add_argument("--observed",action="store_true");ap.add_argument("--guarded-frame",action="store_true");ap.add_argument("--guarded-frame-slow",action="store_true");ap.add_argument("--guarded-frame-fast",action="store_true");ap.add_argument("--guarded-frame-fast-tight",action="store_true");ap.add_argument("--sanitize",action="store_true");ap.add_argument("--archive",type=Path);add_target_options(ap);args=ap.parse_args();flags=target_flags(ap,args)
    if args.archive and (args.sanitize or not args.archive.is_file()):ap.error("archive requires existing uninstrumented archive and no sanitizer")
    if (args.guarded_frame or args.guarded_frame_slow or args.guarded_frame_fast or args.guarded_frame_fast_tight) and (not args.observed or args.stress or args.lease_provider or sum((args.guarded_frame,args.guarded_frame_slow,args.guarded_frame_fast,args.guarded_frame_fast_tight))!=1):ap.error("one guarded frame mode requires --observed without other test modes")
    if args.observed and not args.managed:ap.error("--observed requires --managed")
    if args.managed and not args.tagged:ap.error("--managed requires --tagged")
    if args.lease_provider and (not args.tagged or args.stress):ap.error("--lease-provider requires --tagged without --stress")
    with tempfile.TemporaryDirectory(prefix="atlas-ne-full-cosim-") as d:
        work=Path(d)
        lib=TOOL/"lib/x86_64-linux-gnu/ivl"
        cc=[str(TOOL/"bin/iverilog"),"-B",str(lib)] if (TOOL/"bin/iverilog").exists() else [shutil.which("iverilog") or "iverilog"]
        vm=[str(TOOL/"bin/vvp"),"-M",str(lib)] if (TOOL/"bin/vvp").exists() else [shutil.which("vvp") or "vvp"]
        host=work/"host";image=work/"rtl.vvp";tb="tb_ne2000_host_full_cosim"
        subprocess.run([args.cc,"-std=c11","-O2","-Wall","-Wextra","-Werror",*flags,*(["-DATLAS_TAGGED_INGRESS"] if args.tagged else []),*(["-DATLAS_MANAGED_INGRESS"] if args.managed else []),*(["-DATLAS_OBSERVED_INGRESS"] if args.observed else []),"-I",str(ROOT/"Software/tools"),
                        str(ROOT/"Tools/test_atlas_ne2000_host_full_cosim.c"),
                        *(["-Wl,--whole-archive",str(args.archive.resolve()),"-Wl,--no-whole-archive"] if args.archive else [str(ROOT/"Software/tools/atlas_ne2000_host_driver.c"),str(ROOT/"Software/tools/atlas_ne2000_packet_runner.c"),str(ROOT/"Software/tools/atlas_ne2000_lane_service.c"),str(ROOT/"Software/tools/atlas_ne2000_frame_service.c"),str(ROOT/"Software/tools/atlas_ne2000_offline_loop.c"),str(ROOT/"Software/tools/atlas_ne2000_bus_guard.c"),*([str(ROOT/"Software/tools/atlas_ne2000_authority_observer.c"),str(ROOT/"Software/tools/atlas_ne2000_authority_monitor.c")] if args.observed else [])]),"-o",str(host)],check=True)
        subprocess.run([*cc,"-g2012",*(["-DATLAS_TAGGED_INGRESS"] if args.tagged else []),*(["-DATLAS_MANAGED_INGRESS"] if args.managed else []),*(["-DATLAS_OBSERVED_INGRESS"] if args.observed else []),"-s",tb,*(["-P"+tb+".SOURCE_BUDGET=262144"] if args.guarded_frame_slow else ["-P"+tb+".SOURCE_BUDGET=4096"] if args.guarded_frame_fast_tight else []),"-o",str(image),
                        *(str(HW/(n+".sv")) for n in (TOP,*FILES,*(("atlas_ne2000_tagged_mmio_frontend","atlas_ne2000_packet_ingress_gate") if args.tagged else ()),*(("atlas_ne2000_managed_mmio_frontend","atlas_ne2000_service_authority") if args.managed else ()),*(("atlas_ne2000_observed_mmio_frontend","atlas_ne2000_authority_view") if args.observed else ()),tb))],check=True)
        rtl=subprocess.Popen([*vm,str(image),*(["+stress"] if args.stress or args.guarded_frame or args.guarded_frame_slow or args.guarded_frame_fast or args.guarded_frame_fast_tight else [])],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
        cpu=subprocess.Popen(test_command(args,host,*( ["--stress"] if args.stress else ["--guarded-frame-fast-tight"] if args.guarded_frame_fast_tight else ["--guarded-frame-fast"] if args.guarded_frame_fast else ["--guarded-frame-slow"] if args.guarded_frame_slow else ["--guarded-frame-timeout"] if args.guarded_frame else ["--lease-provider"] if args.lease_provider else [])),stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1,env={**os.environ,"ASAN_OPTIONS":"detect_leaks=0"})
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
