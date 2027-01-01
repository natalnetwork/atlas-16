#!/usr/bin/env python3
"""Independent pure mountinfo gate for the proposed private Atlas ext4 root."""
import argparse,ctypes as C,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PRESENT,ABSENT,ALIAS,CONFLICT,CHANGED,UNAVAILABLE,_,_,INVALID,_,PROPAGATING=range(11)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,default=ROOT/'Software/tools/atlas_vfat_release.c');a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
    lib=Path(td)/'scope.so';tools=ROOT/'Software/tools'
    subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC','-I'+str(tools),*[str(tools/n) for n in ('atlas_vfat_mount.c','atlas_vfat_exchange.c')],str(a.source),'-o',str(lib)],check=True)
    l=C.CDLL(str(lib));check=getattr(l,'atlas_internal_ext4_mountinfo_check',None);assert check,'missing private ext4 scope parser'
    check.argtypes=[C.c_char_p,C.c_size_t,C.c_uint64,C.c_uint32,C.c_uint32];check.restype=C.c_int
    root=b'19 12 0:34 / / rw - overlay overlay rw\n'
    tmp=b'43 19 0:35 / /run rw,nosuid,nodev - tmpfs tmpfs rw\n'
    orig=b'42 43 179:3 / /run/atlas16/internal rw,nosuid,nodev,noexec,relatime - ext4 /dev/mmcblk0p3 rw\n'
    cases=0
    def chk(s,result,id=42,maj=179,minor=3):
        nonlocal cases
        assert check(s,len(s),id,maj,minor)==result,(result,s);cases+=1
    base=root+tmp
    chk(base+orig,PRESENT);chk(base,ABSENT)
    chk(base+orig,INVALID,id=0);chk(base+orig,INVALID,maj=0)
    chk(base+orig,CHANGED,minor=4)
    for old,new in ((b'179:3',b'179:4'),(b' / /run',b' /some /run'),(b'/run/atlas16/internal',b'/run/atlas16/exchange'),(b' - ext4 ',b' - vfat '),(b'rw,nosuid',b'ro,nosuid'),(b',nodev',b''),(b',noexec',b''),(b' rw\n',b' ro\n')):
        chk(base+orig.replace(old,new),CHANGED)
    chk(base+orig+b'44 19 179:3 / /mnt/alias rw - ext4 /dev/mmcblk0p3 rw\n',ALIAS)
    chk(base+orig+b'44 42 0:40 / /run/atlas16/internal/atlas16/journal rw - tmpfs tmpfs rw\n',CONFLICT)
    chk(base+orig+b'44 43 0:40 / /run/atlas16/internal rw - tmpfs tmpfs rw\n',CONFLICT)
    chk(base+orig+b'44 43 0:40 / /run/atlas16/internal-other rw - tmpfs tmpfs rw\n',PRESENT)
    chk(root.replace(b' - overlay',b' shared:1 - overlay')+tmp+orig,PROPAGATING)
    chk(base+orig.replace(b' - ext4',b' master:1 - ext4'),PROPAGATING)
    chk(base+orig.replace(b' - ext4',b' propagate_from:2 - ext4'),PROPAGATING)
    chk(base+orig.replace(b' - ext4',b' bogus:2 - ext4'),UNAVAILABLE)
    chk(base+orig+orig,UNAVAILABLE);chk(tmp+orig,UNAVAILABLE)
    chk(base+orig[:-1],UNAVAILABLE);chk(base+orig+b'bad\n',UNAVAILABLE)
    chk(base+orig+b'44 19 0:40 / /other rw - tmpfs tmpfs rw\n',PRESENT)
    print(f'PASS {cases} private ext4 mountinfo cases; no mount or admission')
if __name__=='__main__':main()
