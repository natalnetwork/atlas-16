"""Compile one deliberate adapter fault at a time; each must be rejected."""
import subprocess,sys,tempfile,resource
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
src=ROOT/"Software/tools/atlas_vfat_unmount_admin.c"
mutants=[
    ("root-required","geteuid()!=0||",""),
    ("held-guard","atlas_vfat_admin_guard_held(guard,ticket)!=1)\n        return","0)\n        return"),
    ("ancestor-protection","if(!controlled_parent(fd))goto done;","if(!controlled_parent(fd)&&0)goto done;"),
    ("fresh-vfat","if(rc!=AVM_OK||!fresh)","if((rc!=AVM_OK||!fresh)&&0)"),
    ("final-scope","observed=atlas_vfat_device_scope_check(scope,ticket);\n    if(observed!=AVDS_PRESENT)return result(AVUA_REFUSED,ESTALE,observed);\n    if(atlas_vfat_admin_guard_held","observed=AVDS_PRESENT;\n    if(observed!=AVDS_PRESENT)return result(AVUA_REFUSED,ESTALE,observed);\n    if(atlas_vfat_admin_guard_held"),
    ("replay","if(ticket->unmount_attempted)","if(ticket->unmount_attempted&&0)"),
    ("lazy","umount2(ticket->path,UMOUNT_NOFOLLOW)","umount2(ticket->path,MNT_DETACH|UMOUNT_NOFOLLOW)"),
    ("accept-present","!syscall_result&&observed==AVDS_ABSENT_SCOPE_ONLY","!syscall_result"),
    ("ignore-kernel-failure","!syscall_result&&observed==AVDS_ABSENT_SCOPE_ONLY","observed==AVDS_ABSENT_SCOPE_ONLY"),
    ("ignore-lost-guard","if(!held)return result(AVUA_UNCERTAIN","if(!held&&0)return result(AVUA_UNCERTAIN"),
]
def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    text=src.read_text()
    for label,old,new in mutants:
        assert text.count(old)==1,(label,text.count(old))
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/src.name;p.write_text(text.replace(old,new,1))
            r=subprocess.run([sys.executable,str(ROOT/"Tools/test_atlas_vfat_unmount_admin.py"),"--source",str(p)],text=True,capture_output=True)
            assert r.returncode!=0 and ("AssertionError" in r.stderr or "Assertion " in r.stderr) and "CalledProcessError" not in r.stderr,(label,r.stdout,r.stderr)
            print("REJECT",label)
    print(f"PASS {len(mutants)} compiling privileged adapter mutations rejected")
if __name__=="__main__":main()
