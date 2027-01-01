"""Require separately compiled faults to fail the actual fixture assertions."""
import subprocess, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
tools=ROOT/"Software/tools"
SCOPE=tools/"atlas_vfat_device_scope.c"
RELEASE=tools/"atlas_vfat_release.c"
mutants=[
    ("disk-sequence",SCOPE,"a->diskseq!=b->diskseq||a->count!=b->count","a->count!=b->count"),
    ("partition-geometry",SCOPE,"a->start==b->start&&",""),
    ("new-partition",SCOPE,"||a->count!=b->count",""),
    ("sibling-mount",RELEASE,"if(!same_device&&disk)","if(0&&disk)"),
    ("holder",SCOPE,"if(!hold){result=AVDS_BUSY;goto done;}","if(hold<0){result=AVDS_BUSY;goto done;}"),
    ("stacked-disk",SCOPE,"if(!holders||!slaves)","if(!holders)"),
    ("propagation",RELEASE,"propagating?AVR_PROPAGATING:busy?","(propagating&&0)?AVR_PROPAGATING:busy?"),
    ("swap",SCOPE,"result=(size_t)(line-buf)+1==n?AVDS_PRESENT:AVDS_SWAP_ACTIVE","result=AVDS_PRESENT"),
    ("same-admission",SCOPE,"a->admission&&a->admission==b->admission&&",""),
    ("sysfs-type",SCOPE,"&&(unsigned long)fs.f_type==SYSFS_MAGIC",""),
    ("canonical-sibling",SCOPE,"&&s.st_dev==link_s.st_dev&&s.st_ino==link_s.st_ino",""),
    ("whole-with-partitions",SCOPE,"if(!has_part&&out->count>1&&!whole_layout)","if(!has_part&&out->count>MAX_MEMBERS&&!whole_layout)"),
]
def main():
    for label,source,old,new in mutants:
        text=source.read_text()
        assert text.count(old)==1,(label,text.count(old))
        with tempfile.TemporaryDirectory() as td:
            changed=Path(td)/source.name;changed.write_text(text.replace(old,new,1))
            flag="--source" if source==SCOPE else "--release-source"
            r=subprocess.run([sys.executable,str(ROOT/"Tools/test_atlas_vfat_device_scope.py"),flag,str(changed)],text=True,capture_output=True)
            assert r.returncode!=0 and "AssertionError" in r.stderr and "CalledProcessError" not in r.stderr,(label,r.stdout,r.stderr)
            print("REJECT",label)
    print(f"PASS {len(mutants)} compiling whole-device evidence mutations rejected")
if __name__=="__main__":main()
