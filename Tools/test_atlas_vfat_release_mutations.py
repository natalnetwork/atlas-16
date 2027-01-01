"""Compiling release-safety negative variants, no real mount operations."""
import subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
cases=[
 ("parser","same-device-alias","if(same_device)alias=1;","if(same_device)alias=0;"),
 ("parser","descendant-path","||(!strncmp(decoded_point,path,pathlen)&&decoded_point[pathlen]=='/')","||((void)pathlen,0)"),
 ("parser","duplicate-ids","if(ids[i]==ids[i-1])goto done;","if(ids[i]==ids[i-1])continue;"),
 ("parser","missing-root","if(!sawroot)goto done;","(void)sawroot;"),
 ("parser","wrong-fs","||strcmp(fs,expected_fs)","||((void)expected_fs,0)"),
 ("lifecycle","early-ready","if(ready(ctx)!=1)return res(AVX_BUSY,EBUSY);","/* skip pre-drain */"),
 ("lifecycle","late-ready","if(ready(ctx)!=1||atlas_vfat_mount_check","if(atlas_vfat_mount_check"),
 ("lifecycle","lost-mount-after","||atlas_vfat_mount_check(*mount)!=AVM_OK",""),
 ("lifecycle","late-alias","||observe_internal(ticket)!=AVR_PRESENT){"," ){"),
 ("lifecycle","early-alias","if(observe_internal(ticket)!=AVR_PRESENT){atlas_vfat_release_close(ticket);return res(AVX_RECOVERY,ESTALE);}","/* skip namespace evidence */"),
 ("lifecycle","wrong-pair","||!atlas_vfat_exchange_matches_mount(*exchange,*mount)",""),
 ("lifecycle","failed-sync","if(z.code!=AVX_OK){atlas_vfat_release_close(ticket);return z;}","(void)z;"),
 ("lifecycle","namespace-change","return ticket->ns_fd>=0&&!fstat(ticket->ns_fd,&pinned)&&\n        pinned.st_dev==ticket->ns_dev&&pinned.st_ino==ticket->ns_ino&&\n        !stat(\"/proc/self/ns/mnt\",&s)&&s.st_dev==ticket->ns_dev&&s.st_ino==ticket->ns_ino;","(void)ticket;(void)s;(void)pinned;return 1;")
]
def main():
    src=(ROOT/"Software/tools/atlas_vfat_release.c").read_text()
    with tempfile.TemporaryDirectory() as td:
        for unit,name,before,after in cases:
            assert src.count(before)==1,(name,src.count(before))
            path=Path(td)/(name+".c");path.write_text(src.replace(before,after,1))
            script="test_atlas_vfat_release.py" if unit=="parser" else "test_atlas_vfat_release_lifecycle.py"
            p=subprocess.run([sys.executable,str(ROOT/"Tools"/script),"--source",str(path)],capture_output=True,text=True,timeout=60)
            assert p.returncode and "AssertionError" in p.stderr and "CalledProcessError" not in p.stderr,(name,p.stdout,p.stderr)
            print("REJECT",name,flush=True)
    print(f"PASS {len(cases)} compiling controlled-release mutations rejected")
if __name__=="__main__":main()
