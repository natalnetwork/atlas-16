#!/usr/bin/env python3
"""Read-only bounded FAT32 header classification. Only fresh synthetic images."""
import argparse
import ctypes as C
import hashlib
import os
from pathlib import Path
import struct
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
CLEAR,DIRTY,HARD_ERROR,INCONSISTENT,UNSUPPORTED,IO,INVALID=range(7)
READ=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_uint64,C.c_void_p,C.c_size_t)
class Report(C.Structure):
    _fields_=[('sector_bytes',C.c_uint32),('cluster_count',C.c_uint32),('volume_bytes',C.c_uint64),
              ('boot_status',C.c_uint8*2),('fat1',C.c_uint32*2)]
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mkfs',type=Path)
    p.add_argument('--sysroot',type=Path);p.add_argument('--arm-cc',type=Path);p.add_argument('--qemu-arm',type=Path)
    p.add_argument('--source',type=Path,default=ROOT/'Software/tools/atlas_vfat_clean_header.c')
    a=p.parse_args();cross=all((a.sysroot,a.arm_cc,a.qemu_arm))
    if any((a.sysroot,a.arm_cc,a.qemu_arm)) and not cross:p.error('supply all three ARM options')
    with tempfile.TemporaryDirectory(prefix='atlas-fat32-header-') as td:
        d=Path(td);dll=d/'header.so';img=d/'raw.img'
        subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC',str(a.source),'-o',str(dll)],check=True)
        parse=C.CDLL(str(dll)).atlas_vfat_clean_header
        parse.argtypes=[READ,C.c_void_p,C.c_uint64,C.c_uint32,C.POINTER(Report)]
        parse.restype=C.c_int
        desc=C.CDLL(str(dll)).atlas_vfat_header_description
        desc.argtypes=[C.c_int];desc.restype=C.c_char_p
        for code,word in ((CLEAR,b"not a mount"),(DIRTY,b"unclean"),(HARD_ERROR,b"read/write error"),(INCONSISTENT,b"inconsistent"),(UNSUPPORTED,b"unsupported"),(IO,b"read failed"),(INVALID,b"invalid"),(99,b"unknown")):
            assert word in desc(code).lower(),(code,desc(code))
        runners=[]
        if cross:
            sysroot=a.sysroot.resolve();env=dict(os.environ,PATH=str(sysroot/'usr/bin')+':'+os.environ['PATH'],LD_LIBRARY_PATH=str(sysroot/'usr/lib/x86_64-linux-gnu'))
            files=[ROOT/'Tools/atlas_vfat_clean_header_arm_fixture.c',a.source]
            common=['-std=c11','-O2','-Wall','-Wextra','-Werror','-I'+str(ROOT/'Software/tools')]
            x86=d/'native';arm=d/'arm'
            subprocess.run(['gcc',*common,*map(str,files),'-o',str(x86)],check=True)
            subprocess.run([str(a.arm_cc.resolve()),*common,'-mcpu=cortex-a9','-mfpu=vfpv3-d16','-mfloat-abi=hard','--sysroot='+str(sysroot),*map(str,files),'-o',str(arm)],env=env,check=True)
            runners=[[str(x86)],[str(a.qemu_arm.resolve()),'-cpu','cortex-a9','-L',str(sysroot/'usr/arm-linux-gnueabihf'),str(arm)]]
        cases=0
        def create(size,sector):
            with img.open('wb') as f:f.truncate(size)
            subprocess.run([str(a.mkfs),'-F','32','-S',str(sector),'-s','1','-f','2',str(img)],check=True,stdout=subprocess.DEVNULL)
            with img.open('rb') as f:
                primary=f.read(sector);reserved=struct.unpack_from('<H',primary,14)[0]
                fatsz=struct.unpack_from('<I',primary,36)[0]
                bk=struct.unpack_from('<H',primary,50)[0]
                offsets=(0,bk*sector,reserved*sector,(reserved+fatsz)*sector)
                return {off:os.pread(f.fileno(),sector,off) for off in offsets}
        def ck(base,expected,capacity,sector,changes=(),fail_at=None,label='',maxreads=4):
            nonlocal cases
            cases+=1
            blocks={k:bytearray(v) for k,v in base.items()};offsets=list(blocks)
            for block,offset,data in changes:blocks[offsets[block]][offset:offset+len(data)]=data
            calls=[]
            @READ
            def read(ctx,off,dest,n):
                calls.append((off,n))
                if off==fail_at or off not in blocks or off+n>capacity or n!=sector:return 5
                C.memmove(dest,bytes(blocks[off]),n);return 0
            report=Report()
            rc=parse(read,None,capacity,sector,C.byref(report))
            assert rc==expected,(label,rc,expected,calls)
            assert len(calls)<=maxreads and all(off+n<=capacity and n==sector for off,n in calls),(label,calls)
            if rc==CLEAR:
                assert report.sector_bytes==sector and report.volume_bytes==capacity and report.cluster_count>=65525
                assert len(calls)==4
            else:
                assert bytes(report)==bytes(C.sizeof(report)), (label,'nonzero rejected report')
            if runners:
                bs=len(next(iter(blocks.values())))
                packet=struct.pack('<QQII',capacity,0xffffffffffffffff if fail_at is None else fail_at,sector,bs)
                packet+=b''.join(struct.pack('<Q',off)+bytes(data) for off,data in blocks.items())
                wanted=[rc,len(calls),report.sector_bytes,report.cluster_count,report.volume_bytes,*report.boot_status,*report.fat1,int(not any(bytes(report)))]
                for runner in runners:
                    actual=list(map(int,subprocess.check_output(runner,input=packet,timeout=10).split()))
                    assert actual==wanted,(label,runner[0],actual,wanted)
        sz=64*1024*1024;sector=512;base=create(sz,sector);before=hashlib.sha256(img.read_bytes()).digest()
        b=(0,1);f=(2,3)
        pair16=lambda offset,value:tuple((i,offset,struct.pack('<H',value)) for i in b)
        pair32=lambda offset,value:tuple((i,offset,struct.pack('<I',value)) for i in b)
        pairbyte=lambda offset,value:tuple((i,offset,bytes([value])) for i in b)
        ck(base,CLEAR,sz,sector,label='mkfs raw clear')
        for idx in b:
            ck(base,DIRTY,sz,sector,[(idx,65,b'\x01')],label='NT/Linux dirty boot')
            ck(base,UNSUPPORTED,sz,sector,[(idx,65,b'\x80')],label='unknown boot state')
            ck(base,INCONSISTENT,sz,sector,[(idx,510,b'\0\0')],label='invalid boot signature')
        ck(base,DIRTY,sz,sector,pairbyte(65,1),label='both boot dirty')
        for idx in f:
            original=struct.unpack_from('<I',base[list(base)[idx]],4)[0]
            ck(base,DIRTY,sz,sector,[(idx,4,struct.pack('<I',original&~0x08000000))],label='FAT[1] dirty')
            ck(base,HARD_ERROR,sz,sector,[(idx,4,struct.pack('<I',original&~0x04000000))],label='FAT[1] hard error')
            ck(base,INCONSISTENT,sz,sector,[(idx,4,struct.pack('<I',original&~1))],label='malformed reserved entry')
            ck(base,INCONSISTENT,sz,sector,[(idx,0,b'\x00')],label='bad media byte')
        ck(base,HARD_ERROR,sz,sector,[(2,4,struct.pack('<I',0x03ffffff)),(0,65,b'\x01')],label='hard error takes priority')
        ck(base,INCONSISTENT,sz,sector,[(1,67,b'\x01')],label='backup identity mismatch')
        ck(base,INCONSISTENT,sz,sector,[(1,36,b'\x00'*4)],label='backup geometry mismatch')
        for offset,value in [(14,0),(14,1),(17,512),(19,100),(22,12),(50,0),(50,0xffff),(42,1),(40,0x80)]:
            ck(base,UNSUPPORTED,sz,sector,pair16(offset,value),label=f'unsupported BPB {offset}={value}')
        for offset,value in [(36,0),(36,0xffffffff),(32,0),(32,0xffffffff),(44,0),(44,0xffffffff)]:
            ck(base,UNSUPPORTED,sz,sector,pair32(offset,value),label=f'unsupported BPB {offset}={value}')
        for offset,value in [(13,0),(13,3),(13,128),(16,0),(16,1),(16,3)]:
            ck(base,UNSUPPORTED,sz,sector,pairbyte(offset,value),label=f'unsupported BPB {offset}={value}')
        ck(base,UNSUPPORTED,sz,sector,pair16(11,4096),label='claim different logical sector')
        ck(base,UNSUPPORTED,sz-sector,sector,label='truncated capacity')
        ck(base,UNSUPPORTED,sz+sector,sector,label='trailing region outside strict profile')
        ck(base,INVALID,sz,0,label='zero logical sector',maxreads=0)
        ck(base,INVALID,sz,4095,label='unrecognized sector',maxreads=0)
        ck(base,INVALID,0,sector,label='zero capacity',maxreads=0)
        for off in base:ck(base,IO,sz,sector,fail_at=off,label='read fault')
        assert hashlib.sha256(img.read_bytes()).digest()==before
        # Additional genuine 4 KiB-sector geometry (512 MiB sparse image).
        sz=512*1024*1024;sector=4096;base=create(sz,sector)
        ck(base,CLEAR,sz,sector,label='4 KiB sector mkfs')
        ck(base,DIRTY,sz,sector,[(0,65,b'\x01')],label='4 KiB dirty')
        print(f'PASS {cases} actual mkfs/synthetic mutation cases; bounded read only, no physical access')
        if cross:print(f'PASS {cases} exact native / emulated Cortex-A9 result pairs')
if __name__=='__main__':main()
