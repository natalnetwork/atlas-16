#!/usr/bin/env python3
"""Actual OpenSSL EVP SHA benchmark on x86 and emulated Cortex-A9.
The emulated sample times are recorded only as host/emulator observations,
never actual HPS cycles. Does not access devices or media.
"""
import argparse,hashlib,json,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--arm-root",type=Path,required=True,help="ARM cross-toolchain usr directory with static libcrypto, libzstd, libz")
    p.add_argument("--report",type=Path,required=True)
    a=p.parse_args();arm=a.arm_root.resolve();source=ROOT/"Tools/benchmark_atlas_sha256_evp.c"
    gcc=arm/"bin/arm-linux-gnueabihf-gcc-14";qemu=arm/"bin/qemu-arm"
    env={**os.environ,"LD_LIBRARY_PATH":str(arm/"lib/x86_64-linux-gnu")+
         (os.pathsep+os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")}
    flags=["-std=c11","-O2","-Wall","-Wextra","-Werror","-pedantic"]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);host=d/"host";target=d/"arm"
        subprocess.run(["cc",*flags,str(source),"-lcrypto","-o",str(host)],check=True)
        armlibs=arm/"lib/arm-linux-gnueabihf"
        subprocess.run([str(gcc),"-static","-mcpu=cortex-a9","-mfloat-abi=hard",*flags,
           "-I"+str(arm/"include"),"-I"+str(arm/"include/arm-linux-gnueabihf"),str(source),
           *[str(armlibs/x) for x in ("libcrypto.a","libzstd.a","libz.a")],"-ldl","-pthread","-o",str(target)],
           env=env,check=True)
        def execute(cmd,environment=None):
            data=subprocess.check_output([str(x) for x in cmd],env=environment,text=True,timeout=180)
            return [{k:int(v) if k!="sha256" else v for k,v in (x.split("=") for x in l.split())} for l in data.splitlines()]
        x=execute([host]);y=execute([qemu,"-cpu","cortex-a9",target],env)
        assert [r["bytes"] for r in x]==[4096,4194304]==[r["bytes"] for r in y]
        for one,two in zip(x,y):
            n=one["bytes"]
            expected=hashlib.sha256(bytes(((i*73)^(i>>3)^(i>>11)^(i>>19)^83)&255 for i in range(n))).hexdigest()
            assert one["sha256"]==expected==two["sha256"] and one["repetitions"]==two["repetitions"]
            print("PASS independent hashlib, actual host EVP, emulated ARM EVP",n,expected,flush=True)
        report={"schema":"atlas-sha256-evp-cross-v1","scope":"actual x86 library and static ARMv7 Cortex-A9 QEMU user-mode; timings are host observations only, not HPS cycles",
                "compiler":subprocess.check_output([str(gcc),"--version"],env=env,text=True).splitlines()[0],
                "emulator":subprocess.check_output([str(qemu),"--version"],env=env,text=True).splitlines()[0],
                "arm_openssl_package":"3.5.9-1~deb13u1","source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),
                "x86":x,"arm_qemu":y,"digest_pairs_exact":2}
        a.report.write_text(json.dumps(report,indent=2)+"\n")
if __name__=="__main__":
    main()
