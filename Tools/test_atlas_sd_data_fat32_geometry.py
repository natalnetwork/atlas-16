#!/usr/bin/env python3
"""Format only a temporary sparse regular file: exact proposed FAT32 volume geometry."""
import argparse,hashlib,os,struct,subprocess,tempfile
from pathlib import Path
from atlas_sd_data_partition_plan import plan
from atlas_r8_isolated_sd_image import verify_tools
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('boot',type=Path);p.add_argument('tools',type=Path);a=p.parse_args()
    tool=verify_tools(a.tools);_,r=plan(a.boot.read_bytes(),243597312,512)
    data=r['partitions'][3]
    with tempfile.TemporaryDirectory(prefix='atlas-fat32-geometry-') as td:
        d=Path(td);vol=d/'exchange.img';cfg=d/'mtoolsrc';cfg.write_text('')
        env={'PATH':'/usr/bin:/bin','LC_ALL':'C','HOME':str(d),'MTOOLSRC':str(cfg)}
        def run(n,*args):
            return subprocess.run([str(tool/n),*map(str,args)],cwd=d,env=env,check=True,timeout=120,capture_output=True,text=True)
        run('usr/sbin/mkfs.fat','-C','-F','32','-S','512','-s','64','-f','2','--invariant','-h',data['start_lba'],'-n','ATLASDATA',vol,data['sectors']//2)
        assert vol.is_file() and not vol.is_symlink() and vol.stat().st_size==data['size_bytes']
        with vol.open('rb') as f:b=f.read(512)
        assert b[510:]==b'\x55\xaa' and struct.unpack_from('<H',b,11)==(512,) and b[13]==64 and b[16]==2
        assert struct.unpack_from('<I',b,28)==(data['start_lba'],)
        bpblen=struct.unpack_from('<I',b,32)[0]
        assert 0<=data['sectors']-bpblen<b[13], 'FAT BPB must not exceed the partition or hide a full cluster'
        assert b[71:82]==b'ATLASDATA  ' and b[82:90]==b'FAT32   '
        reserved=struct.unpack_from('<H',b,14)[0];fatsz=struct.unpack_from('<I',b,36)[0]
        clusters=(bpblen-reserved-2*fatsz)//b[13]
        assert 65525<=clusters<0x0ffffff5 and fatsz*512//4>=clusters+2
        # A regular-file filesystem only, using a deterministic 4 MiB test payload.
        src=d/'DATA.BIN';payload=bytes(range(256))*16384;src.write_bytes(payload)
        run('usr/bin/mmd','-i',vol,'::/ATLAS')
        run('usr/bin/mcopy','-i',vol,src,'::/ATLAS/DATA.BIN')
        dst=d/'readback.bin';run('usr/bin/mcopy','-i',vol,'::/ATLAS/DATA.BIN',dst)
        assert dst.read_bytes()==payload
        report=run('usr/sbin/fsck.fat','-n',vol)
        assert report.returncode==0
        assert vol.stat().st_blocks*512<256*1024**2
        print(f'PASS proposed FAT32 {data["size_bytes"]} bytes, {clusters} clusters, 4 MiB exact readback, fsck exit 0')
        print('BPB sectors:',bpblen,'tail padding sectors:',data['sectors']-bpblen,'allocated sparse bytes:',vol.stat().st_blocks*512,'payload SHA256:',hashlib.sha256(payload).hexdigest())
        print('No block device, mount, partition write, or physical storage was accessed.')
if __name__=='__main__':main()
