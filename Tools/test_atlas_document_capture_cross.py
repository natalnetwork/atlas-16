"""Cross-check actual x86 + Cortex-A9 QEMU capture bytes/digests, not HPS timing."""
import argparse,hashlib,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--arm-root",type=Path,required=True);a=p.parse_args()
    arm=a.arm_root.resolve();gcc=arm/"bin/arm-linux-gnueabihf-gcc-14";qemu=arm/"bin/qemu-arm"
    env={**os.environ,"LD_LIBRARY_PATH":str(arm/"lib/x86_64-linux-gnu")+
         (os.pathsep+os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")}
    flags=["-std=c11","-O2","-Wall","-Wextra","-Werror","-pedantic","-I"+str(ROOT/"Software/tools")]
    src=[str(ROOT/"Software/tools/atlas_document_capture.c"),str(ROOT/"Tools/test_atlas_document_capture_cross.c")]
    with tempfile.TemporaryDirectory() as d:
        d=Path(d);host=d/"host";target=d/"arm";arm_lib=arm/"lib/arm-linux-gnueabihf"
        subprocess.run(["cc",*flags,*src,"-lcrypto","-o",str(host)],check=True)
        subprocess.run([str(gcc),"-static","-mcpu=cortex-a9","-mfloat-abi=hard",*flags,
                        "-I"+str(arm/"include"),"-I"+str(arm/"include/arm-linux-gnueabihf"),*src,
                        *[str(arm_lib/x) for x in ("libcrypto.a","libzstd.a","libz.a")],"-ldl","-pthread","-o",str(target)],env=env,check=True)
        h=subprocess.check_output([str(host)],text=True,timeout=60)
        t=subprocess.check_output([str(qemu),"-cpu","cortex-a9",str(target)],env=env,text=True,timeout=60)
        assert h==t
        lines=h.splitlines();assert len(lines)==3
        for line,n in zip(lines,(0,515,4194304)):
            count,sha=line.split();assert int(count)==n
            data=bytes(((i*73)^(i>>3)^(i>>11)^83)&255 for i in range(n))
            assert hashlib.sha256(data).hexdigest()==sha
            print("PASS host/ARM/QEMU/hashlib exact immutable digest/readback",n,sha)
if __name__=="__main__":main()
