#!/usr/bin/env python3
"""Compare canonical offline partition evidence on native and Cortex-A9 C.
No block device reads, mounts or authorization."""
import argparse,hashlib,os,subprocess,tempfile
from pathlib import Path
from atlas_sd_data_partition_plan import plan
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('boot_image',type=Path)
    p.add_argument('--cross',type=Path,required=True)
    p.add_argument('--qemu',type=Path,required=True)
    a=p.parse_args()
    c=a.cross.resolve();q=a.qemu.resolve()
    pins={q:'94f4d938a299230026c759b348a5c8f8eaf05969ee5d7a6819598de8c6d342bb',
          c/'usr/bin/arm-linux-gnueabihf-gcc-14':'c502a6d1d3e6105b02d1737dca36d4194984934fef5a19d298e1e06aee5da5a8',
          c/'usr/arm-linux-gnueabihf/lib/ld-linux-armhf.so.3':'ca2b396825098cf0997921b8f8e89529b662b4814e5619c95c689c93e35b7fa9',
          c/'usr/arm-linux-gnueabihf/lib/libc.so.6':'2f6370faf28af181c727b3817c475888ed108714e57c0076f71081fe3de13e34'}
    for path,digest in pins.items():assert path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest()==digest,path
    assert a.boot_image.is_file() and not a.boot_image.is_symlink()
    m,_=plan(a.boot_image.read_bytes(),243597312,512)
    env=dict(os.environ,PATH=str(c/'usr/bin')+':'+os.environ['PATH'],LD_LIBRARY_PATH=str(c/'usr/lib/x86_64-linux-gnu'))
    base=ROOT/'Software/tools'
    args=['-std=c11','-O2','-Wall','-Wextra','-Werror','-I'+str(base),str(ROOT/'Tools/atlas_sd_layout_fixture.c')]
    src=base/'atlas_sd_layout.c'
    arm=['-mcpu=cortex-a9','-mfpu=vfpv3-d16','-mfloat-abi=hard','--sysroot='+str(c)]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);f=d/'mbr.bin';f.write_bytes(m);out=[]
        for arch,cc,extra,runner in [('x86','gcc',[],[]),('arm',str(c/'usr/bin/arm-linux-gnueabihf-gcc-14'),arm,[str(q),'-cpu','cortex-a9','-L','/',str(c/'usr/arm-linux-gnueabihf/lib/ld-linux-armhf.so.3'),'--library-path',str(c/'usr/arm-linux-gnueabihf/lib')])]:
            exe=d/arch
            subprocess.run([cc,*args,*extra,str(src),'-o',str(exe)],check=True,env=env)
            r=subprocess.run([*runner,str(exe),str(f)],check=True,capture_output=True,env=env)
            out.append(r.stdout);print(arch,r.stdout.decode().strip())
        assert out[0]==out[1]
        print('Paired result SHA-256:',hashlib.sha256(out[0]).hexdigest())
        # Compile independent weakened implementations and demand failure.
        original=src.read_text()
        mutants=[('partial MBR','memcmp(m,expected,sizeof expected)','memcmp(m+446,expected+446,66)'),
                 ('wrong parent','!same(p->parent,e->disk)','0'),
                 ('duplicate devices','if(same(p->device,e->parts[j].device))return 0;','if(0&&same(p->device,e->parts[j].device))return 0;'),
                 ('wrong size','p->size!=count[i]','0'),
                 ('missing disk sequence','!e->diskseq','0')]
        for name,old,new in mutants:
            assert original.count(old)==1,name
            mutant=d/'mutant.c';mutant.write_text(original.replace(old,new))
            exe=d/'mutant'
            subprocess.run(['gcc',*args,str(mutant),'-o',str(exe)],check=True,env=env)
            r=subprocess.run([str(exe),str(f)],capture_output=True,env=env)
            assert r.returncode!=0,name
            print('PASS mutation rejected:',name)
if __name__=='__main__':main()
