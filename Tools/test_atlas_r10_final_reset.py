#!/usr/bin/env python3
"""Host and emulated Cortex-A9 final boot reset policy, no real I/O."""
import argparse,hashlib,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cross',type=Path,required=True);p.add_argument('--qemu',type=Path,required=True)
    a=p.parse_args();c=a.cross.resolve();q=a.qemu.resolve()
    bins={q:'94f4d938a299230026c759b348a5c8f8eaf05969ee5d7a6819598de8c6d342bb',
          c/'usr/bin/arm-linux-gnueabihf-gcc-14':'c502a6d1d3e6105b02d1737dca36d4194984934fef5a19d298e1e06aee5da5a8',
          c/'usr/arm-linux-gnueabihf/lib/ld-linux-armhf.so.3':'ca2b396825098cf0997921b8f8e89529b662b4814e5619c95c689c93e35b7fa9',
          c/'usr/arm-linux-gnueabihf/lib/libc.so.6':'2f6370faf28af181c727b3817c475888ed108714e57c0076f71081fe3de13e34'}
    for path,digest in bins.items():assert hashlib.sha256(path.read_bytes()).hexdigest()==digest,path
    env=dict(os.environ,PATH=str(c/'usr/bin')+':'+os.environ['PATH'],LD_LIBRARY_PATH=str(c/'usr/lib/x86_64-linux-gnu'))
    base=ROOT/'Software/driver/experimental';src=base/'atlas_r10_final_reset.c';original=src.read_text()
    args=['-std=c11','-O2','-Wall','-Wextra','-Werror','-I'+str(base),str(ROOT/'Tools/test_atlas_r10_final_reset.c'),str(base/'atlas_r10_master_idle.c')]
    arm=['-mcpu=cortex-a9','-mfpu=vfpv3-d16','-mfloat-abi=hard','--sysroot='+str(c)]
    with tempfile.TemporaryDirectory() as temp:
        d=Path(temp);outputs=[]
        for arch,cc,extra,runner in [('x86','gcc',[],[]),('arm',str(c/'usr/bin/arm-linux-gnueabihf-gcc-14'),arm,[str(q),'-cpu','cortex-a9','-L','/',str(c/'usr/arm-linux-gnueabihf/lib/ld-linux-armhf.so.3'),'--library-path',str(c/'usr/arm-linux-gnueabihf/lib')])]:
            exe=d/arch
            subprocess.run([cc,*args,*extra,str(src),'-o',str(exe)],check=True,env=env)
            r=subprocess.run([*runner,str(exe)],check=True,capture_output=True,env=env)
            outputs.append(r.stdout);print(arch,r.stdout.decode().strip())
        assert outputs[0]==outputs[1];print('Equal output SHA-256',hashlib.sha256(outputs[0]).hexdigest())
        faults=[('ignore consumed attempt','!s||s->started','!s'),
                ('ignore image pin','pinned_images_verified!=1||','((void)pinned_images_verified,0)||'),
                ('ignore final read fence','no_further_mmc_commands!=1','((void)no_further_mmc_commands,0)'),
                ('ignore other master released','(a.per&(ATLAS_R10_PER_MASTER_MASK&~SD))!=(ATLAS_R10_PER_MASTER_MASK&~SD)||',''),
                ('ignore SD live','a.per&(SD|REQUIRED_LIVE)','a.per&REQUIRED_LIVE'),
                ('wrong reset bit','expected.per|=SD','expected.per|=UINT32_C(1)<<20'),
                ('ignore stable changed intermediate bits','if(pair(o,&a,&b)||!same(&a,&expected))return -6;','if(pair(o,&a,&b))return -6;'),
                ('ignore stable changed final bits','||!same(&a,&expected)||!atlas_r10_peripheral_reset_observed','||!atlas_r10_peripheral_reset_observed')]
        for label,old,new in faults:
            assert original.count(old)==1,(label,original.count(old))
            f=d/'fault.c';f.write_text(original.replace(old,new))
            exe=d/'fault';subprocess.run(['gcc',*args,str(f),'-o',str(exe)],check=True,env=env)
            r=subprocess.run([str(exe)],capture_output=True,env=env)
            assert r.returncode!=0,label
            print('PASS compiling mutation rejected:',label)
if __name__=='__main__':main()
