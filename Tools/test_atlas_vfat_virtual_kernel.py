#!/usr/bin/env python3
"""Exercise real Linux VFAT via isolated QEMU TCG, never host mounts/devices.

Supply a trusted, extracted QEMU/debian kernel tree and dosfstools/mtools.
No downloads, root access, network, or external image/device arguments.
"""
import argparse
import hashlib
import json
import lzma
import os
from pathlib import Path
import shlex
import selectors
import time
import stat
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
MODULES=('virtio_blk','nls_cp437','nls_ascii','nls_iso8859-1','nls_utf8','fat','vfat')
SOURCES=('intent','intent_replace','mount','exchange','recovery_digest','volume_receipt','device_scope','release','clean_header','preflight','offline_runner','offline_result','attach_target')
def run(args,**kw):
    return subprocess.run([str(x) for x in args],check=True,**kw)
def cpio(path,init,kernel_modules,checker=None,probe=None):
    out=bytearray(); ino=0
    def add(name,mode,data=b'',major=0,minor=0):
        nonlocal ino
        ino+=1; nb=name.encode()+b'\0'
        fields=(ino,mode,0,0,1,0,len(data),0,0,major,minor,len(nb),0)
        out.extend(b'070701'+''.join(f'{x:08x}' for x in fields).encode()+nb)
        out.extend(b'\0'*(-len(out)%4));out.extend(data);out.extend(b'\0'*(-len(out)%4))
    for d in ('dev','proc','sys','volume','journal','modules'): add(d,stat.S_IFDIR|0o755)
    add('dev/console',stat.S_IFCHR|0o600,major=5,minor=1)
    add('init',stat.S_IFREG|0o755,init.read_bytes())
    for name in MODULES:
        files=list(kernel_modules.rglob(name+'.ko.xz'))
        if len(files)!=1: raise RuntimeError(f'missing/ambiguous kernel module {name}')
        add('modules/'+name+'.ko',stat.S_IFREG|0o644,lzma.decompress(files[0].read_bytes()))
    if checker:
        for directory in ('checker','lib','lib64','lib/x86_64-linux-gnu','usr','usr/lib','usr/lib/x86_64-linux-gnu','usr/lib/x86_64-linux-gnu/gconv'):add(directory,stat.S_IFDIR|0o755)
        add('checker/fsck.fat',stat.S_IFREG|0o755,checker.read_bytes())
        if probe:
            for name,exe in probe.items():
                binary=exe.read_bytes();base='checker/'+name
                add(base,stat.S_IFREG|0o755,binary)
                add(base+'.sha',stat.S_IFREG|0o600,hashlib.sha256(binary).digest())
        add('lib64/ld-linux-x86-64.so.2',stat.S_IFREG|0o755,Path('/lib64/ld-linux-x86-64.so.2').read_bytes())
        add('lib/x86_64-linux-gnu/libc.so.6',stat.S_IFREG|0o755,Path('/lib/x86_64-linux-gnu/libc.so.6').read_bytes())
        for name in ('IBM850.so','gconv-modules','gconv-modules.cache'):
            gpath='usr/lib/x86_64-linux-gnu/gconv/'+name
            add(gpath,stat.S_IFREG|0o644,Path('/'+gpath).read_bytes())
    add('TRAILER!!!',0);path.write_bytes(out)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('qemu_root',type=Path);p.add_argument('fat_tools_root',type=Path)
    p.add_argument('--offline-check',action='store_true');p.add_argument('--offline-corrupt',action='store_true');p.add_argument('--offline-sandbox',action='store_true')
    p.add_argument('--preflight-cut',action='store_true',help='after virtual cut, deny dirty FAT before any second mount')
    p.add_argument('--virtual-cut',action='store_true',help='terminate the spawned QEMU after verified writes, then restart; implies persistent journal')
    p.add_argument('--persistent-journal',action='store_true',help='two clean guest boots with a separate synthetic ext4 journal')
    p.add_argument('--kernel-release',default='6.12.117+deb13-cloud-amd64')
    a=p.parse_args();
    if sum((a.offline_check,a.offline_corrupt,a.offline_sandbox))>1 or ((a.offline_check or a.offline_corrupt or a.offline_sandbox) and (a.virtual_cut or a.preflight_cut or a.persistent_journal)):p.error('one offline check mode only')
    a.virtual_cut=a.virtual_cut or a.preflight_cut;q=a.qemu_root.resolve();ft=a.fat_tools_root.resolve()
    kernel=q/'boot'/('vmlinuz-'+a.kernel_release)
    modules=q/'usr/lib/modules'/a.kernel_release
    tools=ROOT/'Software/tools'
    env=dict(os.environ,LD_LIBRARY_PATH=str(q/'usr/lib/x86_64-linux-gnu'))
    with tempfile.TemporaryDirectory(prefix='atlas-vfat-guest-') as td:
        d=Path(td);init=d/'init';ramfs=d/'initramfs.cpio';image=d/'test.img'
        if ',' in str(image): raise RuntimeError('QEMU drive path must not contain a comma')
        libs=shlex.split(subprocess.check_output(['pkg-config','--static','--libs','libcrypto'],text=True))
        run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-static','-pthread','-DATLAS_VFAT_ENABLE_STAGED_CANDIDATE','-I',tools,ROOT/'Tools/atlas_vfat_virtual_kernel_fixture.c',*[tools/f'atlas_vfat_{x}.c' for x in SOURCES],*libs,'-o',init])
        host=subprocess.run([str(init)],capture_output=True,text=True,timeout=5)
        if host.returncode!=2 or 'Refusing to run outside' not in host.stderr:raise RuntimeError('host PID guard failed')
        probe=None
        if a.offline_sandbox:
            probe={}
            for name,macro in (('test-probe',None),('test-timeout','ATLAS_PROBE_TIMEOUT'),('test-overflow','ATLAS_PROBE_OVERFLOW')):
                exe=d/name
                run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-static',*(['-D'+macro] if macro else []),ROOT/'Tools/atlas_vfat_offline_sandbox_probe.c','-o',exe])
                probe[name]=exe
        cpio(ramfs,init,modules,(ft/'usr/sbin/fsck.fat') if a.offline_check or a.offline_corrupt or a.offline_sandbox else None,probe)
        with image.open('xb') as f:f.truncate(64*1024*1024)
        mkfs=ft/'usr/sbin/mkfs.fat';fsck=ft/'usr/sbin/fsck.fat';mcopy=ft/'usr/bin/mcopy'
        run([mkfs,'-F','32','-s','1','-f','2',image])
        keep=d/'keep.txt';keep.write_bytes(b'preserved');run([mcopy,'-i',image,keep,'::KEEP.TXT'])
        args=[q/'usr/bin/qemu-system-x86_64','-L',q/'usr/share/qemu','-bios',q/'usr/share/seabios/bios-256k.bin','-machine','pc,accel=tcg','-m','256','-smp','1','-nodefaults','-net','none','-display','none','-monitor','none','-serial','stdio','-no-reboot','-kernel',kernel,'-initrd',ramfs,'-append','console=ttyS0 rdinit=/init panic=-1','-drive',f'file={image},if=virtio,format=raw,cache=writeback']
        def boot(command):
            vm=run(command,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120)
            lines=[l for l in vm.stdout.splitlines() if l.startswith(('GUEST ','ATLAS VFAT','FAIL '))]
            print('\n'.join(lines),flush=True)
            if 'ATLAS VFAT VIRTUAL KERNEL PASS' not in lines or 'ATLAS VFAT VIRTUAL KERNEL FAIL' in lines:
                raise RuntimeError('guest failed:\n'+'\n'.join(vm.stdout.splitlines()[-30:]))
            return lines
        journal_result=None
        if a.offline_check or a.offline_corrupt or a.offline_sandbox:
            if a.offline_corrupt:
                import struct
                with image.open('r+b') as f:
                    bootsec=f.read(512);reserved=struct.unpack_from('<H',bootsec,14)[0];fatsz=struct.unpack_from('<I',bootsec,36)[0];root=struct.unpack_from('<I',bootsec,44)[0];spc=bootsec[13]
                    assert spc==1 and root==2
                    f.seek((reserved+2*fatsz)*512);directory=f.read(512)
                    entry=next(directory[i:i+32] for i in range(0,512,32) if directory[i:i+11]==b'KEEP    TXT')
                    cluster=(struct.unpack_from('<H',entry,20)[0]<<16)|struct.unpack_from('<H',entry,26)[0];assert cluster>2
                    for fat in range(2):
                        f.seek((reserved+fat*fatsz)*512+4*cluster);f.write(b'\0'*4)
            before=hashlib.sha256(image.read_bytes()).digest()
            args[args.index('-append')+1]+=(' atlas_journal=offline_corrupt' if a.offline_corrupt else ' atlas_journal=offline_sandbox' if a.offline_sandbox else ' atlas_journal=offline_clean')
            lines=boot(args)
            expected='GUEST clear headers but corrupt FAT refused; no FAT mount' if a.offline_corrupt else 'GUEST sandbox forbidden syscalls refused; no FAT mount' if a.offline_sandbox else 'GUEST offline clean check PASS; no FAT mount'
            if expected not in lines or any('actual vfat admission' in l for l in lines):raise RuntimeError('offline scope did not produce expected result')
            if hashlib.sha256(image.read_bytes()).digest()!=before:raise RuntimeError('offline check wrote image')
            result=subprocess.run([str(fsck),'-n',str(image)],capture_output=True,text=True)
            print(result.stdout+result.stderr,flush=True)
            if (result.returncode!=0)!=a.offline_corrupt:raise RuntimeError('independent host checker disagrees')
            print(json.dumps({'actual_offline_check':not a.offline_sandbox,'sandbox_probe':a.offline_sandbox,'corrupt_header_clear_refused':a.offline_corrupt,'whole_image_unchanged':hashlib.sha256(image.read_bytes()).digest()==before,'independent_fsck_exit':result.returncode,'physical_media_tested':False,'writable_media_release':False},indent=2))
            return
        if a.persistent_journal or a.virtual_cut:
            journal=d/'journal.img'
            with journal.open('xb') as f:f.truncate(64*1024*1024)
            run([q/'usr/sbin/mkfs.ext4','-q','-F',journal],env=env)
            args+=['-drive',f'file={journal},if=virtio,format=raw,cache=writeback']
            pos=args.index('-append')+1
            base=args[pos];args[pos]=base+(' atlas_journal=cut' if a.virtual_cut else ' atlas_journal=persist')
            if a.virtual_cut:
                marker=b'GUEST VIRTUAL CUT READY'
                with subprocess.Popen([str(x) for x in args],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT) as vm:
                    captured=bytearray();deadline=time.monotonic()+120
                    try:
                        with selectors.DefaultSelector() as sel:
                            sel.register(vm.stdout,selectors.EVENT_READ)
                            while marker not in captured:
                                remain=deadline-time.monotonic()
                                if remain<=0 or not sel.select(remain):raise RuntimeError('cut marker timeout')
                                block=os.read(vm.stdout.fileno(),65536)
                                if not block:raise RuntimeError('guest quit before cut marker:\n'+captured[-3000:].decode(errors='replace'))
                                captured.extend(block)
                                if len(captured)>4*1024*1024:raise RuntimeError('excessive guest output')
                        for proof in (b'GUEST exclusive unmounted scope code=0',b'GUEST pre-mount header code=0',b'GUEST competing exclusive block open refused',b'GUEST replaced same-device node fenced; symlink refused',b'GUEST mounted block device preflight refused'):
                            if proof not in captured:raise RuntimeError('missing first boot proof: '+proof.decode())
                        print('GUEST VIRTUAL CUT READY; terminating only spawned virtual machine',flush=True)
                        vm.kill();vm.wait(timeout=10)
                        if vm.returncode!=-9:raise RuntimeError('virtual cut not observed')
                    finally:
                        if vm.poll() is None:vm.kill();vm.wait(timeout=10)
            else:boot(args)
            def records(tag):
                results={}
                for name in ('new','replace','big','exists'):
                    dest=d/(tag+'-'+name)
                    run([q/'usr/sbin/debugfs','-R',f'dump /{name}/INTENT.AVI {dest}',journal],env=env)
                    data=dest.read_bytes()
                    if len(data)!=184:raise RuntimeError('invalid persisted record size')
                    results[name]=data
                return results
            before=None if a.virtual_cut else records('first')
            fat_before_reboot=hashlib.sha256(image.read_bytes()).digest() if a.preflight_cut else None
            args[pos]=base+(' atlas_journal=inspect_preflight' if a.preflight_cut else ' atlas_journal=inspect')
            lines=boot(args)
            if a.preflight_cut:
                if 'GUEST pre-mount dirty FAT refused; no FAT mount' not in lines or any('actual vfat admission' in l for l in lines):raise RuntimeError('dirty volume was not refused before mount')
                if hashlib.sha256(image.read_bytes()).digest()!=fat_before_reboot:raise RuntimeError('preflight refusal changed raw FAT image')
            after=records('second')
            if before is not None and before!=after:raise RuntimeError('persisted intent was modified')
            for name,data in after.items():
                expected_magic=b'ATVFI1' if name=='replace' else b'ATVFI2'
                if not data.startswith(expected_magic):raise RuntimeError('invalid persisted record profile')
            run([q/'usr/sbin/e2fsck','-fn',journal],env=env)
            journal_result={'clean_boots':1 if a.virtual_cut else 2,'unchanged_184_byte_records':0 if a.virtual_cut else 4,'retained_184_byte_records':4,'old_boot_receipt_rejected':0 if a.preflight_cut else 2,'ext4_read_only_fsck_exit':0,'virtual_process_cut':a.virtual_cut,'pre_mount_refusal':a.preflight_cut,'exclusive_scope_proven':True,'competing_exclusive_open_refused':True,'replaced_node_fenced':True,'mounted_device_refused':True}
        else:boot(args)
        expected={'PC.TXT':bytes((i*29+7)&255 for i in range(4096)), 'BIG.BIN':bytes((i*5+11)&255 for i in range(4*1024*1024)), 'KEEP.TXT':b'preserved'}
        sums={}
        for name,value in expected.items():
            dest=d/('verify-'+name);run([mcopy,'-i',image,'::'+name,dest]);actual=dest.read_bytes()
            if actual!=value:raise RuntimeError('independent host comparison failed: '+name)
            sums[name]={'bytes':len(actual),'sha256':hashlib.sha256(actual).hexdigest()}
        image_before=hashlib.sha256(image.read_bytes()).digest()
        check=subprocess.run([str(fsck),'-n',str(image)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=30)
        print(check.stdout,flush=True)
        if hashlib.sha256(image.read_bytes()).digest()!=image_before:raise RuntimeError('read-only filesystem check changed image')
        dirty=False
        if a.virtual_cut and check.returncode==1:
            # This observed kernel/FAT pair retains a dirty flag after
            # interrupted VM. Report as an unresolved admission blocker,
            # never repair automatically or label the medium clean.
            dirty=('Dirty bit is set.' in check.stdout and '65:01/00' in check.stdout and 'Leaving filesystem unchanged.' in check.stdout)
        if check.returncode!=0 and not dirty:raise RuntimeError('unexpected FAT filesystem check result')
        print(json.dumps({'kernel':a.kernel_release,'virtualization':'QEMU TCG','guest_pass':True,'actual_mount_rejections':[] if a.virtual_cut else ['read-only','unsafe exec'],'host_pid_guard':True,'independent_files':sums,'fsck_read_only_exit':check.returncode,'fat_dirty_after_virtual_cut':dirty,'writable_media_release':False,'physical_media_tested':False,'journal_power_loss_tested':False,'persistent_journal':journal_result},indent=2,sort_keys=True))
if __name__=='__main__':main()
