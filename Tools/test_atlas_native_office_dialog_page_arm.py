"""Native guarded C catalog/page bytes, host versus Cortex-A9 QEMU."""
import argparse,hashlib,os,struct,subprocess,tempfile
from pathlib import Path
from test_atlas_file_rpc import ROOT,GenerationStore,build_image,rcp
from test_atlas_native_office_dialog_page import oracle
from test_atlas_native_office_intent_client import Notice
def main():
    p=argparse.ArgumentParser();p.add_argument('--arm-root',required=True,type=Path);p.add_argument('--arm-crypto',required=True,type=Path);p.add_argument('--qemu',required=True,type=Path);a=p.parse_args()
    root=a.arm_root.resolve();crypto=a.arm_crypto.resolve();lib=crypto/'lib/arm-linux-gnueabihf';src=ROOT/'Software/tools'
    flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-I'+str(src)]
    files=[str(src/x)for x in ('atlas_file_store.c','atlas_native_office_selection.c')]+[str(ROOT/'Tools/test_atlas_native_office_dialog_page_cross.c')]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);host=d/'host';arm=d/'arm'
        subprocess.run(['cc',*flags,*files,'-lcrypto','-o',str(host)],check=True)
        env={**os.environ,'LD_LIBRARY_PATH':str(root/'lib/x86_64-linux-gnu')}
        subprocess.run([str(root/'bin/arm-linux-gnueabihf-gcc-14'),'--sysroot='+str(root.parent),'-mcpu=cortex-a9','-mfloat-abi=hard',*flags,'-I'+str(crypto/'include'),'-I'+str(crypto/'include/arm-linux-gnueabihf'),*files,'-L'+str(lib),'-Wl,-rpath-link,'+str(lib),'-lcrypto','-o',str(arm)],check=True,env=env)
        files={f'F{i:03}.ASH':b'a' for i in range(130)}|{f'D{i:03}.ADB':b'd'for i in range(126)}
        fs=GenerationStore.initialize(d/'store',build_image(files));old=fs.read();r=rcp(old.receipt)
        receipt=struct.pack('<QI',r.generation,r.sectors)+r.image_name.ljust(58,b'\0')+bytes(r.digest)
        digest=hashlib.sha256();pages=0
        for prof in (1,2,3):
            n=Notice(0x1122334455667788,0xdeadbeef01234567,0x12340001,77,65535,prof,2,1,1)
            expected=b''.join(oracle(r,n,files,first)for first in range(0,130 if prof==1 else 126,4))
            argv=[str(fs.root),str(prof)]
            h=subprocess.check_output([str(host),*argv],input=receipt,timeout=90)
            q=subprocess.check_output([str(a.qemu.resolve()),'-cpu','cortex-a9','-L',str(root/'arm-linux-gnueabihf'),'-E','LD_LIBRARY_PATH='+str(lib),str(arm),*argv],input=receipt,timeout=90)
            assert h==q==expected;digest.update(h);pages+=len(h)//208
        assert fs.read()==old
        print('PASS',pages,'actual guarded catalog pages Python/host/Cortex-A9 QEMU SHA256',digest.hexdigest())
if __name__=='__main__':main()
