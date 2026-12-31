"""Read-only Linux vfat mount admission: synthetic mountinfo and real negative paths.
No mounting, raw devices, USB media, or privileged operations.
"""
import argparse
import ctypes as C
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
OK, INVALID, ACCESS, CHANGED, READONLY, UNAVAILABLE, WRONG_FS, UNSAFE = range(8)
ID, MAJOR, MINOR = 42, 8, 17

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, default=ROOT/"Software/tools/atlas_vfat_mount.c")
    a = p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        lib = Path(td)/"test.so"
        subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
                        "-fPIC", "-shared", "-I"+str(ROOT/"Software/tools"), str(a.source),
                        "-o", str(lib)], check=True)
        l = C.CDLL(str(lib))
        ptr = C.c_void_p
        parse = l.atlas_vfat_mountinfo_check
        parse.argtypes = [C.c_char_p, C.c_size_t, C.c_char_p, C.c_uint64, C.c_uint32, C.c_uint32]
        parse.restype = C.c_int
        line = b"42 19 8:17 / /media/ATLAS rw,nosuid,nodev,noexec relatime shared:2 - vfat /dev/sdb1 rw,fmask=0077,dmask=0077\n"
        # relatime is a per-mount option, not an optional field.
        line = line.replace(b"noexec relatime", b"noexec,relatime")
        other = b"43 19 0:34 / /tmp rw - tmpfs tmpfs rw\n"
        cases=0
        def chk(raw, expected=OK, path=b"/media/ATLAS", ident=ID, major=MAJOR, minor=MINOR):
            nonlocal cases
            cases+=1
            got = parse(raw, len(raw), path, ident, major, minor)
            assert got == expected, (got, expected, raw[:200])
        chk(line)
        chk(other + line + other.replace(b"43 ", b"44 ", 1))
        chk(line.replace(b"/media/ATLAS", b"/media/Atlas\\040USB"), path=b"/media/Atlas USB")
        chk(line.replace(b"/media/ATLAS", b"/media/Atlas\\134USB"), path=b"/media/Atlas\\USB")
        chk(line.replace(b"/media/ATLAS", b"/media/Atlas\\011USB"), path=b"/media/Atlas\tUSB")
        chk(line.replace(b"/media/ATLAS", b"/media/Atlas\\012USB"), path=b"/media/Atlas\nUSB")
        chk(line, CHANGED, ident=43)
        chk(line, CHANGED, major=9)
        chk(line, CHANGED, minor=18)
        chk(line, CHANGED, path=b"/media/OTHER")
        chk(line.replace(b" / /media", b" /subdir /media"), CHANGED)
        chk(line.replace(b"rw,nosuid", b"ro,nosuid"), READONLY)
        chk(line.replace(b"rw,fmask", b"ro,fmask"), READONLY)
        chk(line.replace(b"rw,nosuid", b"rw,ro,nosuid"), READONLY)
        chk(line.replace(b"nosuid,", b""), UNSAFE)
        chk(line.replace(b"nodev,", b""), UNSAFE)
        chk(line.replace(b"noexec,", b""), UNSAFE)
        chk(line.replace(b" vfat ", b" ext4 "), WRONG_FS)
        chk(line.replace(b" vfat ", b" exfat "), WRONG_FS)
        chk(line + line, UNAVAILABLE)
        chk(line.replace(b"8:17", b"8:17x"), UNAVAILABLE)
        chk(line.replace(b"42 19", b"42x 19"), UNAVAILABLE)
        chk(line.replace(b"42 19", b"18446744073709551616 19"), UNAVAILABLE)
        chk(line.replace(b" - vfat", b" vfat"), UNAVAILABLE)
        chk(line.replace(b" - vfat", b" - - vfat"), UNAVAILABLE)
        chk(line.replace(b"/media/ATLAS", b"/media/Atlas\\000USB"), UNAVAILABLE)
        chk(line.replace(b"/media/ATLAS", b"/media/Atlas\\777USB"), UNAVAILABLE)
        chk(line.replace(b"/media/ATLAS", b"/media/Atlas\\04"), UNAVAILABLE)
        chk(line.replace(b"rw,fmask", b"junk,fmask"), UNAVAILABLE)
        chk(line.rstrip(b"\n"), UNAVAILABLE)
        chk(line.replace(b"vfat", b"vfat\x00"), UNAVAILABLE)
        chk(line.replace(b"shared:2", b"X"*8193), UNAVAILABLE)
        chk(b"", UNAVAILABLE)
        chk(line, INVALID, ident=0)
        # Production admission over actual Linux paths must refuse ordinary dirs
        # even if supplied the correct observed fdinfo mount ID and st_dev.
        openw = l.atlas_vfat_mount_open
        openw.argtypes=[C.c_char_p,C.c_uint64,C.c_uint32,C.c_uint32,C.POINTER(ptr)]
        openw.restype=C.c_int
        folder=Path(td)/"ordinary";folder.mkdir()
        fd=os.open(folder,os.O_RDONLY|os.O_DIRECTORY)
        info=Path(f"/proc/self/fdinfo/{fd}").read_text()
        mount_id=int(next(s.split(":")[1] for s in info.splitlines() if s.startswith("mnt_id:")))
        dev=os.fstat(fd).st_dev;os.close(fd);maj,minr=os.major(dev),os.minor(dev)
        def op(path, expecting):
            out=ptr()
            got=openw(os.fsencode(path),mount_id,maj,minr,C.byref(out))
            assert got==expecting and not out,(path,got,expecting)
        op(folder,WRONG_FS)
        link=Path(td)/"link"; link.symlink_to(folder)
        op(link,ACCESS)
        op(str(folder)+"/../ordinary",INVALID)
        op(str(folder)+"/",INVALID)
        op("/",INVALID)
        op("relative",INVALID)
        op(Path(td)/"missing",ACCESS)
        print(f"PASS {cases} mountinfo fixture cases and 7 live ordinary-path rejection cases; no actual vfat mount used")
if __name__=="__main__": main()
