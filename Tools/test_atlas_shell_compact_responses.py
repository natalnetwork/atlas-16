"""Actual assembled static shell responses: exact queue, outcome, RAM & hooks."""
from pathlib import Path
import tempfile,argparse
from build_atlas_os_boot import build_boot
from hackasm import first_pass
from hack_ref import Hack
NAMES=(
 "HELP VERSION UNKNOWN TOO_LONG EMPTY MODE_TEXT_OK MODE_GRAPHICS_OK MODE_UNSUPPORTED MODE_BUSY MODE_ERROR MODE_TIMEOUT "
 "DESKTOP_OK DESKTOP_ERROR BEEP_OK BEEP_BUSY BEEP_TIMEOUT "
 "MON_SYNTAX MON_USAGE MON_MONITOR MON_CLEARED MON_FULL MON_RANGE MON_FORWARD MON_DEFINED MON_UNDEFINED MON_UNRESOLVED MON_DUPLICATE MON_SYMFULL "
 "MOUNT_OK TYPE_DONE STORAGE_UNAVAILABLE NOT_FOUND MOUNT_FIRST INVALID_NAME TYPE_USAGE FILE_TOO_LARGE READ_ERROR BAD_VOLUME FS_BUSY "
 "DIR_END DIR_EMPTY DIR_PAGE_MORE DIR_PAGE_DONE RUN_BAD_FORMAT RUN_BAD_STACK RUN_BAD_PC RUN_BAD_BUDGET RUN_BAD_OUTPUT RUN_USAGE_TEXT RUN_BAD_GRAPHICS"
).split()
def img(out,kwargs,compact):
    meta=build_boot(out,**kwargs,shell_compact=compact)
    rom=[int(w,16) for w in (out/"atlas_boot.hex").read_text().splitlines()]
    labels=first_pass((out/"atlas_boot.asm").read_text().splitlines())
    return rom,labels,meta
def run(rom,labels,name):
    m=Hack()
    # Initialize every queue/caller field to a distinct nonzero value.
    # Cursor is not initialized; text hook must safely reset input state.
    m.ram[155:234]=[0x5a00+i for i in range(79)]
    m.ram[14088]=0;m.ram[14091]=0
    m.pc=labels["SHELL_"+name]
    for i in range(4000):
        m.step(rom[m.pc])
        if m.pc==labels["KEY_POLL"]:break
    else:raise AssertionError(("response timeout",name,m.pc))
    assert m.ram[155]==2 and m.ram[157:160]==[0,0,0]
    return m.ram[:],i+1
def main():
    parser=argparse.ArgumentParser();parser.add_argument("--font",required=True,type=Path);args=parser.parse_args()
    profiles=[{"shell":True},{"shell_fs":True},{"shell_dir":True},{"shell_run":True},{"display720":True},{"graphics_api":True},
              {"desktop_font":args.font,"desktop_pointer":True,"desktop_cursor":True,"desktop_compact":True,"cursor_compact":True,"scene_compact":True,"sound_test":True,"monitor_import":True}]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);cases=0
        for i,k in enumerate(profiles):
            a,la,ma=img(d/f"old{i}",k,False);b,lb,mb=img(d/f"new{i}",k,True)
            assert len(b)<len(a),(i,len(a),len(b))
            names=[n for n in NAMES if "SHELL_"+n in la]
            assert names and all("SHELL_"+n in lb for n in names)
            for n in names:
                x,_=run(a,la,n);y,_=run(b,lb,n)
                # Only ROM-relative trusted return continuations relocate.
                if n=="MODE_TEXT_OK" and "DESKTOP_POINTER_TEXT_READY" in la:
                    for addr,label in [(14070,"DESKTOP_POINTER_TEXT_READY"),(14087,"DESKTOP_CURSOR_TEXT_HIDDEN")]:
                        if label in la:
                            assert x[addr]==la[label] and y[addr]==lb[label]
                            x[addr]=y[addr]=0
                assert x==y,(i,n,[(idx,xv,yv) for idx,(xv,yv) in enumerate(zip(x,y)) if xv!=yv][:10])
                cases+=1
            if i==len(profiles)-1:assert len(a)-len(b)>1000
            print(f"profile {i}: {len(names)} responses, {len(a)} -> {len(b)} words, savings {len(a)-len(b)}")
        print(f"PASS {cases} actual assembled response scenarios across {len(profiles)} profiles, exact full RAM and output queue")
if __name__=="__main__":main()
