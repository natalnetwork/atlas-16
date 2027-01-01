#!/usr/bin/env python3
"""Actual generic ARM Linux with two identical and one modified sparse regular disk image.
Read-only VM disk attachments; no host device or SoCFPGA access."""
import argparse,hashlib,lzma,os,stat,subprocess,tempfile
from pathlib import Path
from atlas_sd_data_partition_plan import plan
from test_atlas_internal_journal_system import REL,MODULE_PINS,LIB_PINS,sha
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('boot_image',type=Path)
    p.add_argument('--system',type=Path,required=True);p.add_argument('--cross',type=Path,required=True)
    p.add_argument('--live-source',type=Path,default=ROOT/'Software/tools/atlas_sd_layout_live.c')
    a=p.parse_args();q=a.system.resolve();cross=a.cross.resolve()
    kernel=q/'boot'/('vmlinuz-'+REL);dtb=q/'usr/lib'/('linux-image-'+REL)/'vexpress-v2p-ca9.dtb'
    assert sha(kernel)=='1a5b58e752f586291644154ac97cfab4b9aa8236721b68c7fc675d15f746a66d'
    assert sha(dtb)=='cb35d197143510bcdadf022f925c23735c4e453f4aa7a207cfbc2b6fb99cb24d'
    assert sha(q/'usr/bin/qemu-system-arm')=='0dfd6c04c472cf2e6478092caf090a963a6e9ae354ffe39cfc309966430c093e'
    assert sha(cross/'usr/bin/arm-linux-gnueabihf-gcc-14')=='c502a6d1d3e6105b02d1737dca36d4194984934fef5a19d298e1e06aee5da5a8'
    assert a.boot_image.is_file() and not a.boot_image.is_symlink()
    boot=a.boot_image.read_bytes();m,_=plan(boot,243597312,512)
    arm_lib=cross/'usr/arm-linux-gnueabihf/lib'
    env=dict(os.environ,PATH=str(cross/'usr/bin')+':'+os.environ['PATH'],LD_LIBRARY_PATH=str(cross/'usr/lib/x86_64-linux-gnu'))
    base=ROOT/'Software/tools'
    files=[ROOT/'Tools/atlas_sd_layout_live_fixture.c',a.live_source.resolve(),base/'atlas_sd_layout.c',base/'atlas_vfat_device_scope.c']
    with tempfile.TemporaryDirectory(prefix='atlas-sd-layout-vm-') as td:
        d=Path(td);init=d/'init';ramfs=d/'initramfs.cpio'
        subprocess.run([str(cross/'usr/bin/arm-linux-gnueabihf-gcc-14'),'-std=c11','-O2','-Wall','-Wextra','-Werror','-I'+str(base),'-mcpu=cortex-a9','-mfpu=vfpv3-d16','-mfloat-abi=hard','-D_FILE_OFFSET_BITS=64','-D_TIME_BITS=64','--sysroot='+str(cross),'-ffunction-sections','-fdata-sections','-Wl,--gc-sections',*map(str,files),'-o',str(init)],env=env,check=True)
        cpio=bytearray();ino=0
        def add(name,mode,data=b'',major=0,minor=0):
            nonlocal ino
            ino+=1;nb=name.encode()+b'\0';fields=(ino,mode,0,0,1,0,len(data),0,0,major,minor,len(nb),0)
            cpio.extend(b'070701'+''.join(f'{v:08x}' for v in fields).encode()+nb);cpio.extend(b'\0'*(-len(cpio)%4));cpio.extend(data);cpio.extend(b'\0'*(-len(cpio)%4))
        for n in ('dev','proc','sys','lib','modules'):add(n,stat.S_IFDIR|0o755)
        add('dev/console',stat.S_IFCHR|0o600,major=5,minor=1)
        add('init',stat.S_IFREG|0o755,init.read_bytes());add('empty',stat.S_IFREG|0o600,bytes(512))
        mods=q/'usr/lib/modules'/REL
        for n in ('virtio_mmio','virtio_blk'):
            paths=list(mods.rglob(n+'.ko.xz'));assert len(paths)==1 and sha(paths[0])==MODULE_PINS[n];add('modules/'+n+'.ko',stat.S_IFREG|0o644,lzma.decompress(paths[0].read_bytes()))
        for n in ('ld-linux-armhf.so.3','libc.so.6','libgcc_s.so.1'):
            assert sha(arm_lib/n)==LIB_PINS[n],n
            add('lib/'+n,stat.S_IFREG|0o755,(arm_lib/n).read_bytes())
        add('TRAILER!!!',0);ramfs.write_bytes(cpio)
        disks=[]
        for i in range(3):
            f=d/f'card{i}.img'
            with f.open('xb') as fd:
                fd.write(m if i<2 else bytes([1])+m[1:]);fd.write(boot[512:]);fd.truncate(243597312*512)
            assert f.stat().st_blocks*512<100*1024**2
            disks.append(f)
        vm_env=dict(os.environ,LD_LIBRARY_PATH=str(q/'usr/lib/x86_64-linux-gnu'))
        cmd=[str(q/'usr/bin/qemu-system-arm'),'-L',str(q/'usr/share/qemu'),'-machine','vexpress-a9,accel=tcg,audiodev=audio0','-audiodev','none,id=audio0','-cpu','cortex-a9','-m','256','-smp','1','-nodefaults','-net','none','-display','none','-monitor','none','-serial','stdio','-no-reboot','-kernel',str(kernel),'-dtb',str(dtb),'-initrd',str(ramfs),'-append','console=ttyAMA0 rdinit=/init panic=-1']
        for i,f in enumerate(disks):cmd+=['-drive',f'if=none,id=vd{i},file={f},format=raw,readonly=on','-device',f'virtio-blk-device,drive=vd{i}']
        r=subprocess.run(cmd,env=vm_env,capture_output=True,text=True,timeout=150)
        assert r.returncode==0 and 'ATLAS SD LAYOUT VM PASS' in r.stdout and 'ATLAS SD LAYOUT VM FAIL' not in r.stdout,(r.returncode,r.stdout[-6000:],r.stderr[-2000:])
        for line in r.stdout.splitlines():
            if line.startswith(('PASS actual','ATLAS SD LAYOUT VM')):print(line)
        for i,f in enumerate(disks):
            expected=m if i<2 else bytes([1])+m[1:]
            with f.open('rb') as fd:assert fd.read(len(boot))==expected+boot[512:]
        print('PASS all three sparse regular-file MBR/boot prefixes unchanged')
if __name__=='__main__':main()
