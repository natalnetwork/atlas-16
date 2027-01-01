#!/usr/bin/env python3
"""Offline fsck.fat 4.2 pinned-profile result parser; no media access."""
import ctypes as C
from pathlib import Path
import tempfile
import subprocess
ROOT=Path(__file__).resolve().parents[1]
def main():
    with tempfile.TemporaryDirectory() as td:
        lib=Path(td)/'r.so';src=ROOT/'Software/tools/atlas_vfat_offline_result.c'
        subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC',str(src),'-o',str(lib)],check=True)
        f=C.CDLL(str(lib)).atlas_vfat_offline_result
        f.argtypes=[C.c_char_p,C.c_size_t,C.c_int,C.c_uint32,C.POINTER(C.c_uint32),C.POINTER(C.c_uint32)]
        f.restype=C.c_int
        good=b'fsck.fat 4.2 (2021-01-31)\n/proc/self/fd/3: 1 files, 2/129022 clusters\n'
        count=0
        def chk(raw,status,want,clusters=129022):
            nonlocal count;count+=1;n=C.c_uint32(0xffffffff);used=C.c_uint32(0xffffffff)
            rc=f(raw,len(raw),status,clusters,C.byref(n),C.byref(used))
            assert rc==want,(raw,status,rc,want)
            if want:assert (n.value,used.value)==(1,2)
            else:assert not n.value and not used.value
        chk(good,0,1)
        for status in (1,2,4,8,125,-9):chk(good,status,0)
        for data in (b'',good[:-1],good+b'warning\n',b'warning\n'+good,good.replace(b'4.2',b'4.3'),
            good.replace(b'fd/3',b'fd/4'),good.replace(b'1 files',b'4294967296 files'),
            good.replace(b'2/129022',b'129023/129022'),good.replace(b'2/129022',b'2/129021'),
            good.replace(b'1 files',b'1x files'),good.replace(b'1 files',b'-1 files'),
            good.replace(b'1 files',b'1\x00 files'),good.replace(b'1 files',b'1  files'),
            good.replace(b'1 files',b'00 files'),good.replace(b'2/129022',b'0/0'),
            good.replace(b'1 files',b'\x1b[31m1 files'),good.replace(b'clusters\n',b'clusters\r\n'),
            good.replace(b'2/129022',b'2/4294967295'),good+good):
            chk(data,0,0)
        chk(good,0,0,129021)
        print(f'PASS {count} exact offline result cases; no write authorization')
if __name__=='__main__':main()
