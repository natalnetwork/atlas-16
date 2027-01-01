#!/usr/bin/env python3
"""Actual x86 and emulated Cortex-A9 dosfstools on synthetic FAT32 images.
No mounts or device opens. Read-only /proc/self/fd/3; hash full image."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile

def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(args,**kw):
    return subprocess.run([str(x) for x in args],check=True,**kw)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--native-root',required=True,type=Path);p.add_argument('--arm-root',required=True,type=Path)
    p.add_argument('--qemu-arm',required=True,type=Path);p.add_argument('--report',type=Path);a=p.parse_args()
    x=a.native_root.resolve();arm=a.arm_root.resolve();q=a.qemu_arm.resolve()
    xbin=x/'usr/sbin/fsck.fat';abin=arm/'usr/sbin/fsck.fat'
    assert sha(xbin)=='8f185d04345bdb4bc68d23f87a6dc6575301fc89bbf6ae4a0047488c9428ec85'
    assert sha(abin)=='f4439e6e63753374a60320f94ecc20c14e8802fa2e956e5fc844075380f428cb'
    results={}
    with tempfile.TemporaryDirectory(prefix='atlas-arm-fsck-') as td:
        d=Path(td);image=d/'test.img';keep=d/'keep.txt';keep.write_bytes(b'preserved')
        big=d/'big.bin';big.write_bytes(bytes(range(256))*16384)
        for case in ('clean','large','dirty','free_cluster','mirror_diverge','fsinfo_wrong'):
            if image.exists():image.unlink()
            with image.open('xb') as f:f.truncate(64*1024*1024)
            run([x/'usr/sbin/mkfs.fat','-F','32','-s','1','-f','2',image],stdout=subprocess.DEVNULL)
            run([x/'usr/bin/mcopy','-i',image,keep,'::KEEP.TXT'])
            if case=='large':run([x/'usr/bin/mcopy','-i',image,big,'::BIG.BIN'])
            with image.open('r+b') as f:
                boot=f.read(512);reserved=struct.unpack_from('<H',boot,14)[0];fatsz=struct.unpack_from('<I',boot,36)[0]
                root=struct.unpack_from('<I',boot,44)[0];fsinfo=struct.unpack_from('<H',boot,48)[0]
                assert boot[13]==1 and root==2
                f.seek((reserved+2*fatsz)*512);directory=f.read(512)
                entry=next(directory[i:i+32] for i in range(0,512,32) if directory[i:i+11]==b'KEEP    TXT')
                cluster=(struct.unpack_from('<H',entry,20)[0]<<16)|struct.unpack_from('<H',entry,26)[0];assert cluster>2
                if case=='dirty':f.seek(65);f.write(b'\x01')
                if case=='free_cluster':
                    for fat in range(2):f.seek((reserved+fat*fatsz)*512+4*cluster);f.write(b'\0'*4)
                if case=='mirror_diverge':f.seek((reserved+fatsz)*512+4*cluster);f.write(b'\0'*4)
                if case=='fsinfo_wrong':f.seek(fsinfo*512+488);f.write(struct.pack('<I',0))
            before=sha(image);out={}
            for name,cmd in (('native',[xbin]),('arm',[q,'-cpu','cortex-a9','-L',arm,'-E','LC_ALL=C',abin])):
                # Fixed, controlled shell redirects only the newly created regular file.
                r=subprocess.run(['bash','-c','exec 3< "$1"; shift; exec "$@" -n /proc/self/fd/3','atlas-check',str(image),*map(str,cmd)],env=dict(os.environ,LC_ALL='C'),capture_output=True,timeout=60)
                assert sha(image)==before,(case,name,'checker modified image')
                out[name]={'exit':r.returncode,'stdout':r.stdout.decode('utf-8'),'stderr':r.stderr.decode('utf-8')}
            assert out['native']==out['arm'],(case,out)
            expected=0 if case in ('clean','large') else 1
            assert out['arm']['exit']==expected,(case,out)
            if expected==0:assert out['arm']['stderr']=='' and out['arm']['stdout'].startswith('fsck.fat 4.2 (2021-01-31)\n/proc/self/fd/3: ')
            print('PASS',case,'exit',expected,'exact output, raw SHA unchanged')
            results[case]={'exit':expected,'result_sha256':hashlib.sha256(json.dumps(out['arm'],sort_keys=True).encode()).hexdigest(),'unchanged_image':True}
    if a.report:a.report.write_text(json.dumps({'actual_arm_checker_sha256':sha(abin),'actual_native_checker_sha256':sha(xbin),'cpu':'Cortex-A9 (QEMU user mode)','case_count':len(results),'exact_result_pairs':True,'physical_hps_execution':False,'arm_kernel_seccomp_execution':False,'results':results},indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main()
