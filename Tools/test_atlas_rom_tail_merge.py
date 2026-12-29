"""Exact tail merging: CPU result, RAM values and branch barriers."""
from pathlib import Path
import tempfile
from atlas_rom_tail_merge import merge_tails
from build_atlas_os_boot import build_boot
from hackasm import first_pass,second_pass
from hack_ref import Hack

def assemble(src):
    lines=src.splitlines();labels=first_pass(lines);return [int(w,2) for w in second_pass(lines,labels)],labels

def run(src,input_,d):
    code,labels=assemble(src);c=Hack();c.ram[1000]=input_;c.d=d
    for _ in range(500):
        if c.pc==labels["END"]:return c.a==labels["END"],c.d,c.ram[1001:1010]
        c.step(code[c.pc])
    raise AssertionError("loop")

def test_unit():
    tail="@1001\nM=D\n@1002\nD=M\n@1003\nM=D+1\n@A3E_NEXT\n0;JMP\n"
    src="@1000\nD=M\n@SECOND\nD;JEQ\n@1004\nD=M+1\n"+tail+"(SECOND)\n@1004\nD=M-1\n"+tail+"(A3E_NEXT)\n@END\n0;JMP\n(END)\n@END\n0;JMP\n"
    opt=merge_tails(src)
    assert len(assemble(src)[0])-len(assemble(opt)[0])>=6, "duplicated exact tail should shrink"
    for input_ in (0,1,32767,32768,65535):
        for d in (0,1,65535):assert run(src,input_,d)==run(opt,input_,d)
    # Different first D operation cannot be moved through a shared suffix
    # until an A-load makes entry A dead. A label is a possible entry.
    unsafe="@1001\nM=D\n(MID)\n@1002\nD=M\n@A3E_NEXT\n0;JMP\n"
    separate="(START)\n"+unsafe+"(SECOND)\n"+unsafe.replace("(MID)","(MID2)")+"(A3E_NEXT)\n@A3E_NEXT\n0;JMP\n"
    assert merge_tails(separate)==separate
    disallowed=src.replace("A3E_NEXT","HARDWARE_WAIT")
    assert merge_tails(disallowed)==disallowed
    # Fixed initial entry region is deliberately excluded.
    assert merge_tails(src,min_pc=100)==src
    assert merge_tails(opt)==opt

def test_full():
    root=Path(__file__).resolve().parents[1]
    font=root.parent/"font-research/extracted/usr/share/fonts/truetype/freefont/FreeSans.ttf"
    options=dict(desktop_font=font,desktop_pointer=True,desktop_cursor=True,desktop_compact=True,sound_test=True,monitor_import=True,cursor_compact=True,scene_compact=True,shell_compact=True,app_gui=True,native_basic=True,native_editor_services=True,native_basic_division=True,shell_key_match=True,native_basic_compact=True,native_editor_open=True)
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);base=build_boot(p/"base",**options)
        opt=build_boot(p/"opt",**options,rom_tail_merge=True)
        assert base["rom_words"]==32623 and opt["rom_words"]<=31850
        assert base["idle_pc"]==opt["idle_pc"] and base["failure_pc"]==opt["failure_pc"]
        print("PASS linked tail merge",base["rom_words"],"->",opt["rom_words"])
if __name__=="__main__":
    test_unit();test_full();print("PASS exact tail merge branch and CPU equivalence")
