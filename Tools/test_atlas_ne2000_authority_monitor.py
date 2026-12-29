#!/usr/bin/env python3
"""Portable exact retained monitor fixture, mutation rejection and sanitizers."""
import argparse,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/"Software/tools/atlas_ne2000_authority_monitor.c"
TEST=ROOT/"Tools/test_atlas_ne2000_authority_monitor.c"
MUTANTS=[
    ("bad-signature","magic!=UINT32_C(0x4e413031)","false"),
    ("skip-bind-status","if(!word(m,false,STATUS,0,&status))goto done;\n    if(status==INVALIDATED){m->held_status","if(false)goto done;\n    if(status==INVALIDATED){m->held_status"),
    ("cached-without-status","if(!word(m,false,STATUS,0,&status))goto done;\n    if(status==INVALIDATED){\n        m->active","status=AUTHORIZED;\n    if(status==INVALIDATED){\n        m->active"),
    ("invalid-resurrection","m->active=false;m->held_status=INVALIDATED;","m->active=true;m->held_status=INVALIDATED;"),
    ("ignore-release-status","if(!status_valid(status)||(status!=m->held_status&&status!=INVALIDATED))","if(false)"),
    ("transport-uncertainty","if(r!=ATLAS_NE_BUS_OK)return fail(m,ATLAS_NE_OBSERVER_TRANSPORT);","if(r==ATLAS_NE_BUS_REFUSED)return fail(m,ATLAS_NE_OBSERVER_TRANSPORT);"),
    ("reenter","if(m->busy)return fail(m,ATLAS_NE_OBSERVER_REENTRANT);\n    if(!m->active","if(false)return fail(m,ATLAS_NE_OBSERVER_REENTRANT);\n    if(!m->active"),
    ("zero-identity","if(!id.lifetime||!id.lease||!id.session)","if(false)"),
    ("no-sticky-fault","if(m->fault==ATLAS_NE_OBSERVER_NONE)m->fault=fault;","if(false)m->fault=fault;"),
    ("rebind","if(!m||!b||!b->exchange||m->initialized)","if(!m||!b||!b->exchange)"),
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
    if good:assert r.returncode==0 and "PASS retained" in r.stdout,(r.stdout,r.stderr);print(r.stdout.strip())
    else:assert r.returncode!=0 and "Assertion" in r.stderr,(r.returncode,r.stdout,r.stderr)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--mutations",action="store_true");p.add_argument("--sanitize",action="store_true");p.add_argument("--cc",default="gcc");p.add_argument("--qemu-arm");a=p.parse_args()
    if a.qemu_arm and (a.mutations or a.sanitize):p.error("ARM run is an exact static fixture, without mutants/sanitizers")
    with tempfile.TemporaryDirectory(prefix="atlas-ne-monitor-") as tmp:
        work=Path(tmp);run(SRC,work,True,a.sanitize,a.cc,a.qemu_arm)
        if a.mutations:
            text=SRC.read_text();m=work/SRC.name
            for name,before,after in MUTANTS:
                assert text.count(before)==1,(name,before);m.write_text(text.replace(before,after,1));run(m,work,False,cc=a.cc);print("REJECT",name)
            print("PASS",len(MUTANTS),"monitor mutants rejected")
if __name__=="__main__":main()
