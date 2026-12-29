"""Opt-in native DIR wildcard filtering. The validated AtlasFS cache stays read-only."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def patch_dir(source,text854):
    def once(a,b):
        nonlocal source
        assert source.count(a)==1,(a,source.count(a))
        source=source.replace(a,b,1)
    once('(SHELL_DIR_BEGIN)\n@246\nM=0\n', '''(SHELL_DIR_BEGIN)
@246
M=0
@13995
M=0
@13999
M=0
@157
D=M
@3
D=D-A
@SHELL_MORE
D;JEQ
@DIR_GLOB_PARSE
0;JMP
''')
    once('@245\nD=M\n@SHELL_DIR_EMPTY\nD;JEQ\n','''@245
D=M
@SHELL_DIR_EMPTY
D;JEQ
@13999
D=M
@DIR_GLOB_SCAN_BEGIN
D;JNE
''')
    # Existing raw cursor bounds still apply. For filtered page sizes,
    # use the number of matches remaining rather than the raw count.
    once('@SHELL_DIR_END\nD;JLE\n// Page size', '''@SHELL_DIR_END
D;JLE
@13995
D=M
@DIR_GLOB_PAGE_RAW
D;JEQ
@13996
D=M
@SHELL_DIR_END
D;JLE
@DIR_GLOB_PAGE_COUNT
0;JMP
(DIR_GLOB_PAGE_RAW)
@245
D=M
@246
D=D-M
(DIR_GLOB_PAGE_COUNT)
// Page size''')
    once('(SHELL_DIR_STREAM)\n','''(SHELL_DIR_STREAM)
@13999
D=M
@DIR_GLOB_SCAN_STEP
D;JNE
''')
    once('@246\nM=M+1\n@9\nD=A\n@247\nM=D+M\n@248\n', '''@13995
D=M
@DIR_GLOB_AFTER_UNFILTERED
D;JEQ
@13996
M=M-1
(DIR_GLOB_AFTER_UNFILTERED)
@DIR_GLOB_ADVANCE_DISPLAY
D=A
@254
M=D
@DIR_GLOB_ADVANCE
0;JMP
(DIR_GLOB_ADVANCE_DISPLAY)
@248
''')
    once('@248\nD=M\n@SHELL_DIR_PAGE_END\nD;JEQ\n// The cached name', '''@248
D=M
@SHELL_DIR_PAGE_END
D;JEQ
@13995
D=M
@DIR_GLOB_SHOW
D;JEQ
@246
D=M
@245
D=D-M
@SHELL_DIR_INVALID
D;JGE
@13997
A=M
D=M
@13998
D=D&M
@DIR_GLOB_SHOW
D;JNE
@KEY_POLL
D=A
@254
M=D
@DIR_GLOB_ADVANCE
0;JMP
(DIR_GLOB_SHOW)
// The cached name''')
    once('(SHELL_DIR_PAGE_END)\n','''(SHELL_DIR_PAGE_END)
@13995
D=M
@DIR_GLOB_RAW_END
D;JEQ
@13996
D=M
@SHELL_DIR_PAGE_DONE
D;JEQ
@SHELL_DIR_PAGE_MORE
0;JMP
(DIR_GLOB_RAW_END)
''')
    return source+"\n"+(ROOT/"Software/os/shell_dir_glob.asm").read_text()
