"""Test-only link of provenance candidate into actual unpatched flat GUI ROM.

Do not call from release builder: no native editor/Writer/profile patches,
DOS ownership, banked service placement or FPGA acceptance here.
"""
from pathlib import Path
from build_atlas_os_boot import build_boot
from hackasm import first_pass,second_pass,strip_line
ROOT=Path(__file__).resolve().parents[1]

def once(s,old,new):
    if s.count(old)!=1:raise ValueError('reuse candidate anchor drift: '+old)
    return s.replace(old,new,1)

def linked_source(source):
    # This is intentionally restricted to the historical unpatched
    # profile. Reject any resident editor/Writer/DOS or other direct
    # use of candidate scratch; the literal 3504 is payload capacity.
    for marker in ('(DOCUMENT_LEX)', '(WRITER_STRIDE_READY)', '(DOS_FILE_OPEN)', '(DOS1D_QUERY)'):
        if marker in source:raise ValueError('unsupported renderer/context profile: '+marker)
    lines=[strip_line(line) for line in source.splitlines()]
    lines=[line for line in lines if line]
    for i,line in enumerate(lines):
        if line in {f"@{a}" for a in range(3500,3517)}:
            if line!='@3504' or lines[i+1]!='D=D-A':
                raise ValueError('candidate scratch collision: '+line)
    s=source
    # Reset, lifecycle, font and all alternative frame producers
    # independently revoke (even before an unsuccessful attempt).
    for label in ('GFX_NATIVE_INIT','SHELL_APP_BEGIN','ATX3_FONT_LOAD','SHELL_APP_TEXT_SELECT',
                  'SHELL_APP_EXIT_SELECT','SHELL_APP_QUARANTINE','GFX_NATIVE_EXECUTE',
                  'GFX_DESKTOP_DRAW'):
        marker=f'({label})\n'
        s=once(s,marker,marker+'@3510\nM=0\n')
    # Actual event call, only after key/mode/action has been translated.
    s=once(s,'(SHELL_APP_EVENT)\n','(SHELL_APP_EVENT)\n@REUSE_EVENT_RETURN\nD=A\n@3508\nM=D\n@GFX_REUSE_BEGIN\n0;JMP\n(REUSE_EVENT_RETURN)\n')
    # IRQ checks remain intact before the draw decision. Candidate is
    # one-use; busy/failed redraw on fallback never inherits receipt.
    s=once(s,'(SHELL_APP_GUI_DRAW)\n','''(SHELL_APP_GUI_DRAW)
@REUSE_CHECKED
D=A
@3508
M=D
@GFX_REUSE_TRY
0;JMP
(REUSE_CHECKED)
@3509
D=M
@REUSE_FULL
D;JEQ
@1
D=D-A
@SHELL_APP_GUI_OK
D;JEQ
@1
D=D-A
@SHELL_APP_EXIT_ERROR
D;JEQ
@SHELL_APP_QUARANTINE
0;JMP
(REUSE_FULL)
''')
    # Only actual successful PRESENT or exact reuse branch may reach
    # this receipt arm, and ordinary click/cursor lifecycle still runs.
    s=once(s,'(SHELL_APP_GUI_OK)\n','''(SHELL_APP_GUI_OK)
@REUSE_ARMED
D=A
@3508
M=D
@GFX_REUSE_ARM
0;JMP
(REUSE_ARMED)
''')
    return s+'\n'+(ROOT/'Software/os/atx3_gui_frame_compare_candidate.asm').read_text()+'\n'+(ROOT/'Software/os/atx3_gui_reuse_guard_candidate.asm').read_text()

def build_candidate(d,font):
    build_boot(d,desktop_font=font,desktop_pointer=True,desktop_cursor=True,
        desktop_compact=True,cursor_compact=True,scene_compact=True,shell_compact=True,
        sound_test=True,monitor_import=True,app_gui=True,source_only=True)
    source=linked_source((d/'atlas_boot.asm').read_text())
    labels=first_pass(source.splitlines());symbols=labels.copy()
    rom=[int(w,2) for w in second_pass(source.splitlines(),symbols)]
    assert symbols==labels and len(rom)<32768
    (d/'candidate.asm').write_text(source)
    return rom,labels
