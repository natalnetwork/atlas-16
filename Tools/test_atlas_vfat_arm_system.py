#!/usr/bin/env python3
"""Actual emulated ARMv7 Cortex-A9 Linux block/namespace/seccomp test.
Generic Debian armmp kernel, not Atlas SoCFPGA kernel or physical media.
Only owned temporary raw files, no host mounts, no virtual network."""
import argparse
import hashlib
import json
import lzma
import os
from pathlib import Path
import stat
import selectors
import time
import struct
import subprocess
import tempfile
from test_atlas_vfat_virtual_kernel import SOURCES,run

ROOT=Path(__file__).resolve().parents[1]
MODULES=('virtio_mmio','virtio_blk','nls_cp437','nls_ascii','nls_iso8859-1','nls_utf8','fat','vfat')
PERSISTENT_MODULES={
 'crc32c_generic':'eb5793b648ff386f282b1a697bde686a81ddf1f13d7be40aae84d8a91bc969fa',
 'ext4':'42c7f5173572bea569c3770a303055315435fb8c4d132ce04659a13db9f0556b',
 'jbd2':'666898e3fe386c6b5e69da9dcf0e7d984a1b5672a3986b16c3f8653994435c49',
 'mbcache':'6fc4283e1c0d93d10ee247660fd9f987cd80a9a97128b88806342025f42a95af',
 'crc16':'6a8be44b8da7ff1bda2fd8f79106447545f4b8cfb081a42c42f419c9e59ae708'}
def hashfile(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def cpio(dest,init,modules,checker_root,cross,probes,fragment=None,import_fixture=None,persistent=False):
    out=bytearray();ino=0
    def add(name,mode,data=b'',major=0,minor=0):
        nonlocal ino
        ino+=1;nb=name.encode()+b'\0'
        fields=(ino,mode,0,0,1,0,len(data),0,0,major,minor,len(nb),0)
        out.extend(b'070701'+''.join(f'{x:08x}' for x in fields).encode()+nb);out.extend(b'\0'*(-len(out)%4))
        out.extend(data);out.extend(b'\0'*(-len(out)%4))
    for directory in ('dev','proc','sys','volume','journal','modules','checker','lib','lib/arm-linux-gnueabihf','usr','usr/lib','usr/lib/arm-linux-gnueabihf','usr/lib/arm-linux-gnueabihf/gconv'):
        add(directory,stat.S_IFDIR|0o755)
    add('dev/console',stat.S_IFCHR|0o600,major=5,minor=1)
    add('init',stat.S_IFREG|0o755,init.read_bytes())
    for name in MODULES+(('virtio-rng',) if import_fixture else ())+(tuple(PERSISTENT_MODULES) if persistent else ()):
        files=list(modules.rglob(name+'.ko.xz'));assert len(files)==1,name
        if name=='virtio-rng':assert hashfile(files[0])=='5a7501744048fa7c272f6d3991a362b60dc2c7a56a89640d797f75cd075c0cde'
        if name in PERSISTENT_MODULES:assert hashfile(files[0])==PERSISTENT_MODULES[name]
        add('modules/'+name+'.ko',stat.S_IFREG|0o644,lzma.decompress(files[0].read_bytes()))
    lib=checker_root/'usr/lib/arm-linux-gnueabihf'
    add('lib/ld-linux-armhf.so.3',stat.S_IFREG|0o755,(lib/'ld-linux-armhf.so.3').read_bytes())
    for name in ('libc.so.6','libgcc_s.so.1'):
        add('lib/arm-linux-gnueabihf/'+name,stat.S_IFREG|0o755,(lib/name).read_bytes())
    for name in ('libcrypto.so.3','libz.so.1','libzstd.so.1'):
        add('lib/arm-linux-gnueabihf/'+name,stat.S_IFREG|0o755,(cross/'usr/lib/arm-linux-gnueabihf'/name).read_bytes())
    for name in ('IBM850.so','gconv-modules','gconv-modules.cache'):
        add('usr/lib/arm-linux-gnueabihf/gconv/'+name,stat.S_IFREG|0o644,(lib/'gconv'/name).read_bytes())
    add('checker/fsck.fat',stat.S_IFREG|0o755,(checker_root/'usr/sbin/fsck.fat').read_bytes())
    for name,exe in probes.items():
        binary=exe.read_bytes();base='checker/'+name
        add(base,stat.S_IFREG|0o755,binary);add(base+'.sha',stat.S_IFREG|0o600,hashlib.sha256(binary).digest())
    if fragment:
        report=json.loads((fragment.parent/'fragment.json').read_text())
        for name,info in report['files'].items():
            f=fragment/name
            assert f.is_file() and not f.is_symlink() and hashfile(f)==info['sha256']
        for directory in ('libexec','libexec/atlas'):add(directory,stat.S_IFDIR|0o755)
        for name in ('libexec/atlas/fsck.fat','libexec/atlas/media-preflight'):
            add(name,stat.S_IFREG|0o555,(fragment/name).read_bytes())
        # Manually packed runtime must be exactly the packaged one.
        for name,info in report['files'].items():
            if name.startswith('lib/'):
                rel=name.removeprefix('lib/')
                if rel=='ld-linux-armhf.so.3':actual=lib/rel
                elif rel.endswith(('libc.so.6','libgcc_s.so.1')):actual=lib/Path(rel).name
                else:actual=cross/'usr/lib'/rel
                assert hashfile(actual)==info['sha256']
            if '/gconv/' in name:assert hashfile(checker_root/name)==info['sha256']
    if import_fixture:
        store,initial,expected=import_fixture
        add('atlas-store',stat.S_IFDIR|0o700)
        add('atlas-journal',stat.S_IFDIR|0o700)
        for f in sorted(store.iterdir()):
            st=f.stat()
            assert f.is_file() and not f.is_symlink()
            add('atlas-store/'+f.name,stat.S_IFREG|stat.S_IMODE(st.st_mode),f.read_bytes())
        add('expected-initial.sha256',stat.S_IFREG|0o400,initial)
        add('expected-import.sha256',stat.S_IFREG|0o400,expected)
    add('TRAILER!!!',0);dest.write_bytes(out)
def corrupt(image):
    with image.open('r+b') as f:
        b=f.read(512);reserved=struct.unpack_from('<H',b,14)[0];fatsz=struct.unpack_from('<I',b,36)[0];assert b[13]==1 and struct.unpack_from('<I',b,44)[0]==2
        f.seek((reserved+2*fatsz)*512);directory=f.read(512)
        entry=next(directory[i:i+32] for i in range(0,512,32) if directory[i:i+11]==b'KEEP    TXT')
        cluster=(struct.unpack_from('<H',entry,20)[0]<<16)|struct.unpack_from('<H',entry,26)[0];assert cluster>2
        for fat in range(2):f.seek((reserved+fat*fatsz)*512+4*cluster);f.write(b'\0'*4)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('arm-qemu-root','qemu-libs-root','fat-tools-root','arm-checker-root','arm-toolchain-root'):
        p.add_argument('--'+name,required=True,type=Path)
    p.add_argument('--media-fragment',type=Path);p.add_argument('--case',choices=('clean','corrupt','sandbox','handoff','handoff_corrupt','handoff_fault','handoff_recheck','cli_verify','cli_handoff','cli_corrupt','cli_list','cli_capture','capture','import','list','reconfigure','reconfigure_exchange','staged','staged_fault','staged_pre_fault','staged_scope_fault','attach_target','attached','attached_fault','attached_refuse','attached_busy','attached_moved','writer','writer_pre_alias','writer_post_alias','writer_enable_fault','writer_list_fault','writer_read_fault','writer_busy','writer_max','writer_intent','writer_intent_alias','writer_powercut','writer_powercut_post','writer_powercut_replace','cli_all','all'),default='all');p.add_argument('--report',type=Path)
    a=p.parse_args();
    if a.case.startswith('cli') and not a.media_fragment:p.error('explicit pinned media fragment required for CLI cases')
    q=a.arm_qemu_root.resolve();ql=a.qemu_libs_root.resolve();ft=a.fat_tools_root.resolve();ar=a.arm_checker_root.resolve();cross=a.arm_toolchain_root.resolve()
    release='6.12.117+deb13-armmp';kernel=q/'boot'/('vmlinuz-'+release);dtb=q/'usr/lib/linux-image-6.12.117+deb13-armmp/vexpress-v2p-ca9.dtb'
    assert hashfile(ar/'usr/sbin/fsck.fat')=='f4439e6e63753374a60320f94ecc20c14e8802fa2e956e5fc844075380f428cb'
    assert kernel.is_file() and dtb.is_file()
    results={};tools=ROOT/'Software/tools'
    env=dict(os.environ,PATH=str(cross/'usr/bin')+':'+os.environ['PATH'],LD_LIBRARY_PATH=str(cross/'usr/lib/x86_64-linux-gnu'))
    cc=cross/'usr/bin/arm-linux-gnueabihf-gcc-14';flags=['-mcpu=cortex-a9','-mfpu=vfpv3-d16','-mfloat-abi=hard','--sysroot='+str(cross),'-D_FILE_OFFSET_BITS=64','-D_TIME_BITS=64','-std=c11','-O2','-Wall','-Wextra','-Werror','-Wno-misleading-indentation']
    with tempfile.TemporaryDirectory(prefix='atlas-vfat-arm-system-') as td:
        d=Path(td);init=d/'init';ramfs=d/'initramfs.cpio';image=d/'test.img';keep=d/'keep.txt';keep.write_bytes(b'preserved')
        import_fixture=None;extra=[]
        if a.case=='import':
            from test_atlas_file_rpc import GenerationStore,build_image
            store=GenerationStore.initialize(d/'store',build_image({'ORIGINAL.TXT':b'original'}))
            expected=build_image({'ORIGINAL.TXT':b'original','IMPORTED.BIN':bytes(range(256))*16384})
            import_fixture=(d/'store',hashlib.sha256(store.read().image).digest(),hashlib.sha256(expected).digest())
            extra=['-DATLAS_NATIVE_IMPORT_FIXTURE','-pthread',*[tools/n for n in ('atlas_file_mount_witness.c','atlas_file_journal.c','atlas_file_rpc.c','atlas_file_durable.c','atlas_file_store.c','atlas_file_snapshot_import.c')]]
        run([cc,*flags,'-DATLAS_PROVISIONAL_RO_FAULT_FIXTURE','-DATLAS_VFAT_ENABLE_STAGED_CANDIDATE','-I',tools,'-I'+str(cross/'usr/include'),'-I'+str(cross/'usr/include/arm-linux-gnueabihf'),ROOT/'Tools/atlas_vfat_virtual_kernel_fixture.c',*[tools/f'atlas_vfat_{x}.c' for x in SOURCES],'-L'+str(cross/'usr/lib/arm-linux-gnueabihf'),'-Wl,-rpath-link,'+str(cross/'usr/lib/arm-linux-gnueabihf'),'-Wl,--wrap=fstatvfs64','-Wl,--wrap=atlas_vfat_offline_run','-Wl,--wrap=pread64','-Wl,--wrap=syncfs','-Wl,--wrap=fsync',*extra,'-lcrypto','-o',init],env=env)
        probes={}
        for name,macro in (('test-probe',None),('test-timeout','ATLAS_PROBE_TIMEOUT'),('test-overflow','ATLAS_PROBE_OVERFLOW')):
            exe=d/name
            run([cc,*flags,*(['-D'+macro] if macro else []),'-static',ROOT/'Tools/atlas_vfat_offline_sandbox_probe.c','-o',exe],env=env);probes[name]=exe
        cpio(ramfs,init,q/'usr/lib/modules'/release,ar,cross,probes,a.media_fragment.resolve() if a.media_fragment else None,import_fixture,a.case in ('writer_powercut','writer_powercut_post','writer_powercut_replace'))
        vm_env=dict(os.environ,LD_LIBRARY_PATH=str(ql/'usr/lib/x86_64-linux-gnu'))
        for case in ('clean','corrupt','sandbox','handoff','handoff_corrupt','handoff_fault','handoff_recheck') if a.case=='all' else ('cli_verify','cli_handoff','cli_corrupt','cli_list','cli_capture') if a.case=='cli_all' else (a.case,):
            if image.exists():image.unlink()
            with image.open('xb') as f:f.truncate(64*1024*1024)
            run([ft/'usr/sbin/mkfs.fat','-F','32','-s','1','-f','2',image],stdout=subprocess.DEVNULL)
            run([ft/'usr/bin/mcopy','-i',image,keep,'::KEEP.TXT'])
            if case=='handoff':
                full=d/'full.bin';full.write_bytes(bytes((i*37+11)&255 for i in range(1025)))
                run([ft/'usr/bin/mcopy','-i',image,full,'::FULL.BIN'])
                run([ft/'usr/bin/mmd','-i',image,'::DIRECTORY'])
            if case in ('capture','import'):
                full=d/'big.bin';full.write_bytes(bytes(range(256))*16384)
                over=d/'over.bin';over.write_bytes(full.read_bytes()+b'x')
                empty=d/'empty.bin';empty.write_bytes(b'')
                for file,name in ((full,'BIG.BIN'),(over,'OVER.BIN'),(empty,'EMPTY.BIN')):
                    run([ft/'usr/bin/mcopy','-i',image,file,'::'+name])
                run([ft/'usr/bin/mmd','-i',image,'::DIRECTORY'])
            if case in ('list','cli_list'):
                for name in ('W1.BAS','W2.BAS','WEXTLESS','TEST1.C','TEST12.C','LONG NAME.TXT','ATLASOLD.BAK'):
                    run([ft/'usr/bin/mcopy','-i',image,keep,'::'+name])
                over=d/'over.bin'
                with over.open('wb') as f:f.truncate(4*1024*1024+1)
                run([ft/'usr/bin/mcopy','-i',image,over,'::OVER.BIN'])
                run([ft/'usr/bin/mmd','-i',image,'::DIRECTORY'])
            if case=='writer_powercut_replace':
                original=d/'replace-old.bin';original.write_bytes(bytes((i*17+9)&255 for i in range(9000)))
                run([ft/'usr/bin/mcopy','-i',image,original,'::INTENT.BIN'])
            if case in ('corrupt','handoff_corrupt','cli_corrupt'):corrupt(image)
            before=hashfile(image)
            args=[q/'usr/bin/qemu-system-arm','-L',ql/'usr/share/qemu','-machine','vexpress-a9,accel=tcg,audiodev=audio0','-audiodev','none,id=audio0','-cpu','cortex-a9','-m','256','-smp','1','-nodefaults','-net','none','-display','none','-monitor','none','-serial','stdio','-no-reboot','-kernel',kernel,'-dtb',dtb,'-initrd',ramfs,'-append','console=ttyAMA0 rdinit=/init panic=-1 atlas_journal=offline_'+case,'-drive',f'if=none,id=vd0,file={image},format=raw,cache=writeback','-device','virtio-blk-device,drive=vd0']
            if case=='import':args+=['-object','rng-builtin,id=atlas_rng','-device','virtio-rng-device,rng=atlas_rng']
            if case in ('writer_powercut','writer_powercut_post','writer_powercut_replace'):
                journal=d/'persistent-journal.img'
                with journal.open('xb') as f:f.truncate(96*1024*1024)
                run([ql/'usr/sbin/mkfs.ext4','-q','-F',journal],env=vm_env)
                # vexpress virtio-mmio probes in reverse device-add order.
                # Preserve /dev/vda as external FAT32, /dev/vdb as distinct ledger.
                assert args[-2:]==['-device','virtio-blk-device,drive=vd0']
                args=args[:-2]+['-drive',f'if=none,id=vd1,file={journal},format=raw,cache=writeback','-device','virtio-blk-device,drive=vd1','-device','virtio-blk-device,drive=vd0']
                post=case=='writer_powercut_post';backup=case=='writer_powercut_replace';marker=b'GUEST BACKUP VIRTUAL CUT READY' if backup else b'GUEST PUBLISH VIRTUAL CUT READY' if post else b'GUEST INTENT VIRTUAL CUT READY';captured=bytearray();deadline=time.monotonic()+120
                with subprocess.Popen([str(x) for x in args],env=vm_env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT) as vm:
                    try:
                        with selectors.DefaultSelector() as sel:
                            sel.register(vm.stdout,selectors.EVENT_READ)
                            while marker not in captured:
                                remain=deadline-time.monotonic()
                                if remain<=0 or not sel.select(remain):raise RuntimeError('durable intent cut marker timeout')
                                block=os.read(vm.stdout.fileno(),65536)
                                if not block:raise RuntimeError('VM quit before intent cut marker:\n'+captured[-4000:].decode(errors='replace'))
                                captured.extend(block)
                                if len(captured)>4*1024*1024:raise RuntimeError('excessive guest output')
                        assert b'GUEST provisional RO check code=8' in captured and b'ATLAS VFAT VIRTUAL KERNEL PASS' not in captured
                    finally:
                        if vm.poll() is None:vm.kill()
                        vm.wait(timeout=10)
                print('\n'.join(l for l in captured.decode(errors='replace').splitlines() if l.startswith('GUEST ')),flush=True)
                raw=bytearray(image.read_bytes());assert raw[65]==1
                dirty_hash=hashlib.sha256(raw).digest();raw[65]=0
                assert (hashlib.sha256(raw).hexdigest()!=before)==(post or backup),'unexpected external bytes at cut boundary'
                del raw
                inspect=[str(x).replace('offline_'+case,'offline_writer_powercut_replace_inspect' if backup else 'offline_writer_powercut_inspect') for x in args]
                vm=subprocess.run(inspect,env=vm_env,capture_output=True,text=True,timeout=120)
                lines=[l for l in vm.stdout.splitlines() if l.startswith(('GUEST ','ATLAS VFAT','FAIL '))]
                print('\n'.join(lines),flush=True)
                assert vm.returncode==0 and 'ATLAS VFAT VIRTUAL KERNEL PASS' in lines and 'ATLAS VFAT VIRTUAL KERNEL FAIL' not in lines,vm.stdout[-6000:]
                assert 'GUEST pre-mount header code=1' in lines and 'GUEST retained durable original receipt and exact intent after virtual power cut; changed boot, dirty FAT refused, no replay' in lines
                summary_line='GUEST retained intent summary: replace INTENT.BIN old=9000 new=12000; outcome unknown, preserve evidence, do not retry' if backup else 'GUEST retained intent summary: create INTENT.BIN old=0 new=9000; outcome unknown, preserve evidence, do not retry'
                assert summary_line in lines,lines
                assert bytes.fromhex(hashfile(image))==dirty_hash,'recovery touched external disk'
                ext=d/'readback';ext.mkdir();run([ft/'usr/bin/mcopy','-i',image,'::KEEP.TXT',ext/'keep.txt'])
                assert (ext/'keep.txt').read_bytes()==b'preserved'
                directory=subprocess.check_output([str(ft/'usr/bin/mdir'),'-b','-i',str(image),'::/'],text=True)
                expected_names={'::/KEEP.TXT','::/ATLASOLD.BAK','::/ATLASNEW.TMP'} if backup else {'::/KEEP.TXT','::/INTENT.BIN'} if post else {'::/KEEP.TXT'}
                assert {x.strip() for x in directory.splitlines() if x.strip()}==expected_names
                if post:
                    run([ft/'usr/bin/mcopy','-i',image,'::INTENT.BIN',ext/'intent.bin'])
                    assert (ext/'intent.bin').read_bytes()==bytes((i*17+9)&255 for i in range(9000))
                if backup:
                    run([ft/'usr/bin/mcopy','-i',image,'::ATLASOLD.BAK',ext/'old.bin'])
                    run([ft/'usr/bin/mcopy','-i',image,'::ATLASNEW.TMP',ext/'new.bin'])
                    assert (ext/'old.bin').read_bytes()==bytes((i*17+9)&255 for i in range(9000))
                    assert (ext/'new.bin').read_bytes()==bytes((i*29+3)&255 for i in range(12000))
                results[case]={'guest_pass':True,'raw_image_unchanged_except_primary_dirty_bit':not (post or backup),'reboot_left_external_disk_byte_identical':True,'separate_persistent_ext4_intent_record_verified':True,'old_boot_changed':True,'external_publish_observed':post,'backup_and_stage_observed':backup,'exact_independent_file_data':True,'no_replay':True,'guest_lines':lines,'persistent_journal_module_pins':PERSISTENT_MODULES}
                continue
            vm=subprocess.run([str(x) for x in args],env=vm_env,capture_output=True,text=True,timeout=120)
            if vm.returncode:raise RuntimeError(vm.stdout[-6000:]+vm.stderr[-2000:])
            lines=[l for l in vm.stdout.splitlines() if l.startswith(('GUEST ','ATLAS VFAT','FAIL '))]
            print('\n'.join(lines),flush=True)
            marker={'clean':'GUEST offline clean check PASS; no FAT mount','corrupt':'GUEST clear headers but corrupt FAT refused; no FAT mount','sandbox':'GUEST sandbox forbidden syscalls refused; no FAT mount','handoff':'GUEST detached read-only mount verified and closed; no namespace attachment','handoff_corrupt':'GUEST corrupt volume refused before detached RO mount','handoff_fault':'GUEST missing RO witness fenced and detached mount closed','handoff_recheck':'GUEST second checker refusal fenced and detached mount closed','cli_verify':'GUEST packaged ARM CLI verify-only PASS','cli_handoff':'GUEST packaged ARM CLI provisional RO PASS','cli_corrupt':'GUEST packaged ARM CLI corrupt refused with actionable message','capture':'GUEST detached FAT32 import capture 4MiB and failures PASS','import':'GUEST FAT32 to AtlasFS durable import and independent image digest PASS','list':'GUEST detached FAT32 root catalog and DOS masks PASS','cli_list':'GUEST packaged ARM CLI wildcard list PASS','cli_capture':'GUEST packaged ARM CLI capture digest PASS','reconfigure':'GUEST synthetic FAT32 same-superblock reconfiguration experiment PASS','reconfigure_exchange':'GUEST synthetic FAT32 attach and guarded write experiment PASS','staged':'GUEST opaque staged RW consumed RO; explicit clean rollback verified','staged_fault':'GUEST opaque staged RW consumed RO; post-reconfigure direct-read fault remains uncertain','staged_pre_fault':'GUEST opaque staged RW baseline direct-read failure refused before reconfigure','staged_scope_fault':'GUEST opaque staged RW scope loss fenced; dirty state not automatically cleared','attach_target':'GUEST fixed independently pinned empty target; changed path, symlink, mountroot, contents, unsafe ancestor and propagation fenced','attached':'GUEST opaque attached RO exact target, no data write, explicit ordinary rollback verified','attached_fault':'GUEST attached RO scope loss fenced; no automatic unmount','attached_refuse':'GUEST replaced target refused before move; detached stage explicitly rolled back','attached_busy':'GUEST ordinary unmount busy; opaque attached candidate fenced without retry','attached_moved':'GUEST attached ancestor relocated; sticky fence survived path restoration','writer':'GUEST bounded active writer create replace readback original scope and ordinary finish verified','writer_pre_alias':'GUEST active original disk scope alias fenced before write and remained fenced','writer_post_alias':'GUEST after-publication alias detected by bound guard; outcome unknown and no automatic retry','writer_enable_fault':'GUEST direct witness failure after RW enable fenced before any writer','writer_list_fault':'GUEST post-list direct witness fault withheld all directory output','writer_read_fault':'GUEST read-boundary alias defeated base mount-only evidence; output withheld','writer_busy':'GUEST writer drain ordinary unmount busy; no replay or automatic second attempt','writer_max':'GUEST full bounded 4 MiB writer and readback passed without exceeding cap','writer_intent':'GUEST durable create replace intent uses original pre-mount receipt; independent receipt and readback agree','writer_intent_alias':'GUEST durable intent retained on original-scope alias before external publish; no mutation or replay'}[case]
            if 'ATLAS VFAT VIRTUAL KERNEL PASS' not in lines or marker not in lines or 'ATLAS VFAT VIRTUAL KERNEL FAIL' in lines:raise RuntimeError(vm.stdout[-6000:]+vm.stderr[-2000:])
            if case=='handoff':assert 'GUEST read-only detached file bytes, EOF, invalid names and sticky loss verified' in lines
            if case in ('reconfigure','reconfigure_exchange'):
                assert 'GUEST direct four-sector transition witness matched' in lines
            if case=='reconfigure':
                assert 'GUEST direct four-sector rollback witness matched' in lines
            if case in ('writer','writer_post_alias','writer_busy','writer_max','writer_intent'):
                assert hashfile(image)!=before
                ext=d/'readback';ext.mkdir();name={'writer':'NEW.BIN','writer_post_alias':'AMBIG.BIN','writer_busy':'BUSY.BIN','writer_max':'MAX.BIN','writer_intent':'INTENT.BIN'}[case]
                run([ft/'usr/bin/mcopy','-i',image,'::KEEP.TXT',ext/'keep.txt'])
                run([ft/'usr/bin/mcopy','-i',image,'::'+name,ext/'written.bin'])
                expected=bytes((i*29+3)&255 for i in range(12000)) if case in ('writer','writer_intent') else bytes((i*11+5)&255 for i in range(4*1024*1024)) if case=='writer_max' else bytes((i*17+9)&255 for i in range(9000))
                assert (ext/'keep.txt').read_bytes()==b'preserved' and (ext/'written.bin').read_bytes()==expected
                directory=subprocess.check_output([str(ft/'usr/bin/mdir'),'-b','-i',str(image),'::/'],text=True)
                assert {x.strip() for x in directory.splitlines() if x.strip()}=={'::/KEEP.TXT','::/'+name}
            elif case=='reconfigure_exchange':
                assert 'GUEST direct four-sector same-mount pre-enable witness matched' in lines
                assert 'GUEST direct four-sector same-mount post-enable witness matched' in lines
                assert 'GUEST original pre-mount disk inventory matches attached RW transition' in lines
                assert 'GUEST original whole-disk receipt unchanged after guarded write and flush' in lines
                assert hashfile(image)!=before
                ext=d/'readback';ext.mkdir()
                run([ft/'usr/bin/mcopy','-i',image,'::KEEP.TXT',ext/'keep.txt'])
                run([ft/'usr/bin/mcopy','-i',image,'::ATLAS.TXT',ext/'atlas.txt'])
                assert (ext/'keep.txt').read_bytes()==b'preserved' and (ext/'atlas.txt').read_bytes()==b'new verified file'
                directory=subprocess.check_output([str(ft/'usr/bin/mdir'),'-b','-i',str(image),'::/'],text=True)
                assert {x.strip() for x in directory.splitlines() if x.strip()}=={'::/KEEP.TXT','::/ATLAS.TXT'}
            else:assert hashfile(image)==before
            host=subprocess.run([str(ft/'usr/sbin/fsck.fat'),'-n',str(image)],capture_output=True);assert host.returncode==(1 if case in ('corrupt','handoff_corrupt','cli_corrupt') else 0)
            results[case]={'guest_pass':True,'raw_image_unchanged':case not in ('reconfigure_exchange','writer','writer_post_alias','writer_busy','writer_max','writer_intent'),'host_checker_exit':host.returncode,'guest_lines':lines}
            if case in ('reconfigure_exchange','writer','writer_post_alias','writer_busy','writer_max','writer_intent'):results[case]['independent_file_readback_and_directory']=True
            if case=='import':
                rng=next((q/'usr/lib/modules'/release).rglob('virtio-rng.ko.xz'))
                results[case].update({'source_bytes':4*1024*1024,'source_chunks':8192,'native_frames':8194,
                    'initial_image_sha256':import_fixture[1].hex(),'expected_and_guest_verified_image_sha256':import_fixture[2].hex(),
                    'synthetic_rng_module_sha256':hashfile(rng),'internal_store':'isolated volatile initramfs; no power-loss claim'})

    result={'virtual_machine':'QEMU vexpress-a9 Cortex-A9 TCG','kernel':release,'kernel_sha256':hashfile(kernel),'device_tree_sha256':hashfile(dtb),'cases':results,'physical_hps_execution':False,'target_socfpga_kernel_execution':False,'writable_media_release':False}
    if a.report:a.report.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps(result,indent=2,sort_keys=True))
if __name__=='__main__':main()
