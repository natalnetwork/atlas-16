"""Compiling negative mutations of Linux mount/guard contracts."""
import os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
WITNESS={
 "identity":("return a->dev==b->dev&&a->ino==b->ino&&a->mount_id==b->mount_id&&a->ns_dev==b->ns_dev&&a->ns_ino==b->ns_ino;","(void)a;(void)b;return 1;"),
 "follow-symlink":("openat(fd,part,O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW)","openat(fd,part,O_RDONLY|O_DIRECTORY|O_CLOEXEC)"),
 "sticky":("if(w->failed)return w->failed;","/* mutation: no terminal latch */"),
}
STORE={
 "no-store-guard":("int e=t->s->guard?t->s->guard(t->s->guard_context,t->s->dir):0;","int e=0;"),
 "no-event-guard":("if(e){fail(t,FWR_IO,e,UINT32_MAX,0);return false;}return guard_ok(t);","if(e){fail(t,FWR_IO,e,UINT32_MAX,0);return false;}return true;"),
}
def main():
    with tempfile.TemporaryDirectory() as td:
        for unit,mutations,script in [("mount_witness",WITNESS,"mount_witness"),("store",STORE,"mount_store")]:
            src=(ROOT/"Software/tools"/("atlas_file_"+unit+".c")).read_text()
            for name,(before,after) in mutations.items():
                assert src.count(before)==1,name
                path=Path(td)/(name+".c");path.write_text(src.replace(before,after,1))
                args=[sys.executable,str(ROOT/"Tools"/("test_atlas_file_"+script+".py"))]
                env=os.environ.copy()
                if unit=="mount_witness":args+=["--source",str(path)]
                else:env["ATLAS_STORE_SOURCE"]=str(path)
                r=subprocess.run(args,env=env,capture_output=True,text=True,timeout=60)
                assert r.returncode!=0 and "AssertionError" in r.stderr,(name,r.stdout,r.stderr)
                print("REJECT",name,flush=True)
    print("PASS 5 compiling mount/guard mutations rejected")
if __name__=="__main__":main()
