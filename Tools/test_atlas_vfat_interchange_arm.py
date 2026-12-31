"""Cross-build actual mount guard/exchange/store C and compare x86/ARMv7
execution on byte-identical disposable ordinary-directory fixtures.
The staged import is committed through existing actual C journaled RPC
process on each architecture; no physical HPS, vfat mount or removable I/O.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
from test_atlas_file_rpc import ROOT,GenerationStore,build_image,COMMIT,BEGIN,CHUNK,decode,md
from test_atlas_file_store_arm import Native

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cc",required=True);p.add_argument("--qemu-arm",required=True)
    p.add_argument("--sysroot",required=True,type=Path);p.add_argument("--report",type=Path);a=p.parse_args()
    root=a.sysroot.resolve();env=dict(os.environ,PATH=str(root/"usr/bin")+":"+os.environ["PATH"],
        LD_LIBRARY_PATH=str(root/"usr/lib/x86_64-linux-gnu"))
    flags=["-std=c11","-O2","-Wall","-Wextra","-Werror","-pedantic","-pthread","-I"+str(ROOT/"Software/tools")]
    arm=["-mcpu=cortex-a9","-mfpu=vfpv3-d16","-mfloat-abi=hard","-static","-D_FILE_OFFSET_BITS=64","-D_TIME_BITS=64",
         "-I"+str(root/"usr/include"),"-I"+str(root/"usr/include/arm-linux-gnueabihf"),"-L"+str(root/"usr/lib/arm-linux-gnueabihf")]
    tools=ROOT/"Software/tools"
    core=[tools/n for n in ("atlas_file_store.c","atlas_file_durable.c","atlas_file_journal.c","atlas_file_rpc.c")]
    exchange=[tools/n for n in ("atlas_file_mount_witness.c","atlas_vfat_mount.c","atlas_vfat_exchange.c","atlas_vfat_interchange.c","atlas_vfat_release.c")]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        def build(cc,extra,target,files,libs):
            subprocess.run([cc,*flags,*extra,*map(str,files),*libs,"-o",str(target)],env=env,check=True)
        for tag,cc,extra,libs in (("x86","cc",[],["-lcrypto"]),("arm",a.cc,arm,["-lcrypto","-ldl","-lz","-lzstd"])):
            build(cc,extra,d/(tag+"-exchange"),[ROOT/"Tools/atlas_vfat_interchange_arm_fixture.c",*core,*exchange],libs)
            build(cc,extra,d/(tag+"-store"),[ROOT/"Tools/atlas_file_store_process_fixture.c",*core],libs)
        reports=[]
        big=bytes(range(256))*16384;pc=bytes(range(256))*2+b"!!!"
        for tag,runner in (("x86",[]),("arm",[a.qemu_arm,"-cpu","cortex-a9"])):
            fixture=d/tag;fixture.mkdir();(fixture/"journal").mkdir(mode=0o700);ext=fixture/"external";ext.mkdir(mode=0o700)
            original=GenerationStore.initialize(fixture/"store",build_image({"A.TXT":b"original","BIG.BIN":big,"EMPTY.BIN":b""}))
            prior=original.read();(ext/"PC.BAS").write_bytes(pc)
            process=subprocess.run([*runner,str(d/(tag+"-exchange")),str(fixture/"store"),str(ext),hashlib.sha256(pc).hexdigest()],
                env=env,check=True,capture_output=True,timeout=120)
            digest,data=process.stdout.split(b"\n",1)
            assert digest.decode()==hashlib.sha256(big).hexdigest() and data==pc,(tag,process.stdout[:100],process.stderr)
            assert (ext/"PCBIG.BIN").read_bytes()==big and (ext/"PC.BAS").read_bytes()==pc
            assert not (ext/"DENIED").exists() and original.read()==prior
            proc=Native([*runner,str(d/(tag+"-store"))],fixture,True)
            try:
                proc.bind(prior.receipt)
                begin=decode(proc.raw(proc.wire(BEGIN,name=b"IMPORTED.BAS",offset=len(data),payload=md(data))))
                assert begin["code"]=="OK";tr=begin["txid"]
                for i in range(0,len(data),512):
                    assert decode(proc.raw(proc.wire(CHUNK,txid=tr,offset=i,payload=data[i:i+512])))["code"]=="OK"
                reply=decode(proc.raw(proc.wire(COMMIT,txid=tr)))
                assert reply["code"]=="OK" and reply["outcome"]=="COMMITTED"
                proc.finish();proc.stop()
            finally:proc.abort()
            final=original.read()
            assert final.image==build_image({"A.TXT":b"original","BIG.BIN":big,"EMPTY.BIN":b"","IMPORTED.BAS":pc})
            assert original.read_retained(prior.receipt)==prior
            report=dict(export_sha256=digest.decode(),import_sha256=hashlib.sha256(data).hexdigest(),final_image_sha256=final.receipt.sha256,
                        export_bytes=len(big),import_bytes=len(data),new_generation=final.receipt.generation)
            reports.append(report);print("PASS",tag,report,flush=True)
        assert reports[0]==reports[1]
        result=dict(x86=reports[0],arm_cortex_a9_qemu=reports[1],exact_result=True,release_evidence_parser=True,physical_hps=False,physical_vfat=False)
        if a.report:a.report.write_text(json.dumps(result,indent=2)+"\n")
        print("PASS exact x86 / ARM Cortex-A9 QEMU export, import handoff and durable generation")
if __name__=="__main__":main()
