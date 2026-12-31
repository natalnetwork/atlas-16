"""Mount disappearance evidence and release prepare with disposable fixture.
No mount or unmount, physical USB, or raw device calls.
"""
import ctypes as C
import argparse,errno,os,subprocess,tempfile
from pathlib import Path
from test_atlas_vfat_exchange import P,GUARD,Result,OK
ROOT=Path(__file__).resolve().parents[1]
PRESENT,ABSENT,ALIAS,PATH_CONFLICT,IDENTITY_CHANGED,UNAVAILABLE,NAMESPACE_CHANGED,NOT_PREPARED,INVALID=range(9)
BUSY=13
ID,MAJ,MIN=42,8,17

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--mount-source",type=Path,default=ROOT/"Software/tools/atlas_vfat_mount.c");parser.add_argument("--source",type=Path,default=ROOT/"Software/tools/atlas_vfat_release.c")
    a=parser.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);lib=d/"release.so";tools=ROOT/"Software/tools"
        subprocess.run(["gcc","-std=c11","-O2","-Wall","-Wextra","-Werror","-fPIC","-shared","-I"+str(tools),str(a.mount_source),
                        str(tools/"atlas_vfat_exchange.c"),str(a.source),"-o",str(lib)],check=True)
        l=C.CDLL(str(lib))
        check=l.atlas_vfat_release_mountinfo_check;check.argtypes=[C.c_char_p,C.c_size_t,C.c_char_p,C.c_uint64,C.c_uint32,C.c_uint32];check.restype=C.c_int
        original=b"42 19 8:17 / /media/ATLAS rw,nosuid,nodev,noexec,relatime - vfat /dev/sdb1 rw\n"
        baseline=b"19 12 0:34 / / rw - overlay overlay rw\n43 19 0:35 / /tmp rw - tmpfs tmpfs rw\n"
        cases=0
        def chk(raw,result,path=b"/media/ATLAS",ID_=ID,maj=MAJ,min_=MIN):
            nonlocal cases
            got=check(raw,len(raw),path,ID_,maj,min_);assert got==result,(got,result,raw[:200]);cases+=1
        chk(baseline+original,PRESENT);chk(baseline,ABSENT)
        chk(baseline+original.replace(b"/media/ATLAS",b"/media/Atlas\\040USB"),PRESENT,b"/media/Atlas USB")
        chk(baseline+original.replace(b"/media/ATLAS",b"/media/Atlas\\134USB"),PRESENT,b"/media/Atlas\\USB")
        chk(baseline+original.replace(b"42 19",b"44 19").replace(b"/media/ATLAS",b"/mnt/other"),ALIAS)
        chk(baseline+original+original.replace(b"42 19",b"44 19").replace(b"/media/ATLAS",b"/mnt/other"),ALIAS)
        chk(baseline+original.replace(b"42 19",b"44 19").replace(b"8:17",b"8:18"),PATH_CONFLICT)
        chk(baseline+original.replace(b"42 19",b"44 19").replace(b"8:17",b"8:18").replace(b"/media/ATLAS",b"/media/ATLAS/SUB"),PATH_CONFLICT)
        chk(baseline+original.replace(b"42 19",b"44 19").replace(b"8:17",b"8:18").replace(b"/media/ATLAS",b"/media/ATLAS2"),ABSENT)
        chk(baseline+original.replace(b"/media/ATLAS",b"/media/OTHER"),IDENTITY_CHANGED)
        chk(baseline+original.replace(b"8:17",b"8:18"),IDENTITY_CHANGED)
        chk(baseline+original.replace(b" vfat ",b" exfat "),IDENTITY_CHANGED)
        chk(baseline+original.replace(b" / /media",b" /sub /media"),IDENTITY_CHANGED)
        chk(baseline+original.replace(b"rw,nosuid",b"ro,nosuid"),IDENTITY_CHANGED)
        chk(baseline+original.replace(b"nodev,",b""),IDENTITY_CHANGED)
        chk(baseline+original.replace(b" vfat /dev/sdb1 rw",b" vfat /dev/sdb1 ro"),IDENTITY_CHANGED)
        chk(baseline+original+original,UNAVAILABLE)
        chk(baseline+baseline,UNAVAILABLE)
        chk(baseline+b"44 19 8:17x / /mnt/other rw - vfat /dev/sdb1 rw\n",UNAVAILABLE)
        chk(baseline+b"44 19 invalid / /mnt/other rw - vfat /dev/sdb1 rw\n",UNAVAILABLE)
        chk(baseline+b"broken unrelated row\n",UNAVAILABLE)
        chk(baseline+b"44 19 0:36 / /media/ATLAS\\000CHILD rw - tmpfs x rw\n",UNAVAILABLE)
        chk(baseline+original.rstrip(b"\n"),UNAVAILABLE)
        chk(baseline+original.replace(b" vfat",b"\x00vfat"),UNAVAILABLE)
        chk(baseline+original.replace(b" - vfat",b" - - vfat"),UNAVAILABLE)
        chk(baseline+original.replace(b" - vfat",b" vfat"),UNAVAILABLE)
        chk(baseline+b"44 19 0:36 / /mnt/unrelated rw - tmpfs x rw\n",ABSENT)
        chk(baseline,INVALID,b"/")
        chk(baseline,INVALID,ID_=0)
        chk(b"",UNAVAILABLE)
        chk(original,UNAVAILABLE) # namespace root record must be present in complete evidence
        # Actual production admission cannot be manufactured with an
        # ordinary regular-directory exchange or a guessed mount object.
        openw=l.atlas_vfat_exchange_open_guarded;openw.argtypes=[C.c_int,GUARD,P,C.POINTER(P)];openw.restype=Result
        ready=C.CFUNCTYPE(C.c_int,P)
        prepare=l.atlas_vfat_exchange_prepare_release;prepare.argtypes=[C.POINTER(P),C.POINTER(P),ready,P,C.POINTER(P)];prepare.restype=Result
        close=l.atlas_vfat_exchange_close;close.argtypes=[P];close.restype=None
        observe=l.atlas_vfat_release_observe;observe.argtypes=[P];observe.restype=C.c_int
        pre=l.atlas_vfat_release_precheck;pre.argtypes=[P];pre.restype=C.c_int
        root=d/"ordinary";root.mkdir();fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY)
        @GUARD
        def guard(_,candidate):return 0 if os.fstat(candidate).st_ino==os.fstat(fd).st_ino else errno.ESTALE
        @ready
        def allowed(_):return 1
        v=P();assert openw(fd,guard,None,C.byref(v)).code==OK
        m=P(1);ticket=P(99)
        result=prepare(C.byref(m),C.byref(v),allowed,None,C.byref(ticket))
        assert result.code!=OK and m.value==1 and v and not ticket
        assert observe(None)==NOT_PREPARED and pre(None)==NOT_PREPARED
        close(v);os.close(fd)
        print(f"PASS {cases} independent release mountinfo cases and actual ordinary-directory/foreign-handle refusal")
if __name__=="__main__":main()
