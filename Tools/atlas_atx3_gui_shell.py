"""Opt-in GUI lifecycle patches, anchored to tested TEXT-only shell."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def once(s,old,new):
    if s.count(old)!=1:raise ValueError("GUI integration anchor drift: "+old[:100])
    return s.replace(old,new,1)
def source(cursor=False):
    s=(ROOT/"Software/os/shell_atx3_text.asm").read_text()
    s=once(s,"@2801\nM=0\n@2802\nM=1","""@2801
M=0
@9664
D=M
@3
D=D-A
@SHELL_APP_START_TEXT
D;JNE
@3000
D=M
@1
D=D-A
@SHELL_FONT_REQUIRED
D;JNE
@2
D=A
@2802
M=D
@SHELL_APP_START_MODE
0;JMP
(SHELL_APP_START_TEXT)
@2802
M=1
(SHELL_APP_START_MODE)""")
    s=once(s,"(SHELL_APP_RENDER)\n","""(SHELL_APP_RENDER)
@2805
D=M
@2
D=D-A
@SHELL_APP_GUI_RENDER
D;JEQ
@SHELL_APP_TEXT_SELECT
0;JMP
(SHELL_APP_TEXT_DRAW)
""")
    s=once(s,"(SHELL_APP_KEY)\n@24\nD=M\n@156\nD=D-M\n@KEY_POLL","(SHELL_APP_KEY)\n@24\nD=M\n@156\nD=D-M\n@SHELL_APP_GUI_POLL")
    s=once(s,"// HPS Hack keyboard special codes", "@25\nD=M\n@141\nD=D-A\n@SHELL_APP_TOGGLE\nD;JEQ\n// HPS Hack keyboard special codes")
    s=once(s,"@2801\nM=1\n@2802\nM=1\n@SHELL_APP_KEY_DONE","@2801\nM=1\n@2805\nD=M\n@2802\nM=D\n(SHELL_APP_EVENT)\n@SHELL_APP_KEY_DONE")
    s=once(s,"(SHELL_APP_RESTORE)\n@2997","(SHELL_APP_RESTORE)\n@SHELL_APP_EXIT_SELECT\n0;JMP\n(SHELL_APP_RESTORE_DIRECT)\n@2997")
    gui=(ROOT/"Software/os/shell_atx3_gui.asm").read_text()
    def call(name,ret):return f"@{ret}\nD=A\n@14087\nM=D\n@{name}\n0;JMP\n({ret})"
    init="""@14088
D=M
@APP_CURSOR_ALREADY
D;JNE
"""+call("GFX_CURSOR_INIT","APP_CURSOR_READY")+"\n(APP_CURSOR_ALREADY)" if cursor else ""
    for k,v in {"APP_CURSOR_INIT":init,"APP_CURSOR_UPDATE":call("GFX_CURSOR_UPDATE","APP_CURSOR_UPDATED") if cursor else "",
                "APP_CURSOR_HIDE":call("GFX_CURSOR_HIDE","APP_CURSOR_HIDDEN") if cursor else "",
                "APP_CURSOR_HIDE_WAIT":call("GFX_CURSOR_HIDE","APP_CURSOR_WAIT_HIDDEN") if cursor else ""}.items():
        gui=once(gui,"{{"+k+"}}",v)
    return s+"\n"+gui
def input_hook(s):
    return once(s,"(GFX_DESKTOP_HIT_TEST)\n","""(GFX_DESKTOP_HIT_TEST)
@155
D=M
@14
D=D-A
@APP_STATIC_HIT
D;JNE
@2805
D=M
@2
D=D-A
@APP_GUI_HIT_TEST
D;JEQ
(APP_STATIC_HIT)
""")
