"""Digest-only read-only vfat observations from persisted length/SHA records."""
import argparse, ctypes as C, errno, hashlib, os, subprocess, tempfile
from pathlib import Path
from test_atlas_vfat_exchange import ROOT,P,GUARD,Result,OK,INVALID,LOST,LIMIT,IO,TEMP,MAX
from test_atlas_vfat_recovery_inspect import Report, BACKUP, UNKNOWN, OLD_ONLY, STAGE_NEW, BACKUP_OLD, NEW_BACKUP, NEW_ONLY, EQUIVALENT
class Identity(C.Structure):
    _fields_=[('size',C.c_uint32),('digest',C.c_uint8*32)]
    @classmethod
    def of(cls,b):return cls(len(b),(C.c_uint8*32).from_buffer_copy(hashlib.sha256(b).digest()))
def main():
    parser=argparse.ArgumentParser();parser.add_argument("--source",type=Path,default=ROOT/"Software/tools/atlas_vfat_recovery_digest.c");args=parser.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);so=d/'digest.so';base=ROOT/'Software/tools'
        sources=[base/'atlas_vfat_exchange.c',base/'atlas_vfat_mount.c',args.source]
        # On the red run, build existing code; absence of the required entry is the expected failure.
        subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC','-I'+str(base),*[str(p) for p in sources if p.exists()],'-lcrypto','-o',str(so)],check=True)
        lib=C.CDLL(str(so));f=getattr(lib,'atlas_vfat_recovery_inspect_digest_guarded',None)
        assert f is not None,'digest-only recovery inspector is missing'
        f.argtypes=[C.c_int,GUARD,P,C.c_char_p,C.POINTER(Identity),C.POINTER(Identity),C.POINTER(Report)];f.restype=Result
        o=b'old content';n=b'new content';x=None
        cases=[(o,x,x,OLD_ONLY),(o,n,x,STAGE_NEW),(x,n,o,BACKUP_OLD),(n,x,o,NEW_BACKUP),(n,x,x,NEW_ONLY),(b'bad content',n,o,UNKNOWN),(n,x,b'bad content',UNKNOWN),(x,x,x,UNKNOWN),(n,n,o,UNKNOWN)]
        def run(idx,vals,old,new,name=b'OLD.TXT',fault=None):
            root=d/str(idx);root.mkdir();fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY)
            for k,v in zip(('old.txt',TEMP,BACKUP),vals):
                if v is not None:(root/k).write_bytes(v)
            paths=[root,*root.iterdir()]
            for path in paths:os.utime(path,ns=(1_000_000_000,path.stat().st_mtime_ns))
            atime=[p.stat().st_atime_ns for p in paths];calls=0
            @GUARD
            def guard(_,ffd):
                nonlocal calls
                calls+=1
                return fault(calls,root) if fault else 0
            report=Report();C.memset(C.byref(report),0xa5,C.sizeof(report))
            try:
                z=f(fd,guard,None,name,C.byref(old) if old else None,C.byref(new) if new else None,C.byref(report))
                if fault is None:assert [p.stat().st_atime_ns for p in paths]==atime
                if z.code:assert bytes(report)==bytes(C.sizeof(report))
                return z,report
            finally:os.close(fd)
        for i,(a,b,c,state) in enumerate(cases):
            z,r=run(i,(a,b,c),Identity.of(o),Identity.of(n));assert (z.code,r.state)==(OK,state),(i,z.code,r.state)
            for item,v in zip((r.target,r.stage,r.backup),(a,b,c)):
                assert item.present==int(v is not None) and item.size==(len(v) if v is not None else 0)
                assert item.match==((1 if v==o else 0)|(2 if v==n else 0))
        for i,old,new,vals,state in [('empty',b'',n,(b'',x,x),OLD_ONLY),('same',o,o,(o,x,x),EQUIVALENT),('large',b'a'*MAX,b'b'*MAX,(b'b'*MAX,x,b'a'*MAX),NEW_BACKUP)]:
            z,r=run(i,vals,Identity.of(old),Identity.of(new));assert (z.code,r.state)==(OK,state)
        z,_=run('invalid',(o,x,x),None,Identity.of(n));assert z.code==INVALID
        z,_=run('name',(o,x,x),Identity.of(o),Identity.of(n),b'../outside');assert z.code==INVALID
        old=Identity.of(o);old.size=MAX+1;z,_=run('limit',(o,x,x),old,Identity.of(n));assert z.code==LIMIT
        z,_=run('lost',(o,n,x),Identity.of(o),Identity.of(n),fault=lambda i,p:errno.ESTALE if i==14 else 0);assert z.code==LOST
        def race(i,p):
            if i==8:(p/TEMP).write_bytes(b'changed content')
            return 0
        z,_=run('changed',(o,n,x),Identity.of(o),Identity.of(n),fault=race);assert z.code==IO
        print('PASS 17 digest-only classification, bounded size, identity and race groups')
if __name__=='__main__':main()
