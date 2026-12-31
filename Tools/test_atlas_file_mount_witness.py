"""Unprivileged Linux directory/mount witness; never mount or touch media."""
import argparse,ctypes as C,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OK,INVALID,ACCESS,CHANGED,READONLY,UNAVAILABLE=range(6)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--source",type=Path,default=ROOT/"Software/tools/atlas_file_mount_witness.c");a=p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);lib=d/"w.so"
        subprocess.run(["gcc","-std=c11","-O2","-Wall","-Wextra","-Werror","-fPIC","-shared","-I"+str(ROOT/"Software/tools"),str(a.source),"-o",str(lib)],check=True)
        l=C.CDLL(str(lib));ptr=C.c_void_p
        l.atlas_mount_witness_open.argtypes=[C.c_char_p,C.POINTER(ptr)];l.atlas_mount_witness_open.restype=C.c_int
        l.atlas_mount_witness_check.argtypes=[ptr];l.atlas_mount_witness_check.restype=C.c_int
        l.atlas_mount_witness_dup_fd.argtypes=[ptr];l.atlas_mount_witness_dup_fd.restype=C.c_int
        l.atlas_mount_witness_guard.argtypes=[ptr,C.c_int];l.atlas_mount_witness_guard.restype=C.c_int
        l.atlas_mount_witness_close.argtypes=[ptr];l.atlas_mount_witness_close.restype=None
        target=d/"volume";target.mkdir(mode=0o700)
        def openw(path,expect=OK):
            out=ptr();r=l.atlas_mount_witness_open(os.fsencode(path),C.byref(out))
            assert r==expect,(path,r,expect);assert bool(out)==(expect==OK)
            return out
        def chk(w,expect=OK):
            r=l.atlas_mount_witness_check(w);assert r==expect,(r,expect)
        w=openw(target)
        fd=l.atlas_mount_witness_dup_fd(w);assert fd>=0 and os.fstat(fd).st_ino==target.stat().st_ino
        assert not os.get_inheritable(fd);os.close(fd);chk(w)
        # Replacing a directory with a new one is not the same mount witness.
        old=d/"old";target.rename(old);target.mkdir(mode=0o700)
        chk(w,CHANGED);assert l.atlas_mount_witness_dup_fd(w)==-1
        target.rmdir();old.rename(target);chk(w,CHANGED);l.atlas_mount_witness_close(w)
        w=openw(target);chk(w);l.atlas_mount_witness_close(w)
        # Even a symlink to the same original inode cannot reauthorize.
        w=openw(target);target.rename(old);target.symlink_to(old,target_is_directory=True)
        chk(w,CHANGED);target.unlink();old.rename(target);chk(w,CHANGED);l.atlas_mount_witness_close(w)
        # Changed permissions revoke even with identical inode.
        w=openw(target);target.chmod(0o755);chk(w,ACCESS);target.chmod(0o700);chk(w,ACCESS);l.atlas_mount_witness_close(w)
        # No path walks through symlinks or traversal components.
        link=d/"link";link.symlink_to(target,target_is_directory=True)
        openw(link,ACCESS)
        sub=target/"sub";sub.mkdir(mode=0o700)
        openw(link/"sub",ACCESS)
        openw(str(target)+"/../volume",INVALID)
        openw(str(target)+"/./sub",INVALID)
        openw("volume",INVALID);openw("/",INVALID)
        openw(str(target)+"/",INVALID)
        regular=d/"data";regular.write_bytes(b"fixture");openw(regular,ACCESS)
        target.chmod(0o755);openw(target,ACCESS);target.chmod(0o700)
        # Existing open descriptor stays pinned; check denies missing path.
        w=openw(sub);sub.rmdir();chk(w,CHANGED);sub.mkdir(mode=0o700);chk(w,CHANGED);l.atlas_mount_witness_close(w)
        # A different valid directory on the same filesystem is not the pinned FD.
        w=openw(target)
        fd=os.open(sub,os.O_RDONLY|os.O_DIRECTORY)
        assert l.atlas_mount_witness_guard(w,fd)!=0
        os.close(fd);chk(w,CHANGED);l.atlas_mount_witness_close(w)
        print("PASS 8 mount-witness groups: identity, FD, sticky revoke, symlink, permissions, path syntax, missing/recreated, wrong FD")
if __name__=="__main__":main()
