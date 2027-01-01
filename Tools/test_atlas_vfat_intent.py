"""One immutable trusted internal transaction record. No actual removable media."""
import argparse, ctypes as C, errno, fcntl, hashlib, os, subprocess,tempfile
from pathlib import Path
from test_atlas_vfat_exchange import ROOT,P,GUARD,MAX
from test_atlas_vfat_recovery_digest import Identity
OK,INVALID,BUSY,LOST,IO,EXISTS,CORRUPT,MISMATCH,UNCERTAIN,NOT_FOUND=range(10)
class Intent(C.Structure):
    _fields_=[('transaction',C.c_uint8*16),('volume_receipt',C.c_uint8*32),('name',C.c_char*13),('old',Identity),('new_content',Identity)]
MARKER='INTENT.AVI'
def record(name=b'PC.TXT',old=b'old content',new=b'new content'):
    return Intent((C.c_uint8*16)(*range(1,17)),(C.c_uint8*32)(*range(1,33)),name,Identity.of(old),Identity.of(new))
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=ROOT/'Software/tools/atlas_vfat_intent.c');a=ap.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);so=d/'intent.so';p=ROOT/'Software/tools'
        subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC','-I'+str(p),*[str(v) for v in (a.source,) if v.exists()], '-lcrypto','-o',str(so)],check=True)
        lib=C.CDLL(str(so));create=getattr(lib,'atlas_vfat_intent_create_guarded',None);read=getattr(lib,'atlas_vfat_intent_read_guarded',None)
        assert create and read,'durable intent API is missing'
        create.argtypes=[C.c_int,GUARD,P,C.POINTER(Intent)];create.restype=C.c_int
        read.argtypes=[C.c_int,GUARD,P,P,P,C.POINTER(Intent)];read.restype=C.c_int
        class Fixture:
            def __init__(self,name,mode=0o700):
                self.root=d/name;self.root.mkdir(mode=mode);self.marker=self.root/MARKER;self.calls=0;self.trigger=None
                self.fd=os.open(self.root,os.O_RDONLY|os.O_DIRECTORY)
                @GUARD
                def gate(_,fd):
                    self.calls+=1
                    try:
                        f=os.fstat(fd);s=self.root.stat()
                        if (f.st_dev,f.st_ino)!=(s.st_dev,s.st_ino):return errno.ESTALE
                        return self.trigger(self.calls) if self.trigger else 0
                    except OSError:return errno.ESTALE
                self.guard=gate
            def create(self,i):return create(self.fd,self.guard,None,C.byref(i))
            def read(self,i):
                out=Intent();C.memset(C.byref(out),0xa5,C.sizeof(out))
                code=read(self.fd,self.guard,None,i.transaction,i.volume_receipt,C.byref(out))
                if code:assert bytes(out)==bytes(C.sizeof(out)),(code,bytes(out))
                return code,out
            def close(self):os.close(self.fd)
        f=Fixture('normal');i=record();assert f.create(i)==OK
        raw=f.marker.read_bytes();assert len(raw)==184 and raw[:8]==b'ATVFI1\x00\x00'
        assert hashlib.sha256(raw[:-32]).digest()==raw[-32:]
        assert (f.marker.stat().st_mode&0o7777)==0o600
        os.utime(f.marker,ns=(1_000_000_000,f.marker.stat().st_mtime_ns));os.utime(f.root,ns=(1_000_000_000,f.root.stat().st_mtime_ns));atimes=[x.stat().st_atime_ns for x in (f.marker,f.root)]
        code,out=f.read(i);assert code==OK and bytes(out)==bytes(i)
        assert [x.stat().st_atime_ns for x in (f.marker,f.root)]==atimes
        assert f.create(record(new=b'different'))==EXISTS and f.marker.read_bytes()==raw
        i.transaction[0]^=1;assert f.read(i)[0]==MISMATCH;i.transaction[0]^=1
        i.volume_receipt[0]^=1;assert f.read(i)[0]==MISMATCH;i.volume_receipt[0]^=1
        f.close();f.fd=os.open(f.root,os.O_RDONLY|os.O_DIRECTORY);assert f.read(i)[0]==OK;f.close()
        for name in (b'../A',b'ATLASNEW.TMP',b'ATLASOLD.BAK',b'CON.TXT',b'lower.txt',b'',b'ABCDEFGHI.TXT',b'A.'):
            f=Fixture('bad'+str(name.hex()));assert f.create(record(name))==INVALID and not list(f.root.iterdir());f.close()
        f=Fixture('empty');i=record(old=b'',new=b'');assert f.create(i)==OK and f.read(i)[0]==OK;f.close()
        f=Fixture('limit');i=record();i.old.size=MAX+1;assert f.create(i)==INVALID and not f.marker.exists();f.close()
        f=Fixture('id0');i=record();i.transaction=(C.c_uint8*16)();assert f.create(i)==INVALID;f.close()
        f=Fixture('receipt0');i=record();i.volume_receipt=(C.c_uint8*32)();assert f.create(i)==INVALID;f.close()
        f=Fixture('empty-dir');i=record();assert f.read(i)[0]==NOT_FOUND;f.close()
        f=Fixture('nonempty');(f.root/'other').write_bytes(b'preserve');assert f.create(record())==EXISTS;f.close()
        f=Fixture('perm',0o755);assert f.create(record())==INVALID;f.close()
        f=Fixture('locked');lock=os.open(f.root,os.O_RDONLY|os.O_DIRECTORY);fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);assert f.create(record())==BUSY and f.read(record())[0]==BUSY;os.close(lock);f.close()
        for k,change in [('truncate',lambda b:b[:-1]),('extra',lambda b:b+b'X'),('tamper',lambda b:b[:70]+bytes([b[70]^1])+b[71:]),('version',lambda b:b'BADVERSN'+b[8:]),('rehashed-reserved',lambda b: (lambda x:x+hashlib.sha256(x).digest())(b[:150]+b'XX'))]:
            f=Fixture(k);f.marker.write_bytes(change(raw));f.marker.chmod(0o600);assert f.read(record())[0]==CORRUPT,k;assert f.create(record())==EXISTS;f.close()
        f=Fixture('symlink');f.marker.symlink_to(d/'normal'/MARKER);assert f.read(record())[0]==CORRUPT and f.create(record())==EXISTS;f.close()
        f=Fixture('fifo');os.mkfifo(f.marker,0o600);assert f.read(record())[0]==CORRUPT;f.close()
        f=Fixture('hardlink');os.link(d/'normal'/MARKER,f.marker);assert f.read(record())[0]==CORRUPT;f.close()
        f=Fixture('racing-name')
        def racer(n):
            if n==6:f.marker.write_bytes(b'competitor must survive')
            return 0
        f.trigger=racer;assert f.create(record())==EXISTS and f.marker.read_bytes()==b'competitor must survive';f.close()
        f=Fixture('loss-before');f.trigger=lambda n:errno.ESTALE;assert f.create(record())==LOST and not f.marker.exists();f.close()
        f=Fixture('loss-after');f.trigger=lambda n:errno.ESTALE if f.marker.exists() else 0;assert f.create(record())==UNCERTAIN and f.marker.exists();f.trigger=None;assert f.create(record())==EXISTS;f.close()
        f=Fixture('loss-read');assert f.create(record())==OK;f.trigger=lambda n:errno.ESTALE;assert f.read(record())[0]==LOST;f.close()
        print('PASS 30 durable intent groups: exact immutable wire, reopen, wrong identity, malformed records, locks, guards')
if __name__=='__main__':main()
