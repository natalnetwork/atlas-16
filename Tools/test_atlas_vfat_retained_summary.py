"""Read-only internal intent summary, deliberately without volume authority."""
import ctypes as C
import errno, fcntl, hashlib, os, subprocess, tempfile
from pathlib import Path
from test_atlas_vfat_intent import ROOT,Intent,record,MARKER,OK,INVALID,BUSY,LOST,CORRUPT,NOT_FOUND,GUARD,P
from test_atlas_vfat_new_intent import NewIntent,Identity

class Summary(C.Structure):
    _fields_=[('profile',C.c_uint32),('name',C.c_char*13),('old_size',C.c_uint32),
              ('new_size',C.c_uint32),('old_digest',C.c_uint8*32),('new_digest',C.c_uint8*32)]

def main():
    with tempfile.TemporaryDirectory() as td:
        d=Path(td); p=ROOT/'Software/tools'; so=d/'intent.so'
        subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC',
                        '-I'+str(p),str(p/'atlas_vfat_intent.c'),'-lcrypto','-o',str(so)],check=True)
        l=C.CDLL(str(so))
        inspect=getattr(l,'atlas_vfat_intent_summary_guarded',None)
        assert inspect is not None, 'missing observation-only retained summary API'
        inspect.argtypes=[C.c_int,GUARD,P,C.POINTER(Summary)]; inspect.restype=C.c_int
        old=l.atlas_vfat_intent_create_guarded; old.argtypes=[C.c_int,GUARD,P,C.POINTER(Intent)]
        new=l.atlas_vfat_new_intent_create_guarded; new.argtypes=[C.c_int,GUARD,P,C.POINTER(NewIntent)]
        count=0
        def case(name,raw=None,expected=OK,profile=0,mode=0o700,guard_fail=0,lock=False,extra=False,link=None):
            nonlocal count
            root=d/name;root.mkdir(mode=mode);marker=root/MARKER
            if raw is not None:marker.write_bytes(raw);marker.chmod(0o600)
            if extra:(root/'extra').write_bytes(b'preserve')
            if link=='symlink':marker.symlink_to(d/'replace'/MARKER)
            if link=='hardlink':os.link(d/'replace'/MARKER,marker)
            if link=='fifo':os.mkfifo(marker,0o600)
            fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY);calls=0
            @GUARD
            def guard(_,given):
                nonlocal calls
                calls+=1
                return errno.ESTALE if calls==guard_fail or (os.fstat(given).st_ino!=root.stat().st_ino) else 0
            if profile and raw is None:
                i=record(old=b'old content',new=b'new content')
                if profile==1:assert old(fd,guard,None,C.byref(i))==OK
                else:
                    n=NewIntent();n.transaction[:]=i.transaction[:];n.volume_receipt[:]=i.volume_receipt[:]
                    n.name=i.name;n.new_content.size=i.new_content.size;n.new_content.digest[:]=i.new_content.digest[:]
                    assert new(fd,guard,None,C.byref(n))==OK
                calls=0
            if lock:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            regular=marker.is_file() and not marker.is_symlink()
            before=marker.read_bytes() if regular else None
            if regular:os.utime(marker,ns=(1_000_000_000,marker.stat().st_mtime_ns))
            os.utime(root,ns=(1_000_000_000,root.stat().st_mtime_ns))
            times=(root.stat().st_atime_ns,marker.stat().st_atime_ns if regular else None)
            out=Summary();C.memset(C.byref(out),0xa5,C.sizeof(out))
            rc=inspect(fd,guard,None,C.byref(out));assert rc==expected,(name,rc,expected)
            assert root.stat().st_atime_ns==times[0],name
            if regular:
                assert marker.stat().st_atime_ns==times[1] and marker.read_bytes()==before,name
            if expected==OK:
                assert out.profile==profile and out.name==b'PC.TXT'
                assert out.new_size==11 and bytes(out.new_digest)==hashlib.sha256(b'new content').digest()
                assert out.old_size==(11 if profile==1 else 0)
                assert bytes(out.old_digest)==(hashlib.sha256(b'old content').digest() if profile==1 else bytes(32))
                assert bytes(range(1,17)) not in bytes(out) and bytes(range(1,33)) not in bytes(out)
            else:assert bytes(out)==bytes(C.sizeof(out)),name
            os.close(fd);count+=1
            return before
        raw=case('replace',profile=1);raw2=case('create',profile=2)
        case('missing',expected=NOT_FOUND);case('mode',raw,INVALID,mode=0o755)
        case('lock',raw,BUSY,lock=True);case('unrelated',raw,CORRUPT,extra=True)
        case('symlink',expected=CORRUPT,link='symlink')
        case('hardlink',expected=CORRUPT,link='hardlink')
        case('fifo',expected=CORRUPT,link='fifo')
        for n in range(1,10):case('guard'+str(n),raw,LOST,guard_fail=n)
        for n,wire in enumerate((raw,raw2)):
            for offset in range(184):
                bad=bytearray(wire);bad[offset]^=1
                case(f'flip{n}-{offset}',bad,CORRUPT)
            for offset in (0,5,56,141,151):
                bad=bytearray(wire);bad[offset]=0xff;bad[152:]=hashlib.sha256(bad[:152]).digest()
                case(f'rehash{n}-{offset}',bad,CORRUPT)
            case(f'short{n}',wire[:-1],CORRUPT);case(f'long{n}',wire+b'x',CORRUPT)
        bad=bytearray(raw2);bad[69]=1;bad[152:]=hashlib.sha256(bad[:152]).digest()
        case('create-old-field',bad,CORRUPT)
        print(f'PASS {count} internal intent summary cases; no external receipt/transaction output, no record modification')
if __name__=='__main__':main()
