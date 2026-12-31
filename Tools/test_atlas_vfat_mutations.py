"""Compile negative changes to prove the vfat admission/exchange tests discriminate."""
import subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MOUNT={
    "bind-subdir":('||strcmp(decoded_root,"/")',''),
    "wrong-type":('else if(strcmp(fs,"vfat"))result=AVM_WRONG_FS;',''),
    "no-device-id":('devmaj!=maj||devmin!=min||','((void)maj,(void)min,0)||'),
    "super-ro":('||option(super,"ro")',''),
    "no-exec-guard":('||!option(mount,"noexec")',''),
    "symlinks":('openat(fd,part,O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW)','openat(fd,part,O_RDONLY|O_DIRECTORY|O_CLOEXEC)'),
    "duplicate-id":('if(++found!=1)return AVM_UNAVAILABLE;','(void)++found;'),
}
EXCHANGE={
    "open-unpinned":('openat(v->fd,name,O_PATH|O_CLOEXEC|O_NOFOLLOW)','openat(v->fd,name,O_RDONLY|O_NONBLOCK|O_CLOEXEC|O_NOFOLLOW)'),
    "no-root-guard":('int e=v->guard(v->ctx,v->fd);','int e=0;'),
    "replace-existing":('v->fd,key,RENAME_NOREPLACE)','v->fd,key,0)'),
    "no-stage-readback":('z=verify_named(v,TEMP_NAME,&st,data,n,AVX_READBACK);','z=gate(v,AVX_READBACK);'),
    "no-sticky-unknown":('v->stopped=1;return r(AVX_UNKNOWN,why.error,why.phase);','(void)v;return r(AVX_UNKNOWN,why.error,why.phase);'),
    "cleanup-after-loss":('if(z.code||!st||','if((void)z, !st||'),
    "unresolved-temp-resume":('if(!strcmp(name,TEMP_NAME)){v->stopped=1;','if(!strcmp(name,TEMP_NAME)){'),
    "partial-read-length":('*count=0;char key[13];','char key[13];'),
}
def main():
    with tempfile.TemporaryDirectory() as td:
        for unit,mutations in [("mount",MOUNT),("exchange",EXCHANGE)]:
            src=(ROOT/"Software/tools"/f"atlas_vfat_{unit}.c").read_text()
            for name,(before,after) in mutations.items():
                assert src.count(before)==1,(name,src.count(before))
                path=Path(td)/(name+".c");path.write_text(src.replace(before,after,1))
                test=unit+"_faults" if name in ("no-sticky-unknown","open-unpinned") else unit
                p=subprocess.run([sys.executable,str(ROOT/"Tools"/f"test_atlas_vfat_{test}.py"),"--source",str(path)],
                    capture_output=True,text=True,timeout=60)
                assert p.returncode and "AssertionError" in p.stderr and "CalledProcessError" not in p.stderr,(name,p.stdout,p.stderr)
                print("REJECT",name,flush=True)
    print(f"PASS {len(MOUNT)+len(EXCHANGE)} compiling mutations rejected")
if __name__=="__main__":main()
