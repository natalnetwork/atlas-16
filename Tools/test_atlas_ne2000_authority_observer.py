#!/usr/bin/env python3
"""Portable exact observer fixture, mutation rejection and sanitizers."""
import argparse,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/"Software/tools/atlas_ne2000_authority_observer.c"
TEST=ROOT/"Tools/test_atlas_ne2000_authority_observer.c"
MUTANTS=[
    ("bad-signature","ok&&signature!=UINT32_C(0x4e413031)","false"),
    ("malformed-status","s==PRESENT||s==AUTHORIZED||s==INVALIDATED","true"),
    ("impossible-transition","status_valid(now)&&(now==old||now==INVALIDATED)","status_valid(now)"),
    ("ignore-release-status","if(!transition_valid(status,released))","if(false)"),
    ("publish-invalidated","if(released==INVALIDATED)goto done;","if(released==INVALIDATED){ok=true;goto done;}"),
    ("transport-uncertainty","if(r!=ATLAS_NE_BUS_OK)return fail(o,ATLAS_NE_OBSERVER_TRANSPORT);","if(r==ATLAS_NE_BUS_REFUSED)return fail(o,ATLAS_NE_OBSERVER_TRANSPORT);"),
    ("reenter","if(o->busy)return fail(o,ATLAS_NE_OBSERVER_REENTRANT);","if(false)return fail(o,ATLAS_NE_OBSERVER_REENTRANT);"),
    ("zero-identity","if(!id.lifetime||!id.lease||!id.session)","if(false)"),
    ("no-sticky-close","o->active=false;o->fault=fault;","o->active=true;o->fault=fault;"),
    ("skip-release","if(!word(o,true,CONTROL,RELEASE,&released))goto done;","released=status;"),
]
def run(src,work,good,san=False,cc="gcc",qemu=None):
    out=work/"test"
    flags=["-std=c11","-O2","-Wall","-Wextra","-Werror"]
    if qemu:flags+=["-mcpu=cortex-a9","-mfpu=vfpv3-d16","-mfloat-abi=hard","-static"]
    if san:flags+=["-fsanitize=address,undefined","-fno-omit-frame-pointer","-g"]
    # Deliberate semantic mutations may create unused variables; this
    # must not be counted as failing behavior.
    if not good:flags+=["-Wno-unused-parameter","-Wno-unused-variable"]
    subprocess.run([cc,*flags,"-I",str(SRC.parent),str(TEST),str(src),"-o",str(out)],check=True)
    env=dict(os.environ,ASAN_OPTIONS="detect_leaks=0")
    r=subprocess.run(([qemu,"-cpu","cortex-a9"] if qemu else [])+[str(out)],capture_output=True,text=True,timeout=10,env=env)
    if good:assert r.returncode==0 and "PASS portable" in r.stdout,(r.stdout,r.stderr);print(r.stdout.strip())
    else:assert r.returncode!=0 and "Assertion" in r.stderr,(r.returncode,r.stdout,r.stderr)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--mutations",action="store_true");p.add_argument("--sanitize",action="store_true");p.add_argument("--cc",default="gcc");p.add_argument("--qemu-arm");a=p.parse_args()
    if a.qemu_arm and (a.mutations or a.sanitize):p.error("ARM run is an exact static fixture, without mutants/sanitizers")
    with tempfile.TemporaryDirectory(prefix="atlas-ne-observer-") as tmp:
        work=Path(tmp);run(SRC,work,True,a.sanitize,a.cc,a.qemu_arm)
        if a.mutations:
            text=SRC.read_text();m=work/SRC.name
            for name,before,after in MUTANTS:
                assert text.count(before)==1,(name,before);m.write_text(text.replace(before,after,1));run(m,work,False,cc=a.cc);print("REJECT",name)
            print("PASS",len(MUTANTS),"observer mutants rejected")
if __name__=="__main__":main()
