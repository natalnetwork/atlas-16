#!/usr/bin/env python3
"""Native and emulated Cortex-A9 one-shot LW diagnostic policy + compiling mutations."""
import argparse,hashlib,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--cross',type=Path,required=True);p.add_argument('--qemu',type=Path,required=True);a=p.parse_args()
    c=a.cross.resolve();q=a.qemu.resolve()
    pins={q:'94f4d938a299230026c759b348a5c8f8eaf05969ee5d7a6819598de8c6d342bb',
          c/'usr/bin/arm-linux-gnueabihf-gcc-14':'c502a6d1d3e6105b02d1737dca36d4194984934fef5a19d298e1e06aee5da5a8',
          c/'usr/arm-linux-gnueabihf/lib/ld-linux-armhf.so.3':'ca2b396825098cf0997921b8f8e89529b662b4814e5619c95c689c93e35b7fa9',
          c/'usr/arm-linux-gnueabihf/lib/libc.so.6':'2f6370faf28af181c727b3817c475888ed108714e57c0076f71081fe3de13e34'}
    for path,digest in pins.items():assert path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest()==digest,path
    env=dict(os.environ,PATH=str(c/'usr/bin')+':'+os.environ['PATH'],LD_LIBRARY_PATH=str(c/'usr/lib/x86_64-linux-gnu'))
    base=ROOT/'Software/driver/experimental';src=base/'atlas_hps_lw_diag.c';original=src.read_text()
    args=['-std=c11','-O2','-Wall','-Wextra','-Werror','-I'+str(base),'-I'+str(base.parent),str(ROOT/'Tools/test_atlas_lw_diag.c'),str(base/'atlas_hps_gp_epoch.c'),str(base/'atlas_hps_gp_observer.c')]
    arm=['-mcpu=cortex-a9','-mfpu=vfpv3-d16','-mfloat-abi=hard','--sysroot='+str(c)]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);outputs=[]
        for arch,cc,extra,runner in [('x86','gcc',[],[]),('arm',str(c/'usr/bin/arm-linux-gnueabihf-gcc-14'),arm,[str(q),'-cpu','cortex-a9','-L','/',str(c/'usr/arm-linux-gnueabihf/lib/ld-linux-armhf.so.3'),'--library-path',str(c/'usr/arm-linux-gnueabihf/lib')])]:
            exe=d/arch
            subprocess.run([cc,*args,*extra,str(src),'-o',str(exe)],check=True,env=env)
            r=subprocess.run([*runner,str(exe)],check=True,capture_output=True,env=env);outputs.append(r.stdout);print(arch,r.stdout.decode().strip())
        assert outputs[0]==outputs[1];print('Equal output SHA-256',hashlib.sha256(outputs[0]).hexdigest())
        faults=[('skip exact scope','scope==d->scope&&facts==','facts=='),
                ('skip independent facts','scope==d->scope&&facts==ATLAS_LW_DIAG_REQUIRED','scope==d->scope'),
                ('skip every callback observation','return observed(d)&&d->ops.gp.safe','return d->ops.gp.safe'),
                ('skip fresh pre-close epoch','!observed(d)||atlas_gp_epoch_next(&d->epoch,&g)||!observed(d))\n        return fail(d);\n    if(d->ops.effect(d->ops.context,ATLAS_LW_DIAG_CLOSE))','!observed(d)||!observed(d))\n        return fail(d);\n    if(d->ops.effect(d->ops.context,ATLAS_LW_DIAG_CLOSE))'),
                ('skip sticky used latch','if(!d||d->used)return -1;','if(!d)return -1;'),
                ('omit independent fence','d->ops.fence(d->ops.context);','(void)d->ops.context;')]
        for label,old,new in faults:
            assert original.count(old)==1,(label,original.count(old))
            f=d/'fault.c';f.write_text(original.replace(old,new))
            exe=d/'fault'
            subprocess.run(['gcc',*args,str(f),'-o',str(exe)],check=True,env=env)
            r=subprocess.run([str(exe)],capture_output=True,env=env)
            assert r.returncode!=0,label
            print('PASS compiling mutation rejected:',label)
if __name__=='__main__':main()
