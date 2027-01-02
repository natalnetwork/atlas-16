#!/usr/bin/env python3
"""Actual Cortex-A9 generic VM, two synthetic 128GB-class cards, no host/target devices."""
import argparse,errno,hashlib,lzma,os,stat,subprocess,tempfile
from pathlib import Path
from atlas_sd_data_partition_plan import plan
from test_atlas_internal_journal_system import REL,MODULE_PINS,LIB_PINS,sha
from test_atlas_sd_data_ext4_geometry import PINS as EXT4_PINS,FEATURES
ROOT=Path(__file__).resolve().parents[1]
def sparse_copy(src,dst,start,length,dst_offset):
    """Copy only extents within an explicitly bounded regular-file region."""
    with src.open('rb') as a,dst.open('r+b') as b:
        assert stat.S_ISREG(os.fstat(a.fileno()).st_mode) and stat.S_ISREG(os.fstat(b.fileno()).st_mode)
        assert start>=0 and length>0 and start+length<=os.fstat(a.fileno()).st_size
        assert dst_offset>=0 and dst_offset+length<=os.fstat(b.fileno()).st_size
        pos=start;end=start+length
        while pos<end:
            try:data=os.lseek(a.fileno(),pos,os.SEEK_DATA)
            except OSError as e:
                if e.errno==errno.ENXIO:break
                raise
            if data>=end:break
            hole=min(end,os.lseek(a.fileno(),data,os.SEEK_HOLE))
            assert data<hole
            while data<hole:
                chunk=os.pread(a.fileno(),min(1024*1024,hole-data),data)
                assert chunk and os.pwrite(b.fileno(),chunk,dst_offset+data-start)==len(chunk)
                data+=len(chunk)
            pos=hole
        b.flush();os.fsync(b.fileno())
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('boot',type=Path)
    for n in ('system','cross','openssl','ext4'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--scope-source',type=Path,default=ROOT/'Software/tools/atlas_sd_internal_journal.c');p.add_argument('--card',action='store_true');a=p.parse_args()
    q=a.system.resolve();cross=a.cross.resolve();ss=a.openssl.resolve();ext=a.ext4.resolve()
    kernel=q/'boot'/('vmlinuz-'+REL);dtb=q/'usr/lib'/('linux-image-'+REL)/'vexpress-v2p-ca9.dtb'
    assert sha(kernel)=='1a5b58e752f586291644154ac97cfab4b9aa8236721b68c7fc675d15f746a66d'
    assert sha(dtb)=='cb35d197143510bcdadf022f925c23735c4e453f4aa7a207cfbc2b6fb99cb24d'
    assert sha(q/'usr/bin/qemu-system-arm')=='0dfd6c04c472cf2e6478092caf090a963a6e9ae354ffe39cfc309966430c093e'
    assert sha(cross/'usr/bin/arm-linux-gnueabihf-gcc-14')=='c502a6d1d3e6105b02d1737dca36d4194984934fef5a19d298e1e06aee5da5a8'
    for n,h in EXT4_PINS.items():assert sha(ext/n)==h,n
    assert a.boot.is_file() and not a.boot.is_symlink()
    boot=a.boot.read_bytes();sectors=16*1024**3//512 if a.card else 243597312;m,layout=plan(boot,sectors,512);part=layout['partitions'][2]
    start=part['start_lba']*512;length=part['size_bytes'];total=sectors*512
    arm_lib=cross/'usr/arm-linux-gnueabihf/lib';ssl_lib=ss/'usr/lib/arm-linux-gnueabihf'
    env=dict(os.environ,PATH=str(cross/'usr/bin')+':'+os.environ['PATH'],LD_LIBRARY_PATH=str(cross/'usr/lib/x86_64-linux-gnu'))
    base=ROOT/'Software/tools'
    sources=[ROOT/'Tools/atlas_sd_internal_journal_system_fixture.c',ROOT/'Software/boot/atlas_sd_boot_receipt.c',a.scope_source.resolve(),*[base/n for n in ('atlas_sd_boot_card.c','atlas_sd_layout_live.c','atlas_sd_layout.c','atlas_vfat_device_scope.c','atlas_internal_journal_scope.c','atlas_vfat_retained_status.c','atlas_vfat_intent.c','atlas_file_mount_witness.c','atlas_vfat_mount.c','atlas_vfat_exchange.c','atlas_vfat_release.c')]]
    with tempfile.TemporaryDirectory(prefix='atlas-sd-internal-vm-') as td:
        d=Path(td);init=d/'init';ramfs=d/'initramfs.cpio';vol=d/'p3.img'
        subprocess.run([str(cross/'usr/bin/arm-linux-gnueabihf-gcc-14'),'-std=c11','-O2','-Wall','-Wextra','-Werror','-I'+str(base),'-I'+str(ROOT/'Software/boot'),'-mcpu=cortex-a9','-mfpu=vfpv3-d16','-mfloat-abi=hard','-D_FILE_OFFSET_BITS=64','-D_TIME_BITS=64','-DATLAS_CARD_FIXTURE='+str(int(a.card)),'--sysroot='+str(cross),'-I'+str(ss/'usr/include'),'-I'+str(ss/'usr/include/arm-linux-gnueabihf'),'-L'+str(ssl_lib),'-Wl,-rpath-link,'+str(ssl_lib),*map(str,sources),'-lcrypto','-o',str(init)],env=env,check=True)
        cpio=bytearray();ino=0
        def add(name,mode,data=b'',major=0,minor=0):
            nonlocal ino
            ino+=1;nb=name.encode()+b'\0';fields=(ino,mode,0,0,1,0,len(data),0,0,major,minor,len(nb),0)
            cpio.extend(b'070701'+''.join(f'{v:08x}' for v in fields).encode()+nb);cpio.extend(b'\0'*(-len(cpio)%4));cpio.extend(data);cpio.extend(b'\0'*(-len(cpio)%4))
        for n in ('dev','proc','sys','run','lib','modules'):add(n,stat.S_IFDIR|0o755)
        add('dev/console',stat.S_IFCHR|0o600,major=5,minor=1);add('init',stat.S_IFREG|0o755,init.read_bytes())
        mods=q/'usr/lib/modules'/REL
        pins=dict(MODULE_PINS,armmmci='abe4a4f892116c97bdcb94b678cfdcce89076197781143f29f271cd86d27de36')
        for n in ('virtio_mmio','virtio_blk','crc16','crc32c_generic','mbcache','jbd2','ext4')+(('armmmci',) if a.card else ()):
            paths=list(mods.rglob(n+'.ko.xz'));assert len(paths)==1 and sha(paths[0])==pins[n];add('modules/'+n+'.ko',stat.S_IFREG|0o644,lzma.decompress(paths[0].read_bytes()))
        for n,folder in [('ld-linux-armhf.so.3',arm_lib),('libc.so.6',arm_lib),('libgcc_s.so.1',arm_lib),('libcrypto.so.3',ssl_lib),('libz.so.1',ssl_lib),('libzstd.so.1',ssl_lib)]:
            assert sha(folder/n)==LIB_PINS[n],n;add('lib/'+n,stat.S_IFREG|0o755,(folder/n).read_bytes())
        add('TRAILER!!!',0);ramfs.write_bytes(cpio)
        with vol.open('xb') as f:f.truncate(length)
        ext_env={'PATH':'/usr/bin:/bin','LC_ALL':'C','HOME':str(d),'LD_LIBRARY_PATH':str(ext/'usr/lib/x86_64-linux-gnu'),'MKE2FS_CONFIG':str(ext/'etc/mke2fs.conf')}
        def ext_run(n,*args):
            return subprocess.run([str(ext/'usr/sbin'/n),*map(str,args)],env=ext_env,capture_output=True,text=True,check=True,timeout=120)
        ext_run('mke2fs','-q','-F','-t','ext4','-b','4096','-i','65536','-m','1','-O','none,'+FEATURES,'-E','lazy_itable_init=0,lazy_journal_init=0,root_owner=0:0','-U','11111111-2222-4333-8444-555555555555','-L','ATLASINT',vol)
        dirs=('/atlas16','/atlas16/journal','/atlas16/journal/vfat-intent','/atlas16/files')
        script=d/'cmd';script.write_text('\n'.join([*(f'mkdir {n}' for n in dirs),*(f'set_inode_field {n} mode 040700' for n in ('/',*dirs))])+'\n')
        ext_run('debugfs','-w','-f',script,vol);ext_run('e2fsck','-fn',vol)
        assert vol.stat().st_blocks*512<256*1024**2
        disks=[]
        for i in range(2):
            f=d/f'card{i}.img'
            with f.open('xb') as fd:fd.write(m);fd.write(boot[512:]);fd.truncate(total)
            sparse_copy(vol,f,0,length,start);assert f.stat().st_blocks*512<384*1024**2;disks.append(f)
        vm_env=dict(os.environ,LD_LIBRARY_PATH=str(q/'usr/lib/x86_64-linux-gnu'))
        cmd=[str(q/'usr/bin/qemu-system-arm'),'-L',str(q/'usr/share/qemu'),'-machine','vexpress-a9,accel=tcg,audiodev=audio0','-audiodev','none,id=audio0','-cpu','cortex-a9','-m','256','-smp','1','-nodefaults','-net','none','-display','none','-monitor','none','-serial','stdio','-no-reboot','-kernel',str(kernel),'-dtb',str(dtb),'-initrd',str(ramfs),'-append','console=ttyAMA0 rdinit=/init panic=-1']
        if a.card:
            cmd+=['-drive',f'if=sd,file={disks[0]},format=raw,cache=writeback','-drive',f'if=none,id=vd0,file={disks[1]},format=raw,cache=writeback','-device','virtio-blk-device,drive=vd0']
        else:
            for i,f in enumerate(disks):cmd+=['-drive',f'if=none,id=vd{i},file={f},format=raw,cache=writeback','-device',f'virtio-blk-device,drive=vd{i}']
        r=subprocess.run(cmd,env=vm_env,capture_output=True,text=True,timeout=150)
        assert r.returncode==0 and 'ATLAS SD INTERNAL VM PASS' in r.stdout and 'ATLAS SD INTERNAL VM FAIL' not in r.stdout,(r.returncode,r.stdout[-6000:],r.stderr[-2000:])
        for line in r.stdout.splitlines():
            if line.startswith(('PASS actual','ATLAS SD INTERNAL VM')):print(line)
        retained=[]
        for i,f in enumerate(disks):
            with f.open('rb') as fd:
                assert fd.read(len(boot))==m+boot[512:]
                try:assert os.lseek(fd.fileno(),start+length,os.SEEK_DATA)>=total
                except OSError as e:assert e.errno==errno.ENXIO
            partfile=d/f'readback{i}.img'
            with partfile.open('xb') as fd:fd.truncate(length)
            sparse_copy(f,partfile,start,length,0);ext_run('e2fsck','-fn',partfile)
            pth='/atlas16/journal/vfat-intent/INTENT.AVI';stat_result=ext_run('debugfs','-R',f'stat {pth}',partfile)
            if 'File not found' in stat_result.stderr:continue
            record=d/f'readback{i}.avi';ext_run('debugfs','-R',f'dump {pth} {record}',partfile)
            b=record.read_bytes();assert len(b)==184 and b[:8]==b'ATVFI2\0\0' and b[56:62]==b'PC.TXT' and b[152:]==hashlib.sha256(b[:152]).digest()
            retained.append(hashlib.sha256(b).hexdigest())
        assert len(retained)==1,retained
        print('PASS exact both boot prefixes restored/unchanged, both p3 ext4 clean, exactly one retained journal record',retained[0])
        print('No physical device, boot origin proof, guest authority or p4 access.')
if __name__=='__main__':main()
