#!/usr/bin/env python3
"""File-only boot builder format tests; no block devices are accessed."""
import struct,tempfile
from pathlib import Path
from prepare_atlas_boot import split_zimage,make_mbr,BOOT_START,BOOT_SECTORS,FAT_START,FAT_SECTORS

def rejects(fn,*args):
    try:fn(*args)
    except ValueError:return
    raise AssertionError('unsafe/malformed input accepted')

def main():
    fake=bytearray(128);struct.pack_into('<III',fake,0x24,0x016f2818,0,len(fake))
    dt=struct.pack('>10I',0xd00dfeed,40,40,40,40,17,16,0,0,0)
    k,d=split_zimage(bytes(fake)+dt);assert k==fake and d==dt
    rejects(split_zimage,b'bad')
    rejects(split_zimage,bytes(fake)+dt+b'extra')
    rejects(split_zimage,bytes(fake)+dt[:-1])
    bad=bytearray(fake);struct.pack_into('<I',bad,0x2c,127);rejects(split_zimage,bytes(bad)+dt)
    m=make_mbr();assert len(m)==512 and m[-2:]==b'\x55\xaa'
    p1,p2=(struct.unpack_from('<B3sB3sII',m,i) for i in (446,462))
    assert p1[2:3]==(0x0c,) and p1[4:]==(FAT_START,FAT_SECTORS)
    assert p2[2:3]==(0xa2,) and p2[4:]==(BOOT_START,BOOT_SECTORS)
    assert BOOT_START+BOOT_SECTORS<=FAT_START and BOOT_START>=2048
    print('PASS ARM zImage/DTB offsets and isolated MBR layout')
if __name__=='__main__':main()
