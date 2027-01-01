#!/usr/bin/env python3
"""Compare real x86 and emulated ARM C ABI/status, no device access."""
import argparse,hashlib,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--cross',type=Path,required=True);p.add_argument('--qemu',type=Path,required=True);p.add_argument('--openssl',type=Path,required=True);a=p.parse_args()
    c=a.cross.resolve();q=a.qemu.resolve();ss=a.openssl.resolve()
    pins={q:'94f4d938a299230026c759b348a5c8f8eaf05969ee5d7a6819598de8c6d342bb',
          c/'usr/bin/arm-linux-gnueabihf-gcc-14':'c502a6d1d3e6105b02d1737dca36d4194984934fef5a19d298e1e06aee5da5a8',
          c/'usr/arm-linux-gnueabihf/lib/ld-linux-armhf.so.3':'ca2b396825098cf0997921b8f8e89529b662b4814e5619c95c689c93e35b7fa9',
          c/'usr/arm-linux-gnueabihf/lib/libc.so.6':'2f6370faf28af181c727b3817c475888ed108714e57c0076f71081fe3de13e34',
          ss/'usr/lib/arm-linux-gnueabihf/libcrypto.so.3':'8733b9b09d265a82ef529b14015d451309efbc53cc56b0c2fe943d47b41c442d',
          ss/'usr/lib/arm-linux-gnueabihf/libz.so.1.3.1':'3be252240c726af7af9a54e385e660c6302e0d31610231340fa0da118efa252b',
          ss/'usr/lib/arm-linux-gnueabihf/libzstd.so.1.5.7':'59b0710544dab42c5b21852747720dfcbedca5ccb9e4fb5b7c68f0f2e432e140'}
    for path,digest in pins.items():assert path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest()==digest,path
    # Invoke the exact ARM loader explicitly with -L /: otherwise QEMU
    # remaps open("/") to its libc prefix and fails the real mount witness.
    env=dict(os.environ,PATH=str(c/'usr/bin')+':'+os.environ['PATH'],LD_LIBRARY_PATH=str(c/'usr/lib/x86_64-linux-gnu'))
    base=ROOT/'Software/tools';files=[ROOT/'Tools/atlas_internal_journal_arm_fixture.c',*[base/n for n in ('atlas_vfat_retained_status.c','atlas_vfat_intent.c','atlas_file_mount_witness.c','atlas_vfat_mount.c','atlas_vfat_exchange.c','atlas_vfat_release.c')]]
    args=['-std=c11','-O2','-Wall','-Wextra','-Werror','-I'+str(base)]
    arm=['-mcpu=cortex-a9','-mfpu=vfpv3-d16','-mfloat-abi=hard','-D_FILE_OFFSET_BITS=64','-D_TIME_BITS=64','--sysroot='+str(c),'-I'+str(ss/'usr/include'),'-I'+str(ss/'usr/include/arm-linux-gnueabihf'),'-L'+str(ss/'usr/lib/arm-linux-gnueabihf'),'-Wl,-rpath-link,'+str(ss/'usr/lib/arm-linux-gnueabihf')]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);outputs=[]
        for arch,cc,extra,runner in [('x86','gcc',[],[]),('arm',str(c/'usr/bin/arm-linux-gnueabihf-gcc-14'),arm,[str(q),'-cpu','cortex-a9','-L','/',str(c/'usr/arm-linux-gnueabihf/lib/ld-linux-armhf.so.3'),'--library-path',str(ss/'usr/lib/arm-linux-gnueabihf')+':'+str(c/'usr/arm-linux-gnueabihf/lib')])]:
            exe=d/arch;data=d/(arch+'-data');data.mkdir()
            subprocess.run([cc,*args,*extra,*map(str,files),'-lcrypto','-o',str(exe)],check=True,env=env)
            r=subprocess.run([*runner,str(exe),str(data)],env=env,capture_output=True,text=True,timeout=60)
            assert r.returncode==0,(arch,r.returncode,r.stdout,r.stderr)
            assert 'PASS 12 actual retained observations' in r.stdout
            outputs.append(r.stdout)
            print('PASS',arch,'actual retained status + internal scope fixture')
        assert outputs[0]==outputs[1]
        print('PASS exact x86 / emulated Cortex-A9 result strings',hashlib.sha256(outputs[0].encode()).hexdigest())
if __name__=='__main__':main()
