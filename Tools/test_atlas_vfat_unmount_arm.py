"""Cross-ISA test using the same actual C scope/normal-unmount adapter.
Kernel metadata and unmount are deliberately synthetic, all directory I/O
is real. No actual mount, block device or privileged syscall occurs.
"""
import argparse,json,os,re,subprocess,tempfile
from pathlib import Path
from test_atlas_vfat_unmount_admin import FIXTURE,EXT
ROOT=Path(__file__).resolve().parents[1]
MAIN=r'''
static int ready(void *ctx){(void)ctx;return 1;}
int main(int argc,char **argv){
    assert(argc==6);
    const char *path=argv[1],*sys=argv[2],*swap=argv[3],*mi=argv[4],*kind=argv[5];
    fixture_set_evidence(mi);fixture_set_sysfs(sys,swap);
    int err=!strcmp(kind,"busy")?EBUSY:!strcmp(kind,"interrupt")?EINTR:0;
    int post=err?0:!strcmp(kind,"post-sibling")?2:1;
    fixture_unmount_config(path,err,post,0,0,!strcmp(kind,"lost-guard"),0);
    atlas_vfat_mount *m=fixture_mount(path);atlas_vfat_exchange *x=NULL;
    atlas_vfat_release *ticket=NULL;atlas_vfat_device_scope *scope=NULL;
    assert(atlas_vfat_exchange_open(m,&x).code==AVX_OK);
    int rc=atlas_vfat_device_scope_open(m,&scope);
    printf("admission=%d",rc);
    if(rc==AVDS_PRESENT){
        assert(atlas_vfat_exchange_prepare_release(&m,&x,ready,NULL,&ticket).code==AVX_OK);
        if(!strcmp(kind,"changed-disk")){
            char p[PATH_MAX];int n=snprintf(p,sizeof p,"%s/devices/block/sdb/diskseq",sys);
            assert(n>0&&n<(int)sizeof p);
            int fd=__real_open(p,O_WRONLY|O_TRUNC|O_CLOEXEC);
            assert(fd>=0&&write(fd,"556\n",4)==4&&!close(fd));
        }
        struct atlas_vfat_unmount_result a=atlas_vfat_unmount_admin(ticket,scope,fixture_guard());
        int calls=fixture_unmount_calls();
        struct atlas_vfat_unmount_result b=atlas_vfat_unmount_admin(ticket,scope,fixture_guard());
        printf(" result=%d errno=%d observation=%d calls=%d repeat=%d final_calls=%d",a.code,a.error,a.observation,calls,b.code,fixture_unmount_calls());
    }
    puts("");
    atlas_vfat_release_close(ticket);atlas_vfat_device_scope_close(scope);atlas_vfat_exchange_close(x);atlas_vfat_mount_close(m);
    return 0;
}
'''
EXPECTED={
    "normal":"admission=0 result=0 errno=0 observation=1 calls=1 repeat=4 final_calls=1",
    "busy":"admission=0 result=2 errno=16 observation=0 calls=1 repeat=4 final_calls=1",
    "interrupt":"admission=0 result=3 errno=4 observation=0 calls=1 repeat=4 final_calls=1",
    "post-sibling":"admission=0 result=3 errno=116 observation=2 calls=1 repeat=4 final_calls=1",
    "lost-guard":"admission=0 result=3 errno=1 observation=1 calls=1 repeat=4 final_calls=1",
    "changed-disk":"admission=0 result=1 errno=116 observation=4 calls=0 repeat=1 final_calls=0",
    "sibling-before":"admission=2",
}
def setup(d,kind):
    path=d/"volume";path.mkdir(parents=True);sys=d/"sys";dev=sys/"dev"/"block";dev.mkdir(parents=True)
    disk=sys/"devices"/"block"/"sdb";disk.mkdir(parents=True)
    def attr(p,n,v):(p/n).write_text(v+"\n")
    attr(disk,"dev","8:16");attr(disk,"diskseq","555");attr(disk,"size","4096")
    (disk/"holders").mkdir();(disk/"slaves").mkdir();(dev/"8:16").symlink_to(disk)
    for n in (1,2):
        part=disk/f"sdb{n}";part.mkdir();attr(part,"dev",f"8:{16+n}");attr(part,"partition",str(n));attr(part,"start",str(n*100));attr(part,"size","100");(part/"holders").mkdir();(dev/f"8:{16+n}").symlink_to(part)
    swaps=d/"swaps";swaps.write_text("Filename Type Size Used Priority\n")
    mountinfo=d/"mi";rows=b"19 12 0:34 / / rw - overlay overlay rw\n42 19 8:17 / "+os.fsencode(path)+b" rw,nosuid,nodev,noexec - vfat /dev/sdb1 rw\n"
    if kind=="sibling-before":rows+=b"43 19 8:18 / /sibling rw - ext4 /dev/sdb2 rw\n"
    mountinfo.write_bytes(rows)
    return list(map(str,(path,sys,swaps,mountinfo)))+[kind]
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--cc",required=True);a.add_argument("--qemu-arm",required=True);args=a.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);tools=ROOT/"Software/tools"
        results={}
        for arch,cc,flags,runner in [("x86","gcc",[],[]),("arm",args.cc,["-static","-mcpu=cortex-a9","-mfpu=vfpv3-d16","-mfloat-abi=hard"],[args.qemu_arm,"-cpu","cortex-a9"])]:
            # Compile the actual mount witness (not linked to synthetic
            # fixture), also testing the admission serial's ARM portability.
            subprocess.run([cc,*flags,"-std=c11","-Wall","-Wextra","-Werror","-c",str(tools/"atlas_vfat_mount.c"),"-o",str(d/(arch+"-mount.o"))],check=True)
            # Debian 32-bit ARM glibc redirects open/statfs/stat to the
            # large-file/time64 symbols. Wrap the actual link symbols, not
            # the unused legacy ones (otherwise /sys would not be redirected).
            names={"open":"open64","fstatfs":"fstatfs64","fstat":"__fstat64_time64"} if arch=="arm" else {}
            fixture_text=FIXTURE+EXT+MAIN
            for key,value in names.items():
                for prefix in ("__real_","__wrap_"):
                    fixture_text=re.sub(r"\b"+prefix+key+r"\b",prefix+value,fixture_text)
            fixture=d/(arch+"-fixture.c");fixture.write_text(fixture_text)
            files=[str(fixture)]+[str(tools/f) for f in ("atlas_vfat_unmount_admin.c","atlas_vfat_device_scope.c","atlas_vfat_release.c","atlas_vfat_exchange.c")]
            options=["-std=c11","-O2","-Wall","-Wextra","-Werror","-I"+str(tools)]+files+["-Wl,--wrap="+names.get(n,n) for n in ("open","fsync","fstatfs","fstat","geteuid","umount2")]
            out=d/(arch+"-test");subprocess.run([cc,*flags,*options,"-o",str(out)],check=True)
            results[arch]={}
            for kind,expected in EXPECTED.items():
                paths=setup(d/arch/kind,kind)
                got=subprocess.check_output([*runner,str(out),*paths],text=True).strip()
                assert got==expected,(arch,kind,got,expected)
                results[arch][kind]=got
        assert results["x86"]==results["arm"]
        print(json.dumps(results,indent=2));print("PASS 7 exact x86 / emulated Cortex-A9 unmount results; no real media or physical HPS")
if __name__=="__main__":main()
