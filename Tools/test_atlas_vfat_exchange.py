"""Guarded file exchange on disposable Linux regular-directory fixtures.

The test-only trusted callback models mount loss and competing publication.
It does not establish a vfat mount or touch any actual removable device.
"""
import argparse
import ctypes as C
import errno
import os
from pathlib import Path
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
OK,INVALID,LOST,UNSUPPORTED,NOT_FOUND,EXISTS,READONLY,IO,LIMIT,UNKNOWN,RECOVERY=range(11)
MAX=4*1024*1024
TEMP="ATLASNEW.TMP"
P=C.c_void_p
GUARD=C.CFUNCTYPE(C.c_int,P,C.c_int)
class Result(C.Structure):
    _fields_=[("code",C.c_int),("error",C.c_int),("phase",C.c_int)]
class Entry(C.Structure):
    _fields_=[("name",C.c_char*13),("size",C.c_uint32)]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,default=ROOT/"Software/tools/atlas_vfat_exchange.c")
    a=parser.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td); so=d/"exchange.so"
        subprocess.run(["gcc","-std=c11","-O2","-Wall","-Wextra","-Werror","-fPIC","-shared",
                        "-I"+str(ROOT/"Software/tools"),str(a.source),
                        str(ROOT/"Software/tools/atlas_vfat_mount.c"),"-o",str(so)],check=True)
        l=C.CDLL(str(so))
        signatures={
            "open_guarded":([C.c_int,GUARD,P,C.POINTER(P)],Result),
            "list":([P,C.POINTER(Entry),C.c_size_t,C.POINTER(C.c_size_t)],Result),
            "read":([P,C.c_char_p,P,C.c_size_t,C.POINTER(C.c_size_t)],Result),
            "create":([P,C.c_char_p,P,C.c_size_t],Result),
            "prepare_eject":([P],Result),"close":([P],None)}
        for name,(args,result) in signatures.items():
            f=getattr(l,"atlas_vfat_exchange_"+name);f.argtypes=args;f.restype=result
        def call(name,*args):
            return getattr(l,"atlas_vfat_exchange_"+name)(*args)
        cases=0
        def ck(res,code):
            assert res.code==code,(res.code,code,res.error,res.phase)
            assert res.phase>=0
        class Volume:
            def __init__(self,name):
                self.root=d/name;self.root.mkdir();self.fd=os.open(self.root,os.O_RDONLY|os.O_DIRECTORY)
                self.stat=os.fstat(self.fd);self.handle=P();self.trigger=None;self.calls=0
                @GUARD
                def guard(_,fd):
                    self.calls+=1
                    try:
                        s=os.fstat(fd);r=self.root.stat()
                        if (s.st_dev,s.st_ino)!=(self.stat.st_dev,self.stat.st_ino) or (r.st_dev,r.st_ino)!=(s.st_dev,s.st_ino):
                            return errno.ESTALE
                        return self.trigger(self.root) if self.trigger else 0
                    except OSError:
                        return errno.ESTALE
                self.guard=guard
            def open(self,code=OK):
                ck(call("open_guarded",self.fd,self.guard,None,C.byref(self.handle)),code)
                assert bool(self.handle)==(code==OK)
            def close(self):
                call("close",self.handle);self.handle=P();os.close(self.fd)
            def create(self,name,data,code=OK):
                ck(call("create",self.handle,name,data,len(data)),code)
            def read(self,name,data,code=OK,capacity=MAX):
                buf=C.create_string_buffer(b"\x7f"*capacity,capacity)
                n=C.c_size_t(123)
                ck(call("read",self.handle,name,buf,capacity,C.byref(n)),code)
                if code==OK: assert n.value==len(data) and buf.raw[:n.value]==data
                else: assert n.value==0 and buf.raw==b"\x7f"*capacity
            def names(self,expected,code=OK,cap=256):
                entries=(Entry*256)();n=C.c_size_t(123)
                ck(call("list",self.handle,entries,cap,C.byref(n)),code)
                if code==OK:
                    assert [(entries[i].name,entries[i].size) for i in range(n.value)]==expected
                else: assert n.value==0
        v=Volume("happy")
        (v.root/"readme.txt").write_bytes(b"hello")
        v.open();v.names([(b"README.TXT",5)])
        v.read(b"ReadMe.TxT",b"hello")
        v.read(b"MISSING.TXT",b"",NOT_FOUND)
        v.read(b"README.TXT",b"",LIMIT,4)
        v.create(b"new.bas",b"PRINT 42")
        v.create(b"EMPTY",b"")
        data=(bytes(range(256))*16384)
        v.create(b"BIG.BIN",data);v.read(b"BIG.BIN",data)
        assert (v.root/"NEW.BAS").read_bytes()==b"PRINT 42"
        assert not (v.root/TEMP).exists()
        v.names([(b"BIG.BIN",MAX),(b"EMPTY",0),(b"NEW.BAS",8),(b"README.TXT",5)])
        v.names([],LIMIT,1)
        v.create(b"README.TXT",b"overwrite",EXISTS)
        assert (v.root/"readme.txt").read_bytes()==b"hello"
        for name in (b"../X",b"/X",b"A B",b"NINECHARS.TXT",b"A.LONG",b"A.",b"ATLASNEW.TMP",b"CON",b"LPT1.TXT"):
            v.create(name,b"x",INVALID)
        v.create(b"TOOBIG",data+b"x",LIMIT)
        ck(call("prepare_eject",v.handle),OK)
        v.create(b"AFTER",b"a",LOST);v.read(b"EMPTY",b"",LOST);v.close();cases+=1
        for kind,name in (("subdir","SUB"),("symlink","LINK"),("long","a long filename.txt"),
                          ("duplicate","DUP"),("large","LARGE.BIN"),("hardlink","HARD"),("fifo","PIPE")):
            v=Volume(kind)
            (v.root/"ORIGINAL").write_bytes(b"keep")
            p=v.root/name
            if kind=="subdir": p.mkdir()
            elif kind=="symlink":p.symlink_to(v.root/"ORIGINAL")
            elif kind=="long":p.write_bytes(b"x")
            elif kind=="duplicate":p.write_bytes(b"x");(v.root/"dup").write_bytes(b"y")
            elif kind=="large":
                with p.open("wb") as f:f.truncate(MAX+1)
            elif kind=="hardlink":os.link(v.root/"ORIGINAL",p)
            else:os.mkfifo(p)
            v.open(UNSUPPORTED);assert (v.root/"ORIGINAL").read_bytes()==b"keep";v.close();cases+=1
        v=Volume("oldtemp");(v.root/TEMP).write_bytes(b"unresolved")
        v.open(RECOVERY);assert (v.root/TEMP).read_bytes()==b"unresolved";v.close();cases+=1
        v=Volume("too-many")
        for i in range(257):(v.root/f"F{i:03}").write_bytes(b"")
        v.open(LIMIT);v.close();cases+=1
        v=Volume("full")
        for i in range(256):(v.root/f"F{i:03}").write_bytes(b"")
        v.open();v.create(b"EXTRA",b"x",LIMIT);assert len(list(v.root.iterdir()))==256;v.close();cases+=1
        v=Volume("lost-before");v.open()
        v.trigger=lambda _:errno.ESTALE
        v.create(b"NEW",b"x",LOST);assert not list(v.root.iterdir())
        v.trigger=None;v.create(b"NEW",b"x",LOST);v.close();cases+=1
        v=Volume("readonly");v.open()
        v.trigger=lambda _:errno.EROFS
        v.create(b"NEW",b"x",READONLY);assert not list(v.root.iterdir());v.close();cases+=1
        v=Volume("lost-stage");v.open()
        v.trigger=lambda root:errno.ESTALE if (root/TEMP).exists() else 0
        v.create(b"NEW",b"hello",RECOVERY)
        assert (v.root/TEMP).exists() and not (v.root/"NEW").exists()
        v.trigger=None;v.create(b"NEW",b"x",LOST);v.close();cases+=1
        v=Volume("race");v.open()
        def competitor(root):
            if (root/TEMP).exists() and not (root/"NEW").exists():
                (root/"NEW").write_bytes(b"external")
            return 0
        v.trigger=competitor;v.create(b"NEW",b"ours",EXISTS)
        assert (v.root/"NEW").read_bytes()==b"external" and not (v.root/TEMP).exists()
        v.close();cases+=1
        v=Volume("lost-after");v.open()
        v.trigger=lambda root:errno.ESTALE if (root/"NEW").exists() else 0
        v.create(b"NEW",b"bytes",UNKNOWN)
        assert (v.root/"NEW").read_bytes()==b"bytes" and not (v.root/TEMP).exists()
        v.trigger=None;v.create(b"OTHER",b"x",LOST);v.close();cases+=1
        v=Volume("read-loss");(v.root/"READ").write_bytes(data);v.open()
        start=v.calls
        v.trigger=lambda _:errno.ESTALE if v.calls>start+6 else 0
        v.read(b"READ",b"",LOST);v.close();cases+=1
        v=Volume("root-swap");v.open()
        original=v.root.with_suffix(".old");v.root.rename(original);v.root.mkdir()
        v.create(b"NEW",b"x",LOST)
        assert not list(v.root.iterdir()) and not list(original.iterdir())
        v.close();cases+=1
        v=Volume("late-temp");v.open()
        (v.root/TEMP).write_bytes(b"unresolved")
        v.names([],RECOVERY)
        (v.root/TEMP).unlink()
        v.create(b"NEW",b"x",LOST);v.close();cases+=1
        v=Volume("late-temp-eject");v.open()
        (v.root/TEMP).write_bytes(b"unresolved")
        ck(call("prepare_eject",v.handle),RECOVERY)
        assert (v.root/TEMP).read_bytes()==b"unresolved";v.close();cases+=1
        v=Volume("corrupt-stage");v.open()
        def corrupt(root):
            if (root/TEMP).exists() and (root/TEMP).stat().st_size==5:
                (root/TEMP).write_bytes(b"wrong")
            return 0
        v.trigger=corrupt
        v.create(b"NEW",b"bytes",IO)
        assert not list(v.root.iterdir());v.close();cases+=1
        print(f"PASS {cases} real POSIX fixture groups (4 MiB read/write, no-replace, staged/uncertain/lost/eject cases); live vfat remains untested")

if __name__=="__main__":main()
