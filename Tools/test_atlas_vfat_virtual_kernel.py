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
import stat
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
MODULES=('virtio_blk','nls_cp437','nls_ascii','nls_iso8859-1','nls_utf8','fat','vfat')
SOURCES=('intent','intent_replace','mount','exchange','recovery_digest','volume_receipt','device_scope','release')
def run(args,**kw):
    return subprocess.run([str(x) for x in args],check=True,**kw)
def cpio(path,init,kernel_modules):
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
    add('TRAILER!!!',0);path.write_bytes(out)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('qemu_root',type=Path);p.add_argument('fat_tools_root',type=Path)
    p.add_argument('--persistent-journal',action='store_true',help='two clean guest boots with a separate synthetic ext4 journal')
    p.add_argument('--kernel-release',default='6.12.117+deb13-cloud-amd64')
    a=p.parse_args();q=a.qemu_root.resolve();ft=a.fat_tools_root.resolve()
    kernel=q/'boot'/('vmlinuz-'+a.kernel_release)
    modules=q/'usr/lib/modules'/a.kernel_release
    tools=ROOT/'Software/tools'
    env=dict(os.environ,LD_LIBRARY_PATH=str(q/'usr/lib/x86_64-linux-gnu'))
    with tempfile.TemporaryDirectory(prefix='atlas-vfat-guest-') as td:
        d=Path(td);init=d/'init';ramfs=d/'initramfs.cpio';image=d/'test.img'
        if ',' in str(image): raise RuntimeError('QEMU drive path must not contain a comma')
        libs=shlex.split(subprocess.check_output(['pkg-config','--static','--libs','libcrypto'],text=True))
        run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-static','-pthread','-I',tools,ROOT/'Tools/atlas_vfat_virtual_kernel_fixture.c',*[tools/f'atlas_vfat_{x}.c' for x in SOURCES],*libs,'-o',init])
        host=subprocess.run([str(init)],capture_output=True,text=True,timeout=5)
        if host.returncode!=2 or 'Refusing to run outside' not in host.stderr:raise RuntimeError('host PID guard failed')
        cpio(ramfs,init,modules)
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
        journal_result=None
        if a.persistent_journal:
            journal=d/'journal.img'
            with journal.open('xb') as f:f.truncate(64*1024*1024)
            run([q/'usr/sbin/mkfs.ext4','-q','-F',journal],env=env)
            args+=['-drive',f'file={journal},if=virtio,format=raw,cache=writeback']
            pos=args.index('-append')+1
            base=args[pos];args[pos]=base+' atlas_journal=persist'
            boot(args)
            def records(tag):
                results={}
                for name in ('new','replace','big','exists'):
                    dest=d/(tag+'-'+name)
                    run([q/'usr/sbin/debugfs','-R',f'dump /{name}/INTENT.AVI {dest}',journal],env=env)
                    data=dest.read_bytes()
                    if len(data)!=184:raise RuntimeError('invalid persisted record size')
                    results[name]=data
                return results
            before=records('first')
            args[pos]=base+' atlas_journal=inspect'
            boot(args)
            after=records('second')
            if before!=after:raise RuntimeError('persisted intent was modified')
            run([q/'usr/sbin/e2fsck','-fn',journal],env=env)
            journal_result={'clean_boots':2,'unchanged_184_byte_records':4,'old_boot_receipt_rejected':2,'ext4_read_only_fsck_exit':0}
        else:boot(args)
        expected={'PC.TXT':bytes((i*29+7)&255 for i in range(4096)), 'BIG.BIN':bytes((i*5+11)&255 for i in range(4*1024*1024)), 'KEEP.TXT':b'preserved'}
        sums={}
        for name,value in expected.items():
            dest=d/('verify-'+name);run([mcopy,'-i',image,'::'+name,dest]);actual=dest.read_bytes()
            if actual!=value:raise RuntimeError('independent host comparison failed: '+name)
            sums[name]={'bytes':len(actual),'sha256':hashlib.sha256(actual).hexdigest()}
        run([fsck,'-n',image])
        print(json.dumps({'kernel':a.kernel_release,'virtualization':'QEMU TCG','guest_pass':True,'actual_mount_rejections':['read-only','unsafe exec'],'host_pid_guard':True,'independent_files':sums,'fsck_read_only_exit':0,'physical_media_tested':False,'journal_power_loss_tested':False,'persistent_journal':journal_result},indent=2,sort_keys=True))
if __name__=='__main__':main()
