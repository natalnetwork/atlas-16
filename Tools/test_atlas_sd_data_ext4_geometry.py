#!/usr/bin/env python3
"""Exercise the proposed 8 GiB internal filesystem in a sparse regular file only."""
import argparse,hashlib,os,re,struct,subprocess,tempfile
from pathlib import Path
from atlas_sd_data_partition_plan import plan
PINS={
 'etc/mke2fs.conf':'c998d64f9b58c2235186f8ee75ba602d1fdb2991d94695fd687ab0e8096b6727',
 'usr/sbin/mke2fs':'14d64b707e37214aff4568470bb4d908232370684c7eff05465d78116c2c9c67',
 'usr/sbin/debugfs':'deb37b9515718738f369dfe0546a50a74fdd7d5837046adac272ef6a3381ccee',
 'usr/sbin/dumpe2fs':'d5f2ecf4b1c07e77a7940cf8c92329276125de9ad505dc1815ffd84f924958c1',
 'usr/sbin/e2fsck':'be1f2c99e0dc73640cffb549da5f3f4b15da0f89e7334c6730feb69eff784571',
 'usr/lib/x86_64-linux-gnu/libe2p.so.2.3':'e436d442d0453c844163c2a5e62b67891d1ceacf19560d4d38bb3444d8099c90',
 'usr/lib/x86_64-linux-gnu/libcom_err.so.2.1':'dc4828400674492839b630c001db424cd38e5cecfcf46dbf705a637647e04bea',
 'usr/lib/x86_64-linux-gnu/libss.so.2.0':'dfb6a1cb7aff3e210a4bcccf7a16e9fc775b5070fd467cf81c7dbb8195cb5fc2',
 'usr/lib/x86_64-linux-gnu/libext2fs.so.2.4':'fa8293e8dfd3a3a5f699e769c60d39a723c5e9ed192e91bd3840765efd162c95'}
FEATURES='has_journal,extent,filetype,dir_index,ext_attr,sparse_super,large_file,huge_file,dir_nlink,extra_isize,metadata_csum,64bit,flex_bg'
DIRS=('/atlas16','/atlas16/journal','/atlas16/journal/vfat-intent','/atlas16/files')
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('boot',type=Path);p.add_argument('runtime',type=Path);a=p.parse_args()
    tool=a.runtime.resolve()
    for n,h in PINS.items():
        f=tool/n;assert f.is_file() and not f.is_symlink() and sha(f.read_bytes())==h,n
    lib=tool/'usr/lib/x86_64-linux-gnu'
    for n,dest in {'libe2p.so.2':'libe2p.so.2.3','libcom_err.so.2':'libcom_err.so.2.1','libss.so.2':'libss.so.2.0','libext2fs.so.2':'libext2fs.so.2.4'}.items():assert (lib/n).resolve()==lib/dest
    _,r=plan(a.boot.read_bytes(),243597312,512);part=r['partitions'][2]
    with tempfile.TemporaryDirectory(prefix='atlas-ext4-geometry-') as td:
        d=Path(td);vol=d/'internal.img';vol.touch()
        with vol.open('r+b') as f:f.truncate(part['size_bytes'])
        env={'PATH':'/usr/bin:/bin','LC_ALL':'C','HOME':str(d),'LD_LIBRARY_PATH':str(lib),'MKE2FS_CONFIG':str(tool/'etc/mke2fs.conf')}
        def run(n,*args):
            return subprocess.run([str(tool/'usr/sbin'/n),*map(str,args)],cwd=d,env=env,check=True,timeout=120,capture_output=True,text=True)
        run('mke2fs','-q','-F','-t','ext4','-b','4096','-i','65536','-m','1','-O','none,'+FEATURES,'-E','lazy_itable_init=0,lazy_journal_init=0,root_owner=0:0','-U','11111111-2222-4333-8444-555555555555','-L','ATLASINT',vol)
        assert vol.is_file() and not vol.is_symlink() and vol.stat().st_size==part['size_bytes']
        src=d/'DATA.BIN';payload=bytes(range(256))*16384;src.write_bytes(payload)
        script=d/'cmd';script.write_text('\n'.join([*(f'mkdir {x}' for x in DIRS),*(f'set_inode_field {x} mode 040700' for x in ('/',*DIRS)),f'write {src} /atlas16/files/DATA.BIN'])+'\n')
        run('debugfs','-w','-f',script,vol)
        for directory in ('/',*DIRS):
            s=run('debugfs','-R',f'stat {directory}',vol).stdout
            assert re.search(r'Type: directory\s+Mode:  0700',s) and re.search(r'User:\s+0\s+Group:\s+0\b',s),directory
        listing=run('debugfs','-R','ls -l /atlas16/journal/vfat-intent',vol).stdout
        assert {line.split()[-1] for line in listing.splitlines() if line.strip()}=={'.','..'}
        dst=d/'readback.bin';run('debugfs','-R',f'dump /atlas16/files/DATA.BIN {dst}',vol)
        assert dst.read_bytes()==payload
        with vol.open('rb') as f:f.seek(1024);s=f.read(1024)
        assert s[0x38:0x3a]==b'\x53\xef' and s[0x78:0x88].rstrip(b'\0')==b'ATLASINT'
        assert struct.unpack_from('<III',s,0x5c)==(0x2c,0x2c2,0x46b),'unexpected ext4 feature mask'
        blocksize=1024<<struct.unpack_from('<I',s,0x18)[0];blocks=struct.unpack_from('<I',s,4)[0]
        assert blocksize==4096 and blocks*blocksize==part['size_bytes']
        h=run('dumpe2fs','-h',vol).stdout
        features=re.search(r'^Filesystem features:\s+(.+)$',h,re.M)
        assert features and set(features[1].split())==set(FEATURES.split(','))
        assert re.search(r'^Filesystem state:\s+clean$',h,re.M)
        run('e2fsck','-fn',vol)
        assert vol.stat().st_blocks*512<256*1024**2
        print(f'PASS proposed ext4 {part["size_bytes"]} bytes, root-owned 0700 journal, exact 4 MiB readback, e2fsck exit 0')
        print('Feature masks 0x2c/0x2c2/0x46b; allocated sparse bytes:',vol.stat().st_blocks*512,'payload SHA256:',sha(payload))
        print('No block device, mount, partition write or physical storage was accessed.')
if __name__=='__main__':main()
