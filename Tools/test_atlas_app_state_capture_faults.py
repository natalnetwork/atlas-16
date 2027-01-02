import argparse,os,struct,subprocess,tempfile
from pathlib import Path
from test_atlas_app_state_capture import samples,ROOT
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--arm-root',type=Path);parser.add_argument('--arm-crypto',type=Path);parser.add_argument('--qemu',type=Path);args=parser.parse_args()
    _,image,state,_,_=next(samples())
    raw=struct.pack('<HH',len(image),len(state))+image+state
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'fault';src=ROOT/'Software/tools'
        flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-I'+str(src),
            str(src/'atlas_document_capture.c'),str(src/'atlas_app_state_codec.c'),os.environ.get('ATLAS_APP_STATE_CAPTURE_SOURCE',str(src/'atlas_app_state_capture.c')),
            str(ROOT/'Tools/test_atlas_app_state_capture_faults.c'),
            '-Wl,--wrap=malloc','-Wl,--wrap=EVP_Digest','-Wl,--wrap=atlas_doc_capture_append']
        subprocess.run(['cc',*flags,'-lcrypto','-o',str(p)],check=True)
        out=subprocess.check_output([str(p)],input=raw,timeout=60);print(out.decode().strip())
        if args.arm_root:
            assert args.arm_crypto and args.qemu
            a=args.arm_root.resolve();crypto=args.arm_crypto.resolve();lib=crypto/'lib/arm-linux-gnueabihf'
            env={**os.environ,'LD_LIBRARY_PATH':str(a/'lib/x86_64-linux-gnu')}
            target=Path(td)/'arm'
            subprocess.run([str(a/'bin/arm-linux-gnueabihf-gcc-14'),'--sysroot='+str(a.parent),'-mcpu=cortex-a9','-mfloat-abi=hard',
                '-I'+str(crypto/'include'),'-I'+str(crypto/'include/arm-linux-gnueabihf'),*flags,
                '-L'+str(lib),'-Wl,-rpath-link,'+str(lib),'-lcrypto','-o',str(target)],env=env,check=True)
            arm=subprocess.check_output([str(args.qemu.resolve()),'-cpu','cortex-a9','-L',str(a/'arm-linux-gnueabihf'),'-E','LD_LIBRARY_PATH='+str(lib),str(target)],input=raw,timeout=90)
            assert arm==out;print('PASS exact Cortex-A9 QEMU fault handling')
if __name__=='__main__':main()
