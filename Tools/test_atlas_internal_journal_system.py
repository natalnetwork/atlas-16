#!/usr/bin/env python3
"""Actual generic ARM VM and temporary raw ext4 volume; no real media or target boot."""
import argparse,hashlib,lzma,os,stat,subprocess,tempfile
from pathlib import Path
from test_atlas_sd_data_ext4_geometry import PINS as EXT4_PINS
ROOT=Path(__file__).resolve().parents[1]
REL='6.12.117+deb13-armmp'
MODULE_PINS={
'virtio_mmio':'e0805402ae209530fc422da1850bddd63c65c340daab88c463e424d48c5492e9',
'virtio_blk':'cb98960a33b78faafbc19579baca32f5850d9fb81bd776a811b65d16e361a7a6',
'crc16':'6a8be44b8da7ff1bda2fd8f79106447545f4b8cfb081a42c42f419c9e59ae708',
'crc32c_generic':'eb5793b648ff386f282b1a697bde686a81ddf1f13d7be40aae84d8a91bc969fa',
'jbd2':'666898e3fe386c6b5e69da9dcf0e7d984a1b5672a3986b16c3f8653994435c49',
'mbcache':'6fc4283e1c0d93d10ee247660fd9f987cd80a9a97128b88806342025f42a95af',
'ext4':'42c7f5173572bea569c3770a303055315435fb8c4d132ce04659a13db9f0556b'}
LIB_PINS={
'ld-linux-armhf.so.3':'ca2b396825098cf0997921b8f8e89529b662b4814e5619c95c689c93e35b7fa9',
'libc.so.6':'2f6370faf28af181c727b3817c475888ed108714e57c0076f71081fe3de13e34',
'libgcc_s.so.1':'d7d3332ee15c128d35cc6a1c6dba2c9edced3acce756f0b2ee0465f146bce3fd',
'libcrypto.so.3':'8733b9b09d265a82ef529b14015d451309efbc53cc56b0c2fe943d47b41c442d',
'libz.so.1':'3be252240c726af7af9a54e385e660c6302e0d31610231340fa0da118efa252b',
'libzstd.so.1':'59b0710544dab42c5b21852747720dfcbedca5ccb9e4fb5b7c68f0f2e432e140'}

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('system','cross','openssl','ext4'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--scope-source',type=Path,default=ROOT/'Software/tools/atlas_internal_journal_scope.c');a=p.parse_args();q=a.system.resolve();cross=a.cross.resolve();ss=a.openssl.resolve();ext=a.ext4.resolve()
    kernel=q/'boot'/('vmlinuz-'+REL);dtb=q/'usr/lib'/('linux-image-'+REL)/'vexpress-v2p-ca9.dtb'
    assert sha(kernel)=='1a5b58e752f586291644154ac97cfab4b9aa8236721b68c7fc675d15f746a66d'
    assert sha(dtb)=='cb35d197143510bcdadf022f925c23735c4e453f4aa7a207cfbc2b6fb99cb24d'
    assert sha(q/'usr/bin/qemu-system-arm')=='0dfd6c04c472cf2e6478092caf090a963a6e9ae354ffe39cfc309966430c093e'
    for n,h in EXT4_PINS.items():assert sha(ext/n)==h,n
    arm_lib=cross/'usr/arm-linux-gnueabihf/lib';ssl_lib=ss/'usr/lib/arm-linux-gnueabihf'
    env=dict(os.environ,PATH=str(cross/'usr/bin')+':'+os.environ['PATH'],LD_LIBRARY_PATH=str(cross/'usr/lib/x86_64-linux-gnu'))
    base=ROOT/'Software/tools'
    files=[ROOT/'Tools/atlas_internal_journal_system_fixture.c',a.scope_source.resolve(),*[base/n for n in ('atlas_vfat_retained_status.c','atlas_vfat_intent.c','atlas_file_mount_witness.c','atlas_vfat_mount.c','atlas_vfat_exchange.c','atlas_vfat_release.c')]]
    with tempfile.TemporaryDirectory(prefix='atlas-internal-vm-') as td:
        d=Path(td);init=d/'init';ramfs=d/'initramfs.cpio';image=d/'internal.img'
        subprocess.run([str(cross/'usr/bin/arm-linux-gnueabihf-gcc-14'),'-std=c11','-O2','-Wall','-Wextra','-Werror','-I'+str(base),'-mcpu=cortex-a9','-mfpu=vfpv3-d16','-mfloat-abi=hard','-D_FILE_OFFSET_BITS=64','-D_TIME_BITS=64','--sysroot='+str(cross),'-I'+str(ss/'usr/include'),'-I'+str(ss/'usr/include/arm-linux-gnueabihf'),'-L'+str(ssl_lib),'-Wl,-rpath-link,'+str(ssl_lib),*map(str,files),'-lcrypto','-o',str(init)],env=env,check=True)
        cpio=bytearray();ino=0
        def add(name,mode,data=b'',major=0,minor=0):
            nonlocal ino
            ino+=1;nb=name.encode()+b'\0';fields=(ino,mode,0,0,1,0,len(data),0,0,major,minor,len(nb),0)
            cpio.extend(b'070701'+''.join(f'{v:08x}' for v in fields).encode()+nb);cpio.extend(b'\0'*(-len(cpio)%4));cpio.extend(data);cpio.extend(b'\0'*(-len(cpio)%4))
        for n in ('dev','proc','sys','run','lib','modules'):add(n,stat.S_IFDIR|0o755)
        add('dev/console',stat.S_IFCHR|0o600,major=5,minor=1)
        add('init',stat.S_IFREG|0o755,init.read_bytes())
        mods=q/'usr/lib/modules'/REL
        for n in ('virtio_mmio','virtio_blk','crc16','crc32c_generic','mbcache','jbd2','ext4'):
            paths=list(mods.rglob(n+'.ko.xz'));assert len(paths)==1 and sha(paths[0])==MODULE_PINS[n];add('modules/'+n+'.ko',stat.S_IFREG|0o644,lzma.decompress(paths[0].read_bytes()))
        for n,folder in [('ld-linux-armhf.so.3',arm_lib),('libc.so.6',arm_lib),('libgcc_s.so.1',arm_lib),('libcrypto.so.3',ssl_lib),('libz.so.1',ssl_lib),('libzstd.so.1',ssl_lib)]:
            assert sha(folder/n)==LIB_PINS[n],n
            add('lib/'+n,stat.S_IFREG|0o755,(folder/n).read_bytes())
        add('TRAILER!!!',0);ramfs.write_bytes(cpio)
        with image.open('xb') as f:f.truncate(128*1024*1024)
        ext_env={'PATH':'/usr/bin:/bin','LC_ALL':'C','HOME':str(d),'LD_LIBRARY_PATH':str(ext/'usr/lib/x86_64-linux-gnu'),'MKE2FS_CONFIG':str(ext/'etc/mke2fs.conf')}
        subprocess.run([str(ext/'usr/sbin/mke2fs'),'-q','-F','-t','ext4','-b','4096','-O','none,has_journal,extent,filetype,dir_index,ext_attr,sparse_super,large_file,huge_file,dir_nlink,extra_isize,metadata_csum,64bit,flex_bg','-E','lazy_itable_init=0,lazy_journal_init=0,root_owner=0:0',str(image)],check=True,env=ext_env)
        vm_env=dict(os.environ,LD_LIBRARY_PATH=str(q/'usr/lib/x86_64-linux-gnu'))
        cmd=[str(q/'usr/bin/qemu-system-arm'),'-L',str(q/'usr/share/qemu'),'-machine','vexpress-a9,accel=tcg,audiodev=audio0','-audiodev','none,id=audio0','-cpu','cortex-a9','-m','256','-smp','1','-nodefaults','-net','none','-display','none','-monitor','none','-serial','stdio','-no-reboot','-kernel',str(kernel),'-dtb',str(dtb),'-initrd',str(ramfs),'-append','console=ttyAMA0 rdinit=/init panic=-1','-drive',f'if=none,id=vd0,file={image},format=raw,cache=writeback','-device','virtio-blk-device,drive=vd0']
        r=subprocess.run(cmd,env=vm_env,capture_output=True,text=True,timeout=150)
        assert r.returncode==0 and 'ATLAS INTERNAL VM PASS' in r.stdout and 'ATLAS INTERNAL VM FAIL' not in r.stdout,(r.returncode,r.stdout[-6000:],r.stderr[-2000:])
        for line in r.stdout.splitlines():
            if line.startswith(('PASS actual','ATLAS INTERNAL VM')):print(line)
        check=subprocess.run([str(ext/'usr/sbin/e2fsck'),'-fn',str(image)],env=ext_env,capture_output=True,text=True,check=True,timeout=60)
        record=d/'readback.avi';cmd=['debugfs','-R',f'dump /atlas16/journal/vfat-intent/INTENT.AVI {record}',str(image)]
        subprocess.run([str(ext/'usr/sbin'/cmd[0]),*cmd[1:]],env=ext_env,capture_output=True,text=True,check=True,timeout=30)
        b=record.read_bytes();assert len(b)==184 and b[:8]==b'ATVFI2\0\0' and b[56:62]==b'PC.TXT' and b[152:]==hashlib.sha256(b[:152]).digest()
        print('PASS volume closed clean, independent retained record SHA256',hashlib.sha256(b).hexdigest())
        print('Generic virtual ARM system only. No target SoCFPGA or physical-media admission.')
if __name__=='__main__':main()
