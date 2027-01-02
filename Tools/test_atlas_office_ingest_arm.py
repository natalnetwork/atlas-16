"""Actual x86/ARM witness-ingress output equivalence on real RTL fixtures."""
import argparse,hashlib,os,struct,subprocess,tempfile
from pathlib import Path
from test_atlas_office_projection_store import samples
from atlas_atx3_banked import ROOT
def main():
    p=argparse.ArgumentParser();p.add_argument('sheet',type=Path);p.add_argument('db',type=Path);p.add_argument('db2',type=Path)
    p.add_argument('--arm-root',type=Path,required=True);p.add_argument('--arm-crypto',type=Path,required=True);p.add_argument('--qemu',type=Path,required=True);a=p.parse_args()
    models=list(samples((a.sheet,a.db,a.db2)))
    data=b''.join(struct.pack('<BHH',profile,len(i),len(s))+i+s for profile,(_,i,s,_,_) in enumerate(models,1))
    expected=''.join(f'{kind} {len(payload)} {hashlib.sha256(payload).hexdigest()} {payload.hex()}\n' for _,_,_,payload,kind in models).encode()
    armroot=a.arm_root.resolve();crypto=a.arm_crypto.resolve();lib=crypto/'lib/arm-linux-gnueabihf';src=ROOT/'Software/tools'
    flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-I'+str(src)]
    files=[str(src/n) for n in ('atlas_document_capture.c','atlas_app_state_codec.c','atlas_app_state_capture.c','atlas_office_ingest.c')]+[str(ROOT/'Tools/test_atlas_office_ingest_cross.c')]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);host=d/'host';arm=d/'arm'
        subprocess.run(['cc',*flags,*files,'-lcrypto','-o',str(host)],check=True)
        env={**os.environ,'LD_LIBRARY_PATH':str(armroot/'lib/x86_64-linux-gnu')}
        subprocess.run([str(armroot/'bin/arm-linux-gnueabihf-gcc-14'),'--sysroot='+str(armroot.parent),'-mcpu=cortex-a9','-mfloat-abi=hard',
            *flags,'-I'+str(crypto/'include'),'-I'+str(crypto/'include/arm-linux-gnueabihf'),*files,'-L'+str(lib),'-Wl,-rpath-link,'+str(lib),'-lcrypto','-o',str(arm)],check=True,env=env)
        h=subprocess.check_output([str(host)],input=data,timeout=60)
        q=subprocess.check_output([str(a.qemu.resolve()),'-cpu','cortex-a9','-L',str(armroot/'arm-linux-gnueabihf'),'-E','LD_LIBRARY_PATH='+str(lib),str(arm)],input=data,timeout=60)
        assert h==q==expected
        print('PASS exact host/Cortex-A9 QEMU/Python three actual projected models, witness corruption and stale scope refused')
if __name__=='__main__':main()
